"""Фоновый мониторинг поисков Авито (MVP: 1 воркер, батчинг БД)."""
import asyncio
import random
from typing import Any

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError

# Убедитесь, что ваш SDK поддерживает передачу заголовков
from avito_sdk import AsyncAvitoClient

from system.Bd import porster
from system.Logger import get_logger

log = get_logger(__name__)


# ==========================================
# КОНСТАНТЫ И ЗАГОЛОВКИ
# ==========================================

INTERVAL_SEC = 10 * 60          # 10 минут между циклами
ITEMS_PER_SEARCH = 30           # Смотрим последние 30 объявлений
SCRAPE_TIMEOUT_SEC = 60         # Таймаут на обработку одного поиска
SEND_BATCH = 10                 # Объявлений в одном сообщении Telegram

# Реалистичные заголовки для эмуляции мобильного Chrome (обход базовой защиты Cloudflare/Avito)
HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
    "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
    "Cache-Control": "max-age=0",
    "Connection": "keep-alive",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
    "Upgrade-Insecure-Requests": "1",
    "Sec-CH-UA": '"Chromium";v="124", "Google Chrome";v="124", "Not-A.Brand";v="99"',
    "Sec-CH-UA-Mobile": "?1",          # ?1 означает "да, это мобильное устройство"
    "Sec-CH-UA-Platform": '"Android"',
    "User-Agent": "Mozilla/5.0 (Linux; Android 13; SM-S908B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Mobile Safari/537.36",
}


# ==========================================
# ГЛАВНЫЙ ЦИКЛ
# ==========================================

async def monitor_loop(bot: Bot) -> None:
    """Бесконечный цикл мониторинга. Запускается как фоновая задача."""
    log.info("🚀 MVP-мониторинг запущен. Интервал: %s сек", INTERVAL_SEC)

    while True:
        try:
            await _run_once(bot)
        except asyncio.CancelledError:
            log.info("Мониторинг остановлен (CancelledError)")
            raise
        except Exception:
            log.exception("monitor_loop: фатальная ошибка цикла")

        await asyncio.sleep(INTERVAL_SEC)


# ==========================================
# ОДИН ПРОХОД ПО ВСЕМ ПОИСКАМ
# ==========================================

async def _run_once(bot: Bot) -> None:
    """Один проход по всем активным поискам."""
    searches = await porster.get_all_searches()
    if not searches:
        log.debug("monitor: нет активных поисков")
        return

    log.info("monitor: начинаю обработку %d поисков", len(searches))

    for s in searches:
        search_id = str(s.get("search_id") or s.get("id"))
        url = s.get("url", "")
        tg_id = s.get("tg_id") or s.get("user_id")

        # Защита от битых записей в БД
        if not url or not tg_id:
            log.warning("monitor: пропуск некорректной записи search_id=%s", search_id)
            continue

        try:
            # Защита от зависания: если Авито тупит, не вешаем весь бот
            await asyncio.wait_for(
                _process_single_search(bot, search_id, url, int(tg_id)),
                timeout=SCRAPE_TIMEOUT_SEC,
            )
        except asyncio.TimeoutError:
            log.warning("monitor: ТАЙМАУТ search_id=%s (%s)", search_id, url)
        except Exception:
            log.exception("monitor: ОШИБКА search_id=%s", search_id)


# ==========================================
# ОБРАБОТКА ОДНОГО ПОИСКА (с батчингом)
# ==========================================

async def _process_single_search(bot: Bot, search_id: str, url: str, tg_id: int) -> None:
    """
    Обрабатывает одну ссылку:
    1. Парсит Авито через avito-sdk с нужными заголовками
    2. Одним SELECT достаёт все известные avito_id из БД
    3. В Python отсеивает дубли
    4. Одним batch INSERT записывает новинки
    5. Отправляет их пользователю
    """
    # 0. Небольшая случайная задержка (jitter), чтобы сбить идеальный ритм бота
    await asyncio.sleep(random.uniform(0.5, 2.0))

    # 1. Парсим Авито (передаем HEADERS явно)
    # ВАЖНО: Если ваш AsyncAvitoClient не принимает аргумент `headers`, 
    # их нужно прокинуть внутрь метода scrape_page_items или модифицировать сам SDK.
    async with AsyncAvitoClient(headers=HEADERS, proxy=None) as client:
        items = await client.scrape_page_items(url)

    if not items:
        # Это не всегда ошибка — может быть антибот (капча) или реально пусто
        log.warning("monitor: search_id=%s — Авито вернул 0 айтемов (возможна капча/блок)", search_id)
        return

    # 2. Берём только первые N (сортировка по дате уже на стороне Авито)
    items = items[:ITEMS_PER_SEARCH]

    # 3. 🔥 БАТЧИНГ: один SELECT вместо 30 отдельных запросов
    existing_avito_ids = set(await porster.get_existing_avito_ids(search_id))

    # 4. В Python отсеиваем дубли — без единого запроса к БД
    new_items = []
    for it in items:
        # Безопасное получение ID (на случай, если в SDK поле называется иначе)
        avito_id = str(getattr(it, "id", getattr(it, "item_id", ""))).strip()
        if not avito_id:
            continue
        if avito_id not in existing_avito_ids:
            new_items.append(it)

    # 5. Если есть новинки — записываем батчем и отправляем
    if new_items:
        inserted = await porster.bulk_insert_notifications(search_id, new_items)
        log.info(
            "monitor: search_id=%s — новых %d (записано в БД: %d)",
            search_id, len(new_items), inserted,
        )
        await _send_to_user_safe(bot, tg_id, url, new_items)
    else:
        log.debug("monitor: search_id=%s — новых нет", search_id)


# ==========================================
# БЕЗОПАСНАЯ ОТПРАВКА В TELEGRAM
# ==========================================

async def _send_to_user_safe(bot: Bot, tg_id: int, search_url: str, items: list[Any]) -> None:
    """
    Отправляет новинки пользователю батчами по SEND_BATCH.
    Если юзер заблокировал бота — просто логируем, не роняем парсер.
    """
    try:
        # Приветственное сообщение со ссылкой на поиск
        await bot.send_message(
            tg_id,
            f"🔔 Новые объявления по поиску:\n{search_url}\n\nНайдено: {len(items)}",
            disable_web_page_preview=True,
        )

        # Разбиваем на батчи
        for i in range(0, len(items), SEND_BATCH):
            chunk = items[i:i + SEND_BATCH]
            text = "\n\n".join(
                f"• {getattr(it, 'title', '—')}\n"
                f"💰 {getattr(it, 'price', '—')} ₽\n"
                f"🔗 {getattr(it, 'url', '')}"
                for it in chunk
            )
            await bot.send_message(tg_id, text, disable_web_page_preview=True)
            # Мягкий rate-limit Telegram API (защита от спам-блока на стороне Telegram)
            await asyncio.sleep(0.3)

    except TelegramAPIError as e:
        # Пользователь заблокировал бота / удалил аккаунт / и т.п.
        # Логируем и идём дальше — не роняем весь цикл
        log.warning("Не удалось отправить сообщение пользователю %s: %s", tg_id, e)
        
        # Опционально: здесь можно добавить вызов к БД, чтобы пометить этот поиск как "неактивный",
        # если ошибка указывает на то, что юзер заблокировал бота (например, "Forbidden: bot was blocked by the user")
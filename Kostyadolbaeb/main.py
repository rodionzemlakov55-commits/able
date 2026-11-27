"""
Генератор структуры MVP-парсера Авито.
Структура: logic/ (бизнес-логика), system/ (инфраструктура), data/ (рантайм).

Запуск:  python scaffold.py
Перезапись существующих:  python scaffold.py --force
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FORCE = "--force" in sys.argv

FILES: dict[str, str] = {

    # ───────────────────────── run.py ─────────────────────────
    "run.py": '''\
"""Точка входа: бот + фоновый Detector."""
import asyncio
from system.Logger import get_logger
from system.Bd import Sq
from logic.Tg.Tg import start_bot
from system.Detector import start_detector

log = get_logger(__name__)


async def main() -> None:
    await Sq.init()
    await asyncio.gather(
        start_bot(),
        start_detector(),
    )


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        log.info("Остановлено пользователем")
''',

    # ───────────────────────── logic/Tg/ ─────────────────────────
    "logic/__init__.py": "",
    "logic/Tg/__init__.py": "",

    "logic/Tg/Tg.py": '''\
"""Инициализация бота и регистрация роутеров."""
from os import getenv
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher

from system.Logger import get_logger
from logic.Tg import USERSBUTTOn, Addmins

log = get_logger(__name__)


async def start_bot() -> None:
    load_dotenv()
    bot = Bot(token=getenv("TG_TOKEN", ""))
    dp = Dispatcher()
    dp.include_router(USERSBUTTOn.router)
    dp.include_router(Addmins.router)
    log.info("Бот запущен")
    await dp.start_polling(bot)
''',

    "logic/Tg/USERSBUTTOn.py": '''\
"""Хэндлеры пользователя."""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from system.Bd import oberkared
from system.Logger import get_logger

router = Router()
log = get_logger(__name__)


def main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📋 Подписка", callback_data="subscription_stub")],
        [InlineKeyboardButton(text="🔍 Найти", callback_data="find_start")],
        [InlineKeyboardButton(text="📂 Мои поиски", callback_data="my_searches")],
    ])


def back_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="◀️ Назад", callback_data="menu")]
    ])


@router.message(F.text == "/start")
async def cmd_start(message: Message) -> None:
    try:
        await oberkared.get_or_create_user(message.from_user.id)
        await message.answer("Главное меню:", reply_markup=main_menu())
    except Exception:
        log.exception("cmd_start failed")


@router.callback_query(F.data == "menu")
async def cb_menu(call: CallbackQuery) -> None:
    await call.message.edit_text("Главное меню:", reply_markup=main_menu())


@router.callback_query(F.data == "subscription_stub")
async def cb_subscription(call: CallbackQuery) -> None:
    await call.message.edit_text("Раздел в разработке.", reply_markup=back_menu())


@router.callback_query(F.data == "find_start")
async def cb_find(call: CallbackQuery) -> None:
    await call.message.edit_text(
        "Отправьте ссылку на результаты поиска Авито (сортировка по дате).",
        reply_markup=back_menu(),
    )


@router.message(F.text.startswith("http"))
async def handle_link(message: Message) -> None:
    try:
        url = message.text.strip()
        if "avito.ru" not in url:
            await message.answer("Похоже, это не ссылка Авито. Попробуйте ещё раз.")
            return
        await oberkared.add_search(message.from_user.id, url)
        await message.answer("✅ Поиск добавлен. Парсер скоро проверит.", reply_markup=back_menu())
    except Exception:
        log.exception("handle_link failed")


@router.callback_query(F.data == "my_searches")
async def cb_my_searches(call: CallbackQuery) -> None:
    try:
        searches = await oberkared.get_user_searches(call.from_user.id, limit=3)
        if not searches:
            await call.message.edit_text("У вас пока нет поисков.", reply_markup=back_menu())
            return
        kb = [
            [InlineKeyboardButton(
                text=f"avito.ru · {s['url'][-6:]}",
                callback_data=f"search:{s['id']}",
            )]
            for s in searches
        ]
        kb.append([InlineKeyboardButton(text="◀️ Назад", callback_data="menu")])
        await call.message.edit_text(
            "Ваши поиски:",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=kb),
        )
    except Exception:
        log.exception("cb_my_searches failed")


@router.callback_query(F.data.startswith("search:"))
async def cb_search_detail(call: CallbackQuery) -> None:
    try:
        search_id = int(call.data.split(":", 1)[1])
        items = await oberkared.get_search_items(search_id, limit=5)
        if not items:
            await call.message.edit_text(
                "Парсер ещё ничего не нашёл по этому поиску.",
                reply_markup=back_menu(),
            )
            return
        text = "\\n\\n".join(
            f"• {it['title']} — {it['price']}₽\\n{it['url']}" for it in items
        )
        await call.message.edit_text(text, reply_markup=back_menu())
    except Exception:
        log.exception("cb_search_detail failed")
''',

    "logic/Tg/Addmins.py": '''\
# MVP STUB — реализация в следующей итерации. Сигнатура фиксирована.
"""Хэндлеры администратора (заглушка)."""
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

router = Router()


@router.message(Command("admin"))
async def cmd_admin(message: Message) -> None:
    await message.answer("Админка в разработке.")
''',

    # ───────────────────────── logic/Parser/ ─────────────────────────
    "logic/Parser/__init__.py": "",

    "logic/Parser/Parser.py": '''\
# MVP STUB — реализация в следующей итерации. Сигнатура фиксирована.
"""Ядро парсера (заглушка)."""


async def parse(url: str) -> list[dict]:
    """Открыть ссылку гостем, вернуть карточки объявлений."""
    return []
''',

    "logic/Parser/ANTIBOT.py": '''\
# MVP STUB — реализация в следующей итерации. Сигнатура фиксирована.
"""Маскировка браузера (заглушка)."""


def apply_stealth(page) -> None:
    """Применить stealth-настройки к странице."""
    pass
''',

    "logic/Parser/POISK.py": '''\
# MVP STUB — реализация в следующей итерации. Сигнатура фиксирована.
"""Пост-обработка с ИИ (заглушка)."""


async def filter_items(items: list[dict]) -> list[dict]:
    """Отфильтровать нерелевантные объявления."""
    return items
''',

    "logic/Parser/AI.py": '''\
# MVP STUB — реализация в следующей итерации. Сигнатура фиксирована.
"""Клиент LLM (заглушка)."""


async def ask(prompt: str, text: str) -> str:
    """Отправить промпт и текст в LLM, вернуть ответ."""
    return ""
''',

    # ───────────────────────── system/ ─────────────────────────
    "system/__init__.py": "",

    "system/CONFIG.py": '''\
"""Чтение CONFIG.YAML. Пути приводятся к абсолютным от корня проекта."""
from pathlib import Path
import yaml

_BASE = Path(__file__).resolve().parent.parent  # корень Venv/
_CFG_PATH = Path(__file__).parent / "CONFIG.YAML"

with open(_CFG_PATH, encoding="utf-8") as f:
    _cfg = yaml.safe_load(f)

DB_PATH: str = str(_BASE / _cfg["db_path"])
LOG_PATH: str = str(_BASE / _cfg["log_path"])
DETECTOR_INTERVAL_SEC: int = int(_cfg.get("detector_interval_sec", 600))
''',

    "system/CONFIG.YAML": '''\
db_path: data/sq.bd
log_path: data/bot.log
detector_interval_sec: 600
''',

    "system/.env": '''\
TG_TOKEN=
ADMIN_ID=
''',

    "system/Logger.py": '''\
"""Единый логгер: файл + консоль."""
import logging
from pathlib import Path

from system.CONFIG import LOG_PATH


def get_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")

    sh = logging.StreamHandler()
    sh.setFormatter(fmt)
    logger.addHandler(sh)

    Path(LOG_PATH).parent.mkdir(parents=True, exist_ok=True)
    fh = logging.FileHandler(LOG_PATH, encoding="utf-8")
    fh.setFormatter(fmt)
    logger.addHandler(fh)
    return logger
''',

    "system/Detector.py": '''\
"""Фоновый детектор ошибок в логах."""
import asyncio
from collections import deque
from os import getenv
from pathlib import Path

from aiogram import Bot
from dotenv import load_dotenv

from system.CONFIG import LOG_PATH, DETECTOR_INTERVAL_SEC
from system.Logger import get_logger

load_dotenv()
log = get_logger(__name__)

_sent: deque[str] = deque(maxlen=1000)


async def _check_logs(bot: Bot, admin_id: int) -> None:
    path = Path(LOG_PATH)
    if not path.exists():
        return
    try:
        lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()[-200:]
    except Exception:
        log.exception("Detector: read log failed")
        return
    for line in lines:
        if "error" in line.lower() and line not in _sent:
            try:
                await bot.send_message(
                    admin_id,
                    f"⚠️ В логах ошибка:\\n`{line}`",
                    parse_mode="Markdown",
                )
            except Exception:
                log.exception("Detector: send failed")
            _sent.append(line)


async def start_detector() -> None:
    token = getenv("TG_TOKEN", "")
    admin_id = int(getenv("ADMIN_ID", "0") or 0)
    if not token or not admin_id:
        log.warning("Detector: TG_TOKEN/ADMIN_ID не заданы — детектор выключен")
        while True:
            await asyncio.sleep(3600)
    bot = Bot(token=token)
    log.info("Detector запущен, интервал %ss", DETECTOR_INTERVAL_SEC)
    while True:
        await asyncio.sleep(DETECTOR_INTERVAL_SEC)
        await _check_logs(bot, admin_id)
''',

    # ───────────────────────── system/Bd/ ─────────────────────────
    "system/Bd/__init__.py": "",

    "system/Bd/Sq.py": '''\
"""SQLite-хранилище."""
import aiosqlite

from system.CONFIG import DB_PATH
from system.Logger import get_logger

log = get_logger(__name__)
_conn: aiosqlite.Connection | None = None


async def init() -> None:
    global _conn
    _conn = await aiosqlite.connect(DB_PATH)
    _conn.row_factory = aiosqlite.Row
    await _conn.execute("PRAGMA journal_mode=WAL")
    await _conn.execute("PRAGMA busy_timeout=5000")
    await _conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tg_id INTEGER UNIQUE NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )""")
    await _conn.execute("""
        CREATE TABLE IF NOT EXISTS searches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id),
            url TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )""")
    await _conn.execute("""
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            search_id INTEGER NOT NULL REFERENCES searches(id),
            avito_id TEXT,
            title TEXT,
            price TEXT,
            url TEXT,
            sent_at TEXT DEFAULT CURRENT_TIMESTAMP
        )""")
    await _conn.commit()
    log.info("SQLite инициализирован: %s", DB_PATH)


async def get_or_create_user(tg_id: int) -> int:
    cur = await _conn.execute("SELECT id FROM users WHERE tg_id=?", (tg_id,))
    row = await cur.fetchone()
    if row:
        return row["id"]
    cur = await _conn.execute("INSERT INTO users(tg_id) VALUES(?)", (tg_id,))
    await _conn.commit()
    return cur.lastrowid


async def add_search(tg_id: int, url: str) -> int:
    uid = await get_or_create_user(tg_id)
    cur = await _conn.execute(
        "INSERT INTO searches(user_id, url) VALUES(?, ?)", (uid, url)
    )
    await _conn.commit()
    return cur.lastrowid


async def get_user_searches(tg_id: int, limit: int = 3) -> list[dict]:
    cur = await _conn.execute("""
        SELECT s.id, s.url FROM searches s
        JOIN users u ON u.id = s.user_id
        WHERE u.tg_id = ?
        ORDER BY s.id DESC LIMIT ?
    """, (tg_id, limit))
    rows = await cur.fetchall()
    return [dict(r) for r in rows]


async def get_search_items(search_id: int, limit: int = 5) -> list[dict]:
    cur = await _conn.execute("""
        SELECT title, price, url FROM notifications
        WHERE search_id=? ORDER BY id DESC LIMIT ?
    """, (search_id, limit))
    rows = await cur.fetchall()
    return [dict(r) for r in rows]


async def save_notification(
    search_id: int, avito_id: str, title: str, price: str, url: str
) -> None:
    await _conn.execute("""
        INSERT INTO notifications(search_id, avito_id, title, price, url)
        VALUES (?, ?, ?, ?, ?)
    """, (search_id, avito_id, title, price, url))
    await _conn.commit()
''',

    "system/Bd/Red.py": '''\
# MVP STUB — реализация в следующей итерации. Сигнатура фиксирована.
"""Redis-хранилище (заглушка)."""


def is_seen(search_id: int, avito_id: str) -> bool:
    return False


def mark_seen(search_id: int, avito_id: str) -> None:
    pass


def push(task: dict) -> None:
    pass


def pop() -> dict | None:
    return None
''',

    "system/Bd/oberkared.py": '''\
"""Фасад над Sq + Red. logic/ импортирует только его."""
from system.Bd import Sq, Red
from system.Logger import get_logger

log = get_logger(__name__)


async def get_or_create_user(tg_id: int) -> int:
    return await Sq.get_or_create_user(tg_id)


async def add_search(tg_id: int, url: str) -> int:
    return await Sq.add_search(tg_id, url)


async def get_user_searches(tg_id: int, limit: int = 3) -> list[dict]:
    return await Sq.get_user_searches(tg_id, limit)


async def get_search_items(search_id: int, limit: int = 5) -> list[dict]:
    return await Sq.get_search_items(search_id, limit)


async def mark_seen(search_id: int, avito_id: str) -> None:
    Red.mark_seen(search_id, avito_id)


def is_seen(search_id: int, avito_id: str) -> bool:
    return Red.is_seen(search_id, avito_id)
''',

    # ───────────────────────── data/ ─────────────────────────
    "data/pronts/pront1.txt":
        "ЗАГЛУШКА. Промпт для POISK будет здесь.\n",
    "data/Red.bd": "",
    "data/.gitkeep": "",
}

DIRS: list[str] = [
    "data/pronts",
]


def create_all() -> None:
    for d in DIRS:
        (ROOT / d).mkdir(parents=True, exist_ok=True)

    created, skipped = 0, 0
    for rel, content in FILES.items():
        path = ROOT / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists() and not FORCE:
            skipped += 1
            continue
        path.write_text(content, encoding="utf-8")
        created += 1

    print(f"✅ создано: {created}, пропущено (уже есть): {skipped}")
    if not FORCE and skipped:
        print("   перезапусти с --force, чтобы перезаписать")


if __name__ == "__main__":
    create_all()
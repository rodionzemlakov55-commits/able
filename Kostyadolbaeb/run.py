"""Точка входа: бот + фоновый Detector (ДИАГНОСТИЧЕСКАЯ ВЕРСИЯ)."""
import asyncio
import sys
from system.Logger import get_logger
from system.Bd import porster
from logic.Tg.Tg import start_bot
from system.Detector import start_detector

log = get_logger(__name__)

async def main() -> None:
    print(">>> [DEBUG 1] Начало функции main", flush=True)
    log.info("🚀 Запуск приложения...")

    print(">>> [DEBUG 2] Вызов porster.init()", flush=True)
    log.info("🗄️ Инициализация БД (пул + миграция)...")
    await porster.init()
    print(">>> [DEBUG 3] porster.init() завершен успешно", flush=True)
    log.info("✅ База данных инициализирована")

    try:
        print(">>> [DEBUG 4] Запуск asyncio.gather (бот + детектор)", flush=True)
        log.info("🤖 Запуск бота и детектора...")
        
        # return_exceptions=True позволит увидеть ошибку в задаче, а не просто зависнуть
        tasks = await asyncio.gather(
            start_bot(),
            start_detector(),
            return_exceptions=True
        )
        
        for i, result in enumerate(tasks):
            if isinstance(result, Exception):
                print(f">>> [DEBUG ERROR] Задача {i} упала с ошибкой: {result}", flush=True)
                log.exception(f"❌ Ошибка в задаче {i}: {result}")

    except asyncio.CancelledError:
        print(">>> [DEBUG] Получен сигнал отмены задач", flush=True)
        log.info("🛑 Получен сигнал отмены задач")
    except Exception as e:
        print(f">>> [DEBUG] Критическая ошибка: {e}", flush=True)
        log.exception("❌ Критическая ошибка в одной из задач: %s", e)
    finally:
        print(">>> [DEBUG 5] Вход в блок finally, закрытие БД...", flush=True)
        log.info("🧹 Завершение работы, закрытие пула БД...")
        await porster.close()
        print(">>> [DEBUG 6] Приложение полностью остановлено", flush=True)
        log.info("👋 Приложение остановлено")


if __name__ == "__main__":
    print(">>> [DEBUG 0] Скрипт запущен", flush=True)
    try:
        # Включаем режим отладки asyncio для выявления незавершенных корутин и блокировок
        asyncio.run(main(), debug=True)
    except (KeyboardInterrupt, SystemExit):
        print("\n>>> [DEBUG] Остановлено пользователем (Ctrl+C)", flush=True)
        log.info("⏹️ Остановлено пользователем (Ctrl+C)")
"""Инициализация бота и регистрация роутеров."""
from os import getenv
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.telegram import TelegramAPIServer

from system.Logger import get_logger
from logic.Tg import USERSBUTTOn, Addmins ,klavacnopki

log = get_logger(__name__)


async def start_bot() -> None:
    load_dotenv()
    
    # --- НАСТРОЙКА РАБОТЫ ЧЕРЕЗ CLOUDFLARE WORKER ---
    WORKER_URL = "https://xyuta.rodionzemlakov55.workers.dev"
    
    # Указываем, что все запросы к Telegram идут через наш Worker
    api_server = TelegramAPIServer.from_base(WORKER_URL)
    
    # timeout=60 — даем Worker'у время на ответ
    session = AiohttpSession(api=api_server, timeout=60)
    
    # Передаем сессию в Bot
    bot = Bot(token=getenv("TG_TOKEN", ""), session=session)
    
    dp = Dispatcher()
    dp.include_router(USERSBUTTOn.router)
    dp.include_router(Addmins.router)
    log.info("Бот запущен")
    
    # polling_timeout=5 — важный параметр! Заставляет делать короткие запросы,
    # чтобы Cloudflare Worker не обрывал долгое соединение.
    await dp.start_polling(bot, polling_timeout=5)
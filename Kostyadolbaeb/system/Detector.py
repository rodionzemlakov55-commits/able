"""Фоновый детектор ошибок в логах."""
import asyncio
from collections import deque
from os import getenv
from pathlib import Path

from aiogram import Bot
from dotenv import load_dotenv

from system.conf.CONFIG import LOG_PATH, DETECTOR_INTERVAL_SEC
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
                    f"⚠️ В логах ошибка:\n`{line}`",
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

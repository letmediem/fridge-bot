from __future__ import annotations

import asyncio

from aiogram import Bot, Dispatcher

from src.bot.router import build_router
from src.config import Config
from src.utils.logger import logger, setup_logging


async def main() -> None:
    config = Config.load()
    setup_logging(config.log_level)

    bot = Bot(token=config.telegram_token)
    dispatcher = Dispatcher()
    dispatcher.include_router(build_router(config))

    logger.info("Starting bot")
    await dispatcher.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

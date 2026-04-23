from __future__ import annotations

import asyncio

from aiogram import Bot, Dispatcher
from aiogram.types import BotCommand

from src.bot.router import build_router
from src.config import Config
from src.utils.logger import logger, setup_logging


BOT_COMMANDS = [
    BotCommand(command="start", description="Инструкция и приветствие"),
    BotCommand(command="help", description="Список команд"),
    BotCommand(command="favorites", description="Любимые рецепты"),
]


async def main() -> None:
    config = Config.load()
    setup_logging(config.log_level)

    bot = Bot(token=config.telegram_token)
    await bot.set_my_commands(BOT_COMMANDS)
    dispatcher = Dispatcher()
    dispatcher.include_router(build_router(config))

    logger.info("Starting bot")
    await dispatcher.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

from __future__ import annotations

import io
from html import escape

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

from src.config import Config
from src.services.cv_detector import CVDetector
from src.services.recipe_api import RecipeAPI, RecipeSuggestion
from src.utils.logger import logger


HELP_TEXT = (
    "👋 Привет! Я помощник по продуктам и рецептам.\n\n"
    "Доступные команды:\n"
    "/start - приветствие и инструкция\n"
    "/help - показать список команд\n\n"
    "Что я умею:\n"
    "🥕 распознавать продукты на фото;\n"
    "📋 перечислять найденные ингредиенты;\n"
    "🍽 предлагать идеи для блюд и рецептов.\n\n"
    "Что делать:\n"
    "1. Отправь фото холодильника или продуктов.\n"
    "2. Дождись распознавания.\n"
    "3. Получи список ингредиентов и рецепты."
)


def build_router(config: Config) -> Router:
    router = Router()
    detector = CVDetector(config)
    recipe_api = RecipeAPI(config)

    @router.message(CommandStart())
    async def start_handler(message: Message) -> None:
        await message.answer(HELP_TEXT)

    @router.message(Command("help"))
    async def help_handler(message: Message) -> None:
        await message.answer(HELP_TEXT)

    @router.message(F.photo)
    async def photo_handler(message: Message) -> None:
        photo = message.photo[-1]
        telegram_file = await message.bot.get_file(photo.file_id)
        buffer = io.BytesIO()
        await message.bot.download_file(telegram_file.file_path, destination=buffer)
        image_bytes = buffer.getvalue()

        logger.info("Processing user photo")
        ingredients = detector.detect(image_bytes)

        if not ingredients:
            await message.answer(
                "😕 Не удалось надёжно распознать продукты.\n\n"
                "Попробуй прислать более чёткое фото или проверь настройки Roboflow-модели."
            )
            return

        recipes = recipe_api.get_recipes(ingredients)
        response_text = _build_response(ingredients, recipes)

        await message.answer(
            response_text,
            parse_mode="HTML",
            disable_web_page_preview=True,
        )

    @router.message()
    async def fallback_handler(message: Message) -> None:
        await message.answer(
            "🤖 Я понимаю команды /start и /help, а ещё умею обрабатывать фотографии продуктов.\n\n"
            "Отправь фото холодильника или продуктов, и я предложу идеи для готовки."
        )

    return router


def _build_response(ingredients: list[str], recipes: list[RecipeSuggestion]) -> str:
    ingredients_text = ", ".join(escape(item) for item in ingredients)
    recipe_titles = _format_recipe_titles(recipes)
    recipe_links = _format_recipe_links(recipes)

    parts = [
        f"🧺 <b>Нашёл продукты:</b>\n{ingredients_text}",
        f"🍽 <b>Идеи, что приготовить:</b>\n{recipe_titles}",
    ]

    if recipe_links:
        parts.append(f"🔗 <b>Ссылки на рецепты:</b>\n{recipe_links}")

    return "\n\n".join(parts)


def _format_recipe_titles(recipes: list[RecipeSuggestion]) -> str:
    return "\n".join(f"{index}. {escape(recipe.title)}" for index, recipe in enumerate(recipes, start=1))


def _format_recipe_links(recipes: list[RecipeSuggestion]) -> str:
    links: list[str] = []
    for index, recipe in enumerate(recipes, start=1):
        if recipe.url:
            links.append(f'{index}. <a href="{escape(recipe.url)}">Открыть рецепт</a>')

    return "\n".join(links)

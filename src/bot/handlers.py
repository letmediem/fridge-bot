from __future__ import annotations

import io
from html import escape

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from src.config import Config
from src.services.cv_detector import CVDetector
from src.services.favorites_store import FavoriteRecipe, FavoritesStore
from src.services.recipe_api import RecipeAPI, RecipeSuggestion
from src.utils.logger import logger


HELP_TEXT = (
    "👋 Привет! Я помощник по продуктам и рецептам.\n\n"
    "Доступные команды:\n"
    "/start - приветствие и инструкция\n"
    "/help - показать список команд\n"
    "/favorites - показать сохранённые рецепты\n\n"
    "Что я умею:\n"
    "🥕 распознавать продукты на фото;\n"
    "📋 перечислять найденные ингредиенты;\n"
    "🍽 предлагать идеи для блюд и рецептов;\n"
    "❤️ сохранять понравившиеся рецепты.\n\n"
    "Что делать:\n"
    "1. Отправь фото холодильника или продуктов.\n"
    "2. Дождись распознавания.\n"
    "3. Сохрани понравившийся рецепт кнопкой."
)

PROCESSING_TEXT = (
    "🧠 Смотрю на фото и думаю, что можно приготовить...\n\n"
    "Это может занять несколько секунд."
)


def build_router(config: Config) -> Router:
    router = Router()
    detector = CVDetector(config)
    recipe_api = RecipeAPI(config)
    favorites_store = FavoritesStore()
    recipe_cache: dict[str, RecipeSuggestion] = {}

    @router.message(CommandStart())
    async def start_handler(message: Message) -> None:
        await message.answer(HELP_TEXT)

    @router.message(Command("help"))
    async def help_handler(message: Message) -> None:
        await message.answer(HELP_TEXT)

    @router.message(Command("favorites"))
    async def favorites_handler(message: Message) -> None:
        user_id = message.from_user.id if message.from_user else 0
        await _send_favorites(message, user_id, favorites_store)

    @router.message(F.photo)
    async def photo_handler(message: Message) -> None:
        thinking_message = await message.answer(PROCESSING_TEXT)

        photo = message.photo[-1]
        telegram_file = await message.bot.get_file(photo.file_id)
        buffer = io.BytesIO()
        await message.bot.download_file(telegram_file.file_path, destination=buffer)
        image_bytes = buffer.getvalue()

        logger.info("Processing user photo")
        ingredients = detector.detect(image_bytes)

        if not ingredients:
            await thinking_message.edit_text(
                "😕 Не удалось надёжно распознать продукты.\n\n"
                "Попробуй прислать более чёткое фото или проверь настройки Roboflow-модели."
            )
            return

        recipes = recipe_api.get_recipes(ingredients)
        response_text = _build_response(ingredients, recipes)
        keyboard = _build_recipe_keyboard(recipes, recipe_cache)

        await thinking_message.edit_text(
            response_text,
            parse_mode="HTML",
            disable_web_page_preview=True,
            reply_markup=keyboard,
        )

    @router.callback_query(F.data.startswith("fav:add:"))
    async def add_favorite_callback(callback: CallbackQuery) -> None:
        user_id = callback.from_user.id
        recipe_key = callback.data.split(":", 2)[2]
        recipe = recipe_cache.get(recipe_key)

        if not recipe:
            await callback.answer("Рецепт уже недоступен, попробуй отправить фото ещё раз.", show_alert=True)
            return

        added = favorites_store.add(user_id, FavoriteRecipe(title=recipe.title, url=recipe.url))
        if added:
            await callback.answer("Рецепт сохранён в избранное ❤️")
        else:
            await callback.answer("Этот рецепт уже есть в избранном")

    @router.callback_query(F.data.startswith("fav:remove:"))
    async def remove_favorite_callback(callback: CallbackQuery) -> None:
        user_id = callback.from_user.id
        recipe_key = callback.data.split(":", 2)[2]
        favorites = favorites_store.list(user_id)

        try:
            recipe = favorites[int(recipe_key)]
        except (ValueError, IndexError):
            await callback.answer("Не удалось найти рецепт для удаления.", show_alert=True)
            return

        removed = favorites_store.remove(user_id, recipe)
        if not removed:
            await callback.answer("Рецепт уже удалён.", show_alert=False)
            return

        text, keyboard = _build_favorites_view(favorites_store.list(user_id))
        await callback.message.edit_text(
            text,
            parse_mode="HTML",
            disable_web_page_preview=True,
            reply_markup=keyboard,
        )
        await callback.answer("Рецепт удалён из избранного 🗑")

    @router.message()
    async def fallback_handler(message: Message) -> None:
        await message.answer(
            "🤖 Я понимаю команды /start, /help и /favorites, а ещё умею обрабатывать фотографии продуктов.\n\n"
            "Отправь фото холодильника или продуктов, и я предложу идеи для готовки."
        )

    return router


async def _send_favorites(message: Message, user_id: int, favorites_store: FavoritesStore) -> None:
    favorites = favorites_store.list(user_id)
    text, keyboard = _build_favorites_view(favorites)
    await message.answer(text, parse_mode="HTML", disable_web_page_preview=True, reply_markup=keyboard)


def _build_favorites_view(
    favorites: list[FavoriteRecipe],
) -> tuple[str, InlineKeyboardMarkup | None]:
    if not favorites:
        return (
            "🤍 Пока нет сохранённых рецептов. Сначала отправь фото и добавь что-нибудь в избранное.",
            None,
        )

    lines = ["❤️ <b>Любимые рецепты:</b>"]
    buttons: list[list[InlineKeyboardButton]] = []

    for index, recipe in enumerate(favorites, start=1):
        title = escape(recipe.title)
        if recipe.url:
            lines.append(f'{index}. {title} — <a href="{escape(recipe.url)}">Открыть рецепт</a>')
        else:
            lines.append(f"{index}. {title}")

        buttons.append(
            [
                InlineKeyboardButton(
                    text=f"🗑 Удалить {index}",
                    callback_data=f"fav:remove:{index - 1}",
                )
            ]
        )

    return "\n".join(lines), InlineKeyboardMarkup(inline_keyboard=buttons)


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

    parts.append("❤️ <b>Избранное:</b>\nНажми кнопку ниже, чтобы сохранить понравившийся рецепт.")

    return "\n\n".join(parts)


def _format_recipe_titles(recipes: list[RecipeSuggestion]) -> str:
    return "\n".join(f"{index}. {escape(recipe.title)}" for index, recipe in enumerate(recipes, start=1))


def _format_recipe_links(recipes: list[RecipeSuggestion]) -> str:
    links: list[str] = []
    for index, recipe in enumerate(recipes, start=1):
        if recipe.url:
            links.append(f'{index}. <a href="{escape(recipe.url)}">Открыть рецепт</a>')

    return "\n".join(links)


def _build_recipe_keyboard(
    recipes: list[RecipeSuggestion],
    recipe_cache: dict[str, RecipeSuggestion],
) -> InlineKeyboardMarkup | None:
    buttons: list[list[InlineKeyboardButton]] = []

    for index, recipe in enumerate(recipes, start=1):
        recipe_key = f"recipe_{index}_{abs(hash((recipe.title, recipe.url)))}"
        recipe_cache[recipe_key] = recipe
        buttons.append(
            [
                InlineKeyboardButton(
                    text=f"❤️ Сохранить {index}",
                    callback_data=f"fav:add:{recipe_key}",
                )
            ]
        )

    if not buttons:
        return None

    return InlineKeyboardMarkup(inline_keyboard=buttons)

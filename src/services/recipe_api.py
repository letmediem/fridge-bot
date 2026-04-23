from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

import requests

from src.config import Config


@dataclass
class RecipeSuggestion:
    title: str
    url: str | None = None


class RecipeAPI:
    def __init__(self, config: Config) -> None:
        self.api_key = config.spoonacular_key
        self.recipe_limit = config.recipe_limit
        self.base_url = "https://api.spoonacular.com/recipes"

    def get_recipes(self, ingredients: list[str]) -> list[RecipeSuggestion]:
        normalized = [item.strip().lower() for item in ingredients if item.strip()]
        if not normalized:
            return []

        if self.api_key:
            recipes = self._fetch_from_spoonacular(normalized)
            if recipes:
                return recipes

        return self._build_local_recipes(normalized)

    def _fetch_from_spoonacular(self, ingredients: list[str]) -> list[RecipeSuggestion]:
        params = {
            "apiKey": self.api_key,
            "ingredients": ",".join(ingredients),
            "number": self.recipe_limit,
            "ranking": 1,
            "ignorePantry": True,
        }
        response = requests.get(
            f"{self.base_url}/findByIngredients",
            params=params,
            timeout=15,
        )
        response.raise_for_status()
        recipes: list[dict[str, Any]] = response.json()

        suggestions: list[RecipeSuggestion] = []
        for recipe in recipes:
            title = recipe.get("title")
            recipe_id = recipe.get("id")
            if not title:
                continue

            slug = self._slugify(title)
            url = f"https://spoonacular.com/recipes/{slug}-{recipe_id}" if recipe_id else None
            suggestions.append(RecipeSuggestion(title=title, url=url))

        return suggestions

    def _build_local_recipes(self, ingredients: list[str]) -> list[RecipeSuggestion]:
        primary = ", ".join(ingredients[:3])
        recipes = [
            f"Овощная сковорода с {primary}",
            f"Запечённые продукты из холодильника: {primary}",
            f"Быстрый салат или боул с {primary}",
        ]

        if any(item in ingredients for item in {"egg", "eggs", "яйцо", "яйца"}):
            recipes.append(f"Омлет с начинкой из {primary}")
        if any(item in ingredients for item in {"cheese", "сыр"}):
            recipes.append(f"Горячие тосты или запеканка с {primary}")

        unique_recipes: list[RecipeSuggestion] = []
        seen: set[str] = set()
        for recipe in recipes:
            if recipe not in seen:
                seen.add(recipe)
                unique_recipes.append(RecipeSuggestion(title=recipe))

        return unique_recipes[: self.recipe_limit]

    @staticmethod
    def _slugify(title: str) -> str:
        slug = re.sub(r"[^a-z0-9]+", "-", title.lower())
        return slug.strip("-")

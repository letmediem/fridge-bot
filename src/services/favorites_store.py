from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass
class FavoriteRecipe:
    title: str
    url: str | None = None


class FavoritesStore:
    def __init__(self, path: str = "data/favorites.json") -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def add(self, user_id: int, recipe: FavoriteRecipe) -> bool:
        data = self._load()
        user_key = str(user_id)
        recipes = data.setdefault(user_key, [])

        if any(item.get("title") == recipe.title and item.get("url") == recipe.url for item in recipes):
            return False

        recipes.append(asdict(recipe))
        self._save(data)
        return True

    def list(self, user_id: int) -> list[FavoriteRecipe]:
        data = self._load()
        recipes = data.get(str(user_id), [])
        return [FavoriteRecipe(**item) for item in recipes]

    def remove(self, user_id: int, recipe: FavoriteRecipe) -> bool:
        data = self._load()
        user_key = str(user_id)
        recipes = data.get(user_key, [])

        filtered = [
            item
            for item in recipes
            if not (item.get("title") == recipe.title and item.get("url") == recipe.url)
        ]

        if len(filtered) == len(recipes):
            return False

        if filtered:
            data[user_key] = filtered
        else:
            data.pop(user_key, None)

        self._save(data)
        return True

    def _load(self) -> dict[str, list[dict[str, str | None]]]:
        if not self.path.exists():
            return {}

        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return {}

    def _save(self, data: dict[str, list[dict[str, str | None]]]) -> None:
        self.path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

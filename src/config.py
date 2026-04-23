from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

from src.services.vault_client import VaultClient

load_dotenv()


def _get_env(name: str, default: str | None = None) -> str | None:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return value


@dataclass
class Config:
    telegram_token: str
    spoonacular_key: str | None
    roboflow_key: str | None
    roboflow_workspace: str
    roboflow_project: str
    roboflow_version: int
    roboflow_confidence: int
    roboflow_overlap: int
    recipe_limit: int
    log_level: str

    @classmethod
    def load(cls) -> "Config":
        secrets = VaultClient().get_secrets()

        telegram_token = secrets.get("TELEGRAM_BOT_TOKEN") or _get_env("TELEGRAM_BOT_TOKEN")
        if not telegram_token:
            raise ValueError("TELEGRAM_BOT_TOKEN is required")

        spoonacular_key = secrets.get("SPOONACULAR_API_KEY") or _get_env("SPOONACULAR_API_KEY")
        roboflow_key = secrets.get("ROBOFLOW_API_KEY") or _get_env("ROBOFLOW_API_KEY")
        roboflow_workspace = secrets.get("ROBOFLOW_WORKSPACE") or _get_env("ROBOFLOW_WORKSPACE", "your-workspace")
        roboflow_project = secrets.get("ROBOFLOW_PROJECT") or _get_env("ROBOFLOW_PROJECT", "fridge-contents")

        return cls(
            telegram_token=telegram_token,
            spoonacular_key=spoonacular_key,
            roboflow_key=roboflow_key,
            roboflow_workspace=roboflow_workspace,
            roboflow_project=roboflow_project,
            roboflow_version=int(secrets.get("ROBOFLOW_VERSION") or _get_env("ROBOFLOW_VERSION", "1")),
            roboflow_confidence=int(secrets.get("ROBOFLOW_CONFIDENCE") or _get_env("ROBOFLOW_CONFIDENCE", "40")),
            roboflow_overlap=int(secrets.get("ROBOFLOW_OVERLAP") or _get_env("ROBOFLOW_OVERLAP", "30")),
            recipe_limit=int(secrets.get("RECIPE_LIMIT") or _get_env("RECIPE_LIMIT", "5")),
            log_level=secrets.get("LOG_LEVEL") or _get_env("LOG_LEVEL", "INFO") or "INFO",
        )

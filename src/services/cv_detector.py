from __future__ import annotations

import tempfile
from pathlib import Path

from roboflow import Roboflow

from src.config import Config


class CVDetector:
    def __init__(self, config: Config) -> None:
        self.config = config
        self.model = None

        if config.roboflow_key:
            rf = Roboflow(api_key=config.roboflow_key)
            project = rf.workspace(config.roboflow_workspace).project(config.roboflow_project)
            self.model = project.version(config.roboflow_version).model

    def detect(self, image_bytes: bytes) -> list[str]:
        if not self.model:
            return []

        with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as temp_file:
            temp_file.write(image_bytes)
            temp_path = Path(temp_file.name)

        try:
            result = self.model.predict(
                str(temp_path),
                confidence=self.config.roboflow_confidence,
                overlap=self.config.roboflow_overlap,
            ).json()
        finally:
            temp_path.unlink(missing_ok=True)

        predictions = result.get("predictions", [])
        seen: set[str] = set()
        ingredients: list[str] = []

        for prediction in predictions:
            ingredient = str(prediction.get("class", "")).strip().lower()
            if ingredient and ingredient not in seen:
                seen.add(ingredient)
                ingredients.append(ingredient)

        return ingredients

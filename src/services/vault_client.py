from __future__ import annotations

import os

import hvac


class VaultClient:
    def __init__(self) -> None:
        self.url = os.getenv("VAULT_URL")
        self.role_id = os.getenv("VAULT_ROLE_ID")
        self.secret_id = os.getenv("VAULT_SECRET_ID")
        self.secret_path = os.getenv("VAULT_SECRET_PATH", "fridge-bot")

    def get_secrets(self) -> dict[str, str]:
        if not all([self.url, self.role_id, self.secret_id]):
            return {}

        client = hvac.Client(url=self.url)
        client.auth.approle.login(role_id=self.role_id, secret_id=self.secret_id)

        response = client.secrets.kv.v2.read_secret_version(path=self.secret_path)
        return response.get("data", {}).get("data", {})

# Vault Setup

## Локальный запуск

```powershell
docker compose up -d vault
```

Vault будет доступен на `http://127.0.0.1:8200`.

## Первичная инициализация

Открой shell в контейнере:

```powershell
docker exec -it fridge-bot-vault sh
```

Внутри контейнера:

```sh
export VAULT_ADDR=http://127.0.0.1:8200
vault operator init -key-shares=1 -key-threshold=1
```

Сохрани:

- `Unseal Key 1`
- `Initial Root Token`

Затем распечатай Vault:

```sh
vault operator unseal <UNSEAL_KEY>
export VAULT_TOKEN=<ROOT_TOKEN>
```

После `docker compose down` данные сохраняются в volume `vault-data`, но после нового старта Vault снова нужно будет `unseal` тем же `UNSEAL_KEY`.

## Подготовка AppRole

```sh
vault secrets enable -path=secret kv-v2
vault policy write fridge-bot /vault/config/fridge-bot-policy.hcl
vault auth enable approle
vault write auth/approle/role/fridge-bot token_policies="fridge-bot"
vault read auth/approle/role/fridge-bot/role-id
vault write -f auth/approle/role/fridge-bot/secret-id
```

Сохрани `role_id` и `secret_id` для `.env`.

## Секреты проекта

```sh
vault kv put secret/fridge-bot \
  TELEGRAM_BOT_TOKEN="telegram-token" \
  SPOONACULAR_API_KEY="spoonacular-key" \
  ROBOFLOW_API_KEY="roboflow-key" \
  ROBOFLOW_WORKSPACE="roboflow-workspace" \
  ROBOFLOW_PROJECT="fridge-contents" \
  ROBOFLOW_VERSION="1" \
  ROBOFLOW_CONFIDENCE="40" \
  ROBOFLOW_OVERLAP="30" \
  RECIPE_LIMIT="5"
```

Проверка:

```sh
vault kv get secret/fridge-bot
```

## Локальный `.env`

Для запуска бота в Docker:

```env
VAULT_URL=http://vault:8200
VAULT_ROLE_ID=your-role-id
VAULT_SECRET_ID=your-secret-id
VAULT_SECRET_PATH=fridge-bot
LOG_LEVEL=INFO
```

Для запуска бота локально с хоста:

```env
VAULT_URL=http://127.0.0.1:8200
VAULT_ROLE_ID=your-role-id
VAULT_SECRET_ID=your-secret-id
VAULT_SECRET_PATH=fridge-bot
LOG_LEVEL=INFO
```

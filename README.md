# Fridge Bot

Telegram-бот для распознавания продуктов на фото и подбора рецептов.

## Что умеет

- принимает фото из Telegram;
- отправляет снимок в Roboflow для распознавания ингредиентов;
- подбирает рецепты через Spoonacular;
- если внешнего API нет, предлагает простые локальные идеи;
- читает секреты из HashiCorp Vault.

## Структура

- `src/main.py` - запуск бота;
- `src/config.py` - загрузка конфигурации;
- `src/bot/` - Telegram-обработчики;
- `src/services/cv_detector.py` - Roboflow-интеграция;
- `src/services/recipe_api.py` - рецепты;
- `src/services/vault_client.py` - чтение секретов из Vault;
- `infra/vault/` - policy, конфиг и инструкция по Vault.

## Локальный Vault

Vault запускается отдельно и требует ручного `init` и `unseal`.

Поднять Vault:

```powershell
docker compose up -d vault
```

Подробные шаги в [infra/vault/SETUP.md](/e:/tg_bot_v1/fridge-bot/infra/vault/SETUP.md).

## Локальный `.env`

Для запуска бота в Docker:

```env
VAULT_URL=http://vault:8200
VAULT_ROLE_ID=your-role-id
VAULT_SECRET_ID=your-secret-id
VAULT_SECRET_PATH=fridge-bot
LOG_LEVEL=INFO
```

## Что лежит в Vault

По пути `fridge-bot` должны лежать:

- `TELEGRAM_BOT_TOKEN`
- `SPOONACULAR_API_KEY`
- `ROBOFLOW_API_KEY`
- `ROBOFLOW_WORKSPACE`
- `ROBOFLOW_PROJECT`
- `ROBOFLOW_VERSION`
- `ROBOFLOW_CONFIDENCE`
- `ROBOFLOW_OVERLAP`
- `RECIPE_LIMIT`

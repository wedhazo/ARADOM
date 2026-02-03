# Minimal Aradom Pharmacy Bot

## What it is
Minimal Telegram bot for Aradom Pharmacy with basic commands and admin registration.

## Features
- /start → welcome message + logs chat_id/username
- /myid → returns your Telegram ID
- /register_admin <key> → stores your chat_id in admins.json

## Quick start (local)
1) Create .env and set values:

```
cp .env.example .env
```

Edit .env:

```
BOT_TOKEN=YOUR_TOKEN_HERE
ADMIN_SETUP_KEY=YOUR_SECRET_HERE
```

2) Install and run:

```
pip install -r requirements.txt
python bot.py
```

## Quick start (Docker + Postgres)
1) Create .env as above.

2) Run:

```
docker-compose up --build
```

## Environment variables
- BOT_TOKEN: Telegram bot token (required)
- ADMIN_SETUP_KEY: secret for /register_admin
- DATABASE_URL: optional (used only for Docker compose demo)

## Commands
- /start
- /myid
- /register_admin <key>

## Troubleshooting
- BOT_TOKEN missing: ensure minimal/.env exists and has BOT_TOKEN.
- Wrong .env location: the bot loads .env from the script directory.
- Postgres not ready: wait for db healthcheck, then restart the app.

## Common errors
- “BOT_TOKEN is required”: .env missing or BOT_TOKEN empty.
- “Connection refused” to db: Postgres not healthy yet.

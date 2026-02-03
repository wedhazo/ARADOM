# ኣርዓዶም ፋርማሲ (Aradom Pharmacy) 💊 Telegram Bot

Production-ready Telegram bot for pharmacy operations using python-telegram-bot v20+.

## Features
- 🛒 Product catalog with pagination and search
- 📦 Order placement with delivery/pickup
- 🧾 Refill requests with prescription upload
- 🧑‍⚕️ Ask Pharmacist (info only) with FAQ + escalation
- ☎️ Support tickets
- Admin notifications and order status updates

## Setup

### 1) Create environment file
Copy .env.example to .env and fill in BOT_TOKEN and ADMIN_IDS.

```
cp .env.example .env
```

### 2) Local run (SQLite)
Set DATABASE_URL to SQLite in .env:

```
DATABASE_URL=sqlite:///./aradom.db
```

Then run:

```
python -m app.main
```

### 3) Docker (Postgres)

```
docker-compose up --build
```

## Admin
- Set ADMIN_IDS as comma-separated Telegram user IDs in .env.
- Admins receive notifications for new orders, refill requests, pharmacist questions, and support tickets.

## Security & Compliance Notes ⚠️
- Never approve prescriptions automatically.
- Do not provide diagnosis or treatment plans.
- All replies include the disclaimer: "General information only, not medical advice."
- Prescription uploads and personal info are handled only in private chat.
- Input is sanitized to prevent Markdown/HTML injection.

## Project Structure

/app
  main.py
  config.py
  logging_config.py
  db.py
  models.py
  services/
  handlers/
  utils/

## Tests (optional)
Add tests for services in a separate tests/ folder.

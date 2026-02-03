from __future__ import annotations

import json
import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters


BOT_TOKEN = ""
ADMIN_SETUP_KEY = ""

ADMINS_PATH = Path(__file__).with_name("admins.json")


logger = logging.getLogger("aradom_minimal_bot")


def _load_env() -> Path | None:
    base_dir = Path(__file__).resolve().parent
    env_path = base_dir / ".env"
    env_example_path = base_dir / ".env.example"

    if env_path.exists():
        load_dotenv(dotenv_path=env_path)
        return env_path

    if env_example_path.exists():
        load_dotenv(dotenv_path=env_example_path)
        logger.warning(".env not found; loaded .env.example read-only")
        return env_example_path

    logger.warning("No .env or .env.example found in %s", base_dir)
    return None


def _debug_env(loaded_path: Path | None) -> None:
    logger.info("Env loaded from: %s", str(loaded_path) if loaded_path else "none")
    logger.info("BOT_TOKEN set: %s", bool(os.getenv("BOT_TOKEN")))


def _load_admins() -> set[int]:
    if not ADMINS_PATH.exists():
        return set()
    try:
        data = json.loads(ADMINS_PATH.read_text(encoding="utf-8"))
        return set(int(x) for x in data if str(x).isdigit())
    except Exception:
        logger.exception("Failed to load admins.json")
        return set()


def _save_admins(admins: set[int]) -> None:
    ADMINS_PATH.write_text(json.dumps(sorted(admins)), encoding="utf-8")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    chat_id = update.effective_chat.id if update.effective_chat else None
    username = user.username if user else None

    logger.info("/start from chat_id=%s username=%s", chat_id, username)

    await update.effective_message.reply_text("Welcome to ኣርዓዶም ፋርማሲ 💊")


async def myid(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id if update.effective_chat else None
    logger.info("/myid from chat_id=%s", chat_id)
    await update.effective_message.reply_text(f"Your Telegram ID is: {chat_id} ✅")


async def register_admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id if update.effective_chat else None
    logger.info("/register_admin from chat_id=%s", chat_id)

    if not ADMIN_SETUP_KEY:
        await update.effective_message.reply_text("Admin setup is disabled ⚠️")
        return

    if not context.args:
        await update.effective_message.reply_text("Usage: /register_admin <key>")
        return

    key = context.args[0]
    if key != ADMIN_SETUP_KEY:
        await update.effective_message.reply_text("Invalid key ❌")
        return

    admins = _load_admins()
    admins.add(int(chat_id))
    _save_admins(admins)

    await update.effective_message.reply_text("Admin registered ✅")


async def fallback_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle unknown text messages."""
    await update.effective_message.reply_text(
        "Welcome to ኣርዓዶም ፋርማሲ 💊\n\n"
        "Available commands:\n"
        "/start - Start the bot\n"
        "/myid - Get your Telegram ID\n\n"
        "This is a minimal bot. For full features, please contact support."
    )


def _setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    logging.getLogger("httpx").setLevel(logging.WARNING)


def main() -> None:
    _setup_logging()

    loaded_path = _load_env()
    _debug_env(loaded_path)

    global BOT_TOKEN, ADMIN_SETUP_KEY
    BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
    ADMIN_SETUP_KEY = os.getenv("ADMIN_SETUP_KEY", "").strip()

    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN is required")

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("myid", myid))
    app.add_handler(CommandHandler("register_admin", register_admin))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, fallback_message))

    logger.info("Bot started")
    app.run_polling()


if __name__ == "__main__":
    main()

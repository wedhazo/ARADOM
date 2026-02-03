from __future__ import annotations

from telegram import Update
from telegram.ext import ContextTypes

from app.utils.keyboards import main_menu
from app.utils.texts import private_chat_only_text, welcome_text
from app.utils.validators import is_private_chat
from app.handlers.channel import check_subscription, subscription_required


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_private_chat(update):
        await update.effective_message.reply_text(private_chat_only_text())
        return
    
    cfg = context.application.bot_data["config"]
    
    # Check if user is subscribed to channel (if channel is configured)
    if cfg.channel_username and not await check_subscription(update, context):
        await subscription_required(update, context)
        return
    
    await update.effective_message.reply_text(welcome_text(cfg.pharmacy_name), reply_markup=main_menu())

from __future__ import annotations

from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler

from app.db import get_session
from app.services.support_service import create_ticket
from app.services.user_service import get_or_create_user
from app.services.admin_service import notify_admins, notify_admins_with_attachment
from app.utils.keyboards import back_main_menu, support_menu, chat_support_button
from app.utils.texts import (
    support_title,
    support_received_text,
    admin_new_support_text,
    private_chat_only_text,
    support_issue_prompt,
    support_attachment_prompt,
    rate_limit_text,
)
from app.utils.validators import is_private_chat, validate_text_length

SUPPORT_TYPE = 1
SUPPORT_MESSAGE = 2
SUPPORT_ATTACHMENT = 3


async def start_support(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not is_private_chat(update):
        await update.effective_message.reply_text(private_chat_only_text())
        return ConversationHandler.END
    limiter = context.application.bot_data["rate_limiter"]
    if not limiter.allow(update.effective_user.id, "support_start", 5, 60):
        await update.effective_message.reply_text(rate_limit_text())
        return ConversationHandler.END
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(support_title(), reply_markup=support_menu())
    else:
        await update.effective_message.reply_text(support_title(), reply_markup=support_menu())
    return SUPPORT_TYPE


async def set_type(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.callback_query.answer()
    _, t = update.callback_query.data.split(":", 1)
    context.user_data["support_type"] = t
    await update.callback_query.edit_message_text(support_issue_prompt(), reply_markup=back_main_menu())
    return SUPPORT_MESSAGE


async def set_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message or not validate_text_length(update.message.text, 500):
        await update.effective_message.reply_text(support_issue_prompt(), reply_markup=back_main_menu())
        return SUPPORT_MESSAGE
    context.user_data["support_message"] = update.message.text.strip()
    await update.effective_message.reply_text(support_attachment_prompt(), reply_markup=back_main_menu())
    return SUPPORT_ATTACHMENT


async def set_attachment(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    file_id = None
    file_type = None
    if update.message and update.message.photo:
        file_id = update.message.photo[-1].file_id
        file_type = "photo"
    elif update.message and update.message.document:
        file_id = update.message.document.file_id
        file_type = "document"
    elif update.message and update.message.text and update.message.text.lower() == "skip":
        file_id = None

    cfg = context.application.bot_data["config"]
    session_factory = context.application.bot_data["session_factory"]
    with get_session(session_factory) as session:
        user = get_or_create_user(
            session,
            update.effective_user.id,
            update.effective_user.username,
            update.effective_user.full_name,
        )
        ticket = create_ticket(
            session=session,
            user_id=user.id,
            ticket_type="SUPPORT",
            message=f"{context.user_data['support_type']} - {context.user_data['support_message']}",
            attachment_file_id=file_id,
            attachment_type=file_type,
        )
    await notify_admins(
        context.application,
        cfg.admin_ids,
        admin_new_support_text(context.user_data["support_message"]),
    )
    if file_id:
        await notify_admins_with_attachment(
            context.application,
            cfg.admin_ids,
            admin_new_support_text(context.user_data["support_message"]),
            file_id,
            file_type or "document",
        )
    await update.effective_message.reply_text(
        support_received_text(), reply_markup=chat_support_button(cfg.support_username)
    )
    context.user_data.clear()
    return ConversationHandler.END

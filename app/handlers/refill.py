from __future__ import annotations

from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler

from app.db import get_session
from app.services.support_service import create_ticket
from app.services.user_service import get_or_create_user
from app.services.admin_service import notify_admins, notify_admins_with_attachment
from app.utils.keyboards import MAIN_MENU_CALLBACK, back_main_menu, chat_support_button, contact_share_keyboard, confirm_cancel_keyboard
from app.utils.texts import (
    refill_title,
    refill_disclaimer_text,
    refill_med_prompt,
    refill_med_invalid_text,
    refill_qty_prompt,
    refill_qty_invalid_text,
    refill_upload_prompt,
    refill_upload_invalid_text,
    refill_patient_prompt,
    refill_patient_invalid_text,
    refill_phone_prompt,
    refill_phone_invalid_text,
    refill_delivery_prompt,
    refill_confirm_text,
    refill_summary_content,
    refill_cancelled_text,
    refill_received_text,
    admin_new_refill_text,
    private_chat_only_text,
    rate_limit_text,
)
from app.utils.validators import is_private_chat, validate_text_length, validate_quantity, validate_phone

REFILL_MED = 1
REFILL_QTY = 2
REFILL_PHOTO = 3
REFILL_NAME = 4
REFILL_PHONE = 5
REFILL_DELIVERY = 6
REFILL_CONFIRM = 7


async def start_refill(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not is_private_chat(update):
        await update.effective_message.reply_text(private_chat_only_text())
        return ConversationHandler.END
    limiter = context.application.bot_data["rate_limiter"]
    if not limiter.allow(update.effective_user.id, "refill_start", 5, 60):
        await update.effective_message.reply_text(rate_limit_text())
        return ConversationHandler.END
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(
            f"{refill_title()}\n\n{refill_disclaimer_text()}", reply_markup=back_main_menu()
        )
    else:
        await update.effective_message.reply_text(
            f"{refill_title()}\n\n{refill_disclaimer_text()}", reply_markup=back_main_menu()
        )
    await update.effective_message.reply_text(refill_med_prompt())
    return REFILL_MED


async def set_med(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message or not validate_text_length(update.message.text, 200):
        await update.effective_message.reply_text(refill_med_invalid_text())
        return REFILL_MED
    context.user_data["refill_med"] = update.message.text.strip()
    await update.effective_message.reply_text(refill_qty_prompt())
    return REFILL_QTY


async def set_qty(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message or not validate_quantity(update.message.text):
        await update.effective_message.reply_text(refill_qty_invalid_text())
        return REFILL_QTY
    context.user_data["refill_qty"] = int(update.message.text)
    await update.effective_message.reply_text(refill_upload_prompt())
    return REFILL_PHOTO


async def set_photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    file_id = None
    file_type = None
    if update.message and update.message.photo:
        file_id = update.message.photo[-1].file_id
        file_type = "photo"
    elif update.message and update.message.document:
        file_id = update.message.document.file_id
        file_type = "document"
    if not file_id:
        await update.effective_message.reply_text(refill_upload_invalid_text())
        return REFILL_PHOTO
    context.user_data["refill_file_id"] = file_id
    context.user_data["refill_file_type"] = file_type
    await update.effective_message.reply_text(refill_patient_prompt())
    return REFILL_NAME


async def set_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message or not validate_text_length(update.message.text, 100):
        await update.effective_message.reply_text(refill_patient_invalid_text())
        return REFILL_NAME
    context.user_data["refill_name"] = update.message.text.strip()
    await update.effective_message.reply_text(refill_phone_prompt(), reply_markup=contact_share_keyboard())
    return REFILL_PHONE


async def set_phone(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if update.message and update.message.contact:
        phone = update.message.contact.phone_number
    elif update.message and update.message.text and validate_phone(update.message.text):
        phone = update.message.text.strip()
    else:
        await update.effective_message.reply_text(refill_phone_invalid_text())
        return REFILL_PHONE
    context.user_data["refill_phone"] = phone
    await update.effective_message.reply_text(
        refill_delivery_prompt(),
        reply_markup=confirm_cancel_keyboard("REFILL_DELIVERY:DELIVERY", "REFILL_DELIVERY:PICKUP"),
    )
    return REFILL_DELIVERY


async def set_delivery(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.callback_query.answer()
    _, method = update.callback_query.data.split(":", 1)
    context.user_data["refill_delivery"] = method

    summary = refill_summary_content(
        context.user_data["refill_med"],
        context.user_data["refill_qty"],
        context.user_data["refill_name"],
        context.user_data["refill_phone"],
        context.user_data["refill_delivery"],
    )
    context.user_data["refill_summary"] = summary
    await update.callback_query.edit_message_text(
        refill_confirm_text(summary),
        reply_markup=confirm_cancel_keyboard("REFILL_CONFIRM", "REFILL_CANCEL"),
    )
    return REFILL_CONFIRM


async def confirm_refill(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.callback_query.answer()
    cfg = context.application.bot_data["config"]
    session_factory = context.application.bot_data["session_factory"]
    with get_session(session_factory) as session:
        tg_user = update.effective_user
        user = get_or_create_user(session, tg_user.id, tg_user.username, tg_user.full_name)
        ticket = create_ticket(
            session=session,
            user_id=user.id,
            ticket_type="REFILL_REQUEST",
            message=context.user_data["refill_summary"],
            attachment_file_id=context.user_data["refill_file_id"],
            attachment_type=context.user_data["refill_file_type"],
        )
    await notify_admins(
        context.application,
        cfg.admin_ids,
        admin_new_refill_text(context.user_data["refill_summary"]),
    )
    if context.user_data.get("refill_file_id"):
        await notify_admins_with_attachment(
            context.application,
            cfg.admin_ids,
            admin_new_refill_text(context.user_data["refill_summary"]),
            context.user_data["refill_file_id"],
            context.user_data["refill_file_type"],
        )
    await update.callback_query.edit_message_text(refill_received_text(), reply_markup=chat_support_button(cfg.support_username))
    context.user_data.clear()
    return ConversationHandler.END


async def cancel_refill(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.callback_query.answer()
    await update.callback_query.edit_message_text(refill_cancelled_text())
    context.user_data.clear()
    return ConversationHandler.END

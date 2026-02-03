from __future__ import annotations

from telegram import Update
from telegram.ext import ContextTypes

from app.db import get_session
from app.services.order_service import update_order_status, update_order_payment_status
from app.models import Order
from app.utils.texts import not_authorized_text, order_not_found_text, order_updated_text, status_update_text


async def update_status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.callback_query.answer()
    cfg = context.application.bot_data["config"]
    if update.effective_user.id not in cfg.admin_ids:
        await update.callback_query.edit_message_text(not_authorized_text())
        return
    _, order_id, status = update.callback_query.data.split(":", 2)
    session_factory = context.application.bot_data["session_factory"]
    with get_session(session_factory) as session:
        order = update_order_status(session, int(order_id), status)
        if not order:
            await update.callback_query.edit_message_text(order_not_found_text())
            return
        user_id = order.user.telegram_id
    await context.application.bot.send_message(chat_id=user_id, text=status_update_text(status))
    await update.callback_query.edit_message_text(order_updated_text(status))


async def mark_payment_received(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle admin marking a bank transfer payment as PAID."""
    await update.callback_query.answer("Processing...")
    
    cfg = context.application.bot_data["config"]
    if update.effective_user.id not in cfg.admin_ids:
        await update.callback_query.edit_message_text(not_authorized_text())
        return
    
    _, order_id, payment_status = update.callback_query.data.split(":", 2)
    session_factory = context.application.bot_data["session_factory"]
    
    with get_session(session_factory) as session:
        order = update_order_payment_status(session, int(order_id), payment_status)
        if not order:
            await update.callback_query.edit_message_text(order_not_found_text())
            return
        user_id = order.user.telegram_id
        order_total = order.total
        payment_ref = order.payment_reference
    
    # Notify customer that their payment was confirmed
    await context.application.bot.send_message(
        chat_id=user_id,
        text=(
            f"✅ *Payment Confirmed!*\n\n"
            f"Order #{order_id}\n"
            f"Amount: {order_total:.2f} ETB\n"
            f"Reference: `{payment_ref}`\n\n"
            f"Thank you! Your order is now being processed. 🎉"
        ),
        parse_mode="Markdown"
    )
    
    await update.callback_query.edit_message_text(
        f"✅ Payment marked as PAID for Order #{order_id}\n"
        f"Reference: {payment_ref}\n\n"
        f"Customer has been notified.",
        parse_mode="Markdown"
    )

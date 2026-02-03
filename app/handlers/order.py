from __future__ import annotations

from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler

from app.db import get_session
from app.services.catalog_service import search_products, get_product
from app.services.order_service import build_confirm_token, create_order
from app.services.user_service import get_or_create_user
from app.services.admin_service import notify_admins
from app.utils.keyboards import (
    MAIN_MENU_CALLBACK,
    back_main_menu,
    confirm_cancel_keyboard,
    admin_order_status_keyboard,
    order_delivery_choice,
    contact_share_keyboard,
    location_share_keyboard,
    rx_redirect_keyboard,
)
from app.utils.texts import (
    admin_rx_attempt_text,
    no_products_found_text,
    order_start_prompt,
    qty_prompt,
    delivery_prompt,
    address_prompt,
    phone_prompt,
    order_summary_content,
    order_summary_text,
    order_confirmed_text,
    order_cancelled_text,
    location_address,
    rx_required_text,
    admin_new_order_text,
    private_chat_only_text,
    rate_limit_text,
    use_menu_text,
)
from app.utils.validators import is_private_chat, validate_quantity, validate_text_length, validate_phone

ORDER_PRODUCT = 1
ORDER_QTY = 2
ORDER_DELIVERY = 3
ORDER_ADDRESS = 4
ORDER_PHONE = 5
ORDER_CONFIRM = 6


async def start_order(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not is_private_chat(update):
        await update.effective_message.reply_text(private_chat_only_text())
        return ConversationHandler.END
    limiter = context.application.bot_data["rate_limiter"]
    if not limiter.allow(update.effective_user.id, "order_start", 5, 60):
        await update.effective_message.reply_text(rate_limit_text())
        return ConversationHandler.END
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(order_start_prompt(), reply_markup=back_main_menu())
    else:
        await update.effective_message.reply_text(order_start_prompt(), reply_markup=back_main_menu())
    return ORDER_PRODUCT


async def set_order_product(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message or not validate_text_length(update.message.text, 100):
        await update.effective_message.reply_text(use_menu_text())
        return ConversationHandler.END
    query = update.message.text.strip()
    session_factory = context.application.bot_data["session_factory"]
    with get_session(session_factory) as session:
        products = search_products(session, query, limit=1)
        if not products:
            await update.effective_message.reply_text(no_products_found_text())
            return ConversationHandler.END
        product = products[0]
        if product.requires_prescription:
            cfg = context.application.bot_data["config"]
            await update.effective_message.reply_text(rx_required_text(), reply_markup=rx_redirect_keyboard())
            await notify_admins(
                context.application,
                cfg.admin_ids,
                admin_rx_attempt_text(product.name),
            )
            context.user_data["rx_redirect"] = True
            return ConversationHandler.END
        context.user_data["order_product_id"] = product.id
    await update.effective_message.reply_text(qty_prompt(), reply_markup=back_main_menu())
    return ORDER_QTY


async def set_order_product_from_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.callback_query.answer()
    _, product_id = update.callback_query.data.split(":", 1)
    session_factory = context.application.bot_data["session_factory"]
    with get_session(session_factory) as session:
        product = get_product(session, int(product_id))
        if not product:
            await update.callback_query.edit_message_text(use_menu_text())
            return ConversationHandler.END
        if product.requires_prescription:
            cfg = context.application.bot_data["config"]
            await update.callback_query.edit_message_text(rx_required_text(), reply_markup=rx_redirect_keyboard())
            await notify_admins(
                context.application,
                cfg.admin_ids,
                admin_rx_attempt_text(product.name),
            )
            context.user_data["rx_redirect"] = True
            return ConversationHandler.END
        context.user_data["order_product_id"] = product.id
    await update.callback_query.edit_message_text(qty_prompt(), reply_markup=back_main_menu())
    return ORDER_QTY


async def set_quantity(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message or not validate_quantity(update.message.text):
        await update.effective_message.reply_text(qty_prompt(), reply_markup=back_main_menu())
        return ORDER_QTY
    context.user_data["order_quantity"] = int(update.message.text)
    await update.effective_message.reply_text(delivery_prompt(), reply_markup=order_delivery_choice())
    return ORDER_DELIVERY


async def set_delivery_method(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.callback_query.answer()
    _, method = update.callback_query.data.split(":", 1)
    context.user_data["order_delivery_method"] = method
    if method == "DELIVERY":
        await update.callback_query.edit_message_text(address_prompt(), reply_markup=location_share_keyboard())
        return ORDER_ADDRESS
    await update.callback_query.edit_message_text(phone_prompt(), reply_markup=contact_share_keyboard())
    return ORDER_PHONE


async def set_address(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if update.message and update.message.location:
        loc = update.message.location
        context.user_data["order_address"] = location_address(loc.latitude, loc.longitude)
    elif update.message and update.message.text and validate_text_length(update.message.text, 200):
        context.user_data["order_address"] = update.message.text.strip()
    else:
        await update.effective_message.reply_text(address_prompt(), reply_markup=location_share_keyboard())
        return ORDER_ADDRESS
    await update.effective_message.reply_text(phone_prompt(), reply_markup=contact_share_keyboard())
    return ORDER_PHONE


async def set_phone(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if update.message and update.message.contact:
        phone = update.message.contact.phone_number
    elif update.message and update.message.text and validate_phone(update.message.text):
        phone = update.message.text.strip()
    else:
        await update.effective_message.reply_text(phone_prompt(), reply_markup=contact_share_keyboard())
        return ORDER_PHONE
    context.user_data["order_phone"] = phone

    session_factory = context.application.bot_data["session_factory"]
    with get_session(session_factory) as session:
        product = get_product(session, context.user_data["order_product_id"])
    qty = context.user_data["order_quantity"]
    delivery = context.user_data["order_delivery_method"]
    address = context.user_data.get("order_address", "-")
    summary = order_summary_content(
        product.name,
        qty,
        product.price,
        product.currency,
        delivery,
        address,
        phone,
    )
    context.user_data["order_summary"] = summary
    payload = f"{product.id}:{qty}:{delivery}:{address}:{phone}"
    context.user_data["order_confirm_token"] = build_confirm_token(update.effective_user.id, payload)
    await update.effective_message.reply_text(
        order_summary_text(summary),
        reply_markup=confirm_cancel_keyboard("ORDER_CONFIRM", "ORDER_CANCEL"),
    )
    return ORDER_CONFIRM


async def confirm_order(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.callback_query.answer()
    session_factory = context.application.bot_data["session_factory"]
    cfg = context.application.bot_data["config"]
    with get_session(session_factory) as session:
        tg_user = update.effective_user
        user = get_or_create_user(session, tg_user.id, tg_user.username, tg_user.full_name)
        product = get_product(session, context.user_data["order_product_id"])
        order = create_order(
            session=session,
            user=user,
            product=product,
            quantity=context.user_data["order_quantity"],
            delivery_method=context.user_data["order_delivery_method"],
            address=context.user_data.get("order_address"),
            phone=context.user_data["order_phone"],
            confirm_token=context.user_data["order_confirm_token"],
        )

    await notify_admins(
        context.application,
        cfg.admin_ids,
        admin_new_order_text(order.id, context.user_data["order_summary"]),
        keyboard=admin_order_status_keyboard(order.id),
    )
    await update.callback_query.edit_message_text(order_confirmed_text())
    context.user_data.clear()
    return ConversationHandler.END


async def cancel_order(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.callback_query.answer()
    await update.callback_query.edit_message_text(order_cancelled_text())
    context.user_data.clear()
    return ConversationHandler.END

"""Checkout flow handlers."""
from __future__ import annotations

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import ContextTypes, ConversationHandler

from app.db import get_session
from app.services.cart_service import get_cart_items
from app.services.order_service import create_order_from_cart
from app.services.user_service import get_or_create_user
from app.services.admin_service import notify_admins
from app.utils.validators import is_private_chat, validate_phone, validate_text_length
from app.utils.keyboards import contact_share_keyboard, location_share_keyboard


# Conversation states
CHECKOUT_FULFILLMENT = 1
CHECKOUT_ADDRESS = 2
CHECKOUT_PHONE = 3
CHECKOUT_SUMMARY = 4
CHECKOUT_PAYMENT = 5

# Configurable delivery fee (can be moved to config)
DELIVERY_FEE = 50.0  # ETB

# Bank transfer details (can be moved to config)
BANK_NAME = "Commercial Bank of Ethiopia (CBE)"
BANK_ACCOUNT_NUMBER = "1000123456789"
BANK_ACCOUNT_HOLDER = "Aradom Pharmacy"


def _fulfillment_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🧾 Pickup (Free)", callback_data="CHECKOUT_FULFILL:PICKUP")],
        [InlineKeyboardButton(f"🚚 Delivery (+{DELIVERY_FEE:.2f} ETB)", callback_data="CHECKOUT_FULFILL:DELIVERY")],
        [InlineKeyboardButton("🔙 Back to Cart", callback_data="CART")],
        [InlineKeyboardButton("🏠 Main Menu", callback_data="MENU")],
    ])


def _payment_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("💵 Pay on Delivery", callback_data="CHECKOUT_PAY:PAY_ON_DELIVERY")],
        [InlineKeyboardButton("🏦 Pay by Bank Transfer", callback_data="CHECKOUT_PAY:BANK_TRANSFER")],
        [InlineKeyboardButton("⏳ Pay Later", callback_data="CHECKOUT_PAY:PAY_LATER")],
        [InlineKeyboardButton("🔙 Back", callback_data="CHECKOUT_BACK_SUMMARY")],
        [InlineKeyboardButton("❌ Cancel", callback_data="CHECKOUT_CANCEL")],
    ])


def _summary_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("💳 Proceed to Payment", callback_data="CHECKOUT_TO_PAYMENT")],
        [InlineKeyboardButton("🔙 Back to Cart", callback_data="CART")],
        [InlineKeyboardButton("❌ Cancel", callback_data="CHECKOUT_CANCEL")],
    ])


def _format_checkout_summary(cart_summary, delivery_method: str, address: str | None, phone: str, delivery_fee: float) -> str:
    """Format the order summary for confirmation."""
    lines = ["📋 *Order Summary*\n"]
    lines.append("─" * 25)
    
    for item in cart_summary.items:
        rx_icon = " 💊" if item.requires_prescription else ""
        lines.append(
            f"\n*{item.product_name}*{rx_icon}\n"
            f"  {item.quantity} × {item.unit_price:.2f} = {item.line_total:.2f} ETB"
        )
    
    lines.append("\n" + "─" * 25)
    lines.append(f"\n📦 Subtotal: {cart_summary.subtotal:.2f} ETB")
    
    if delivery_method == "DELIVERY":
        lines.append(f"🚚 Delivery Fee: {delivery_fee:.2f} ETB")
        total = cart_summary.subtotal + delivery_fee
    else:
        lines.append("🧾 Pickup: Free")
        total = cart_summary.subtotal
    
    lines.append(f"\n💰 *Total: {total:.2f} ETB*")
    
    lines.append("\n" + "─" * 25)
    lines.append(f"\n📍 Fulfillment: {delivery_method.title()}")
    if address:
        lines.append(f"📮 Address: {address}")
    lines.append(f"📞 Phone: {phone}")
    
    if cart_summary.has_rx_items:
        lines.append("\n\n⚠️ *Prescription Review Required*")
        lines.append("_Some items require pharmacist review before fulfillment._")
    
    return "\n".join(lines)


def _format_order_confirmation(order_dto) -> str:
    """Format order confirmation message for user."""
    lines = [
        "✅ *Order Placed Successfully!*\n",
        f"📦 Order ID: #{order_dto.id}",
        f"💰 Total: {order_dto.total:.2f} ETB",
        f"💳 Payment: {order_dto.payment_method.replace('_', ' ').title()}",
        f"📍 Fulfillment: {order_dto.delivery_method.title()}",
    ]
    
    if order_dto.address:
        lines.append(f"📮 Address: {order_dto.address}")
    
    lines.append(f"\n📞 Phone: {order_dto.phone}")
    
    # Bank transfer instructions
    if order_dto.payment_method == "BANK_TRANSFER":
        lines.append("\n" + "─" * 25)
        lines.append("\n🏦 *BANK TRANSFER INSTRUCTIONS*\n")
        lines.append(f"🏛️ Bank: *{BANK_NAME}*")
        lines.append(f"📝 Account: `{BANK_ACCOUNT_NUMBER}`")
        lines.append(f"👤 Name: {BANK_ACCOUNT_HOLDER}")
        lines.append(f"\n⚠️ *IMPORTANT:* Use this reference:")
        lines.append(f"📌 Reference: `{order_dto.payment_reference}`")
        lines.append("\n_Please include the reference number in your transfer memo/description._")
        lines.append("\n💡 Your order will be processed after we confirm your payment.")
        lines.append("─" * 25)
    
    if order_dto.requires_rx_review:
        lines.append("\n⚠️ _Your order includes prescription items and will be reviewed by our pharmacist._")
    
    lines.append("\n\nWe will contact you shortly to confirm your order. Thank you! 🙏")
    
    return "\n".join(lines)


def _format_admin_notification(order_dto, user_info: dict) -> str:
    """Format order notification for admins."""
    lines = [
        "🔔 *New Order Received!*\n",
        f"📦 Order #{order_dto.id}",
        f"👤 Customer: {user_info.get('full_name', 'Unknown')} (@{user_info.get('username', 'N/A')})",
        f"📞 Phone: {order_dto.phone}",
        f"\n💰 *Total: {order_dto.total:.2f} ETB*",
        f"📍 Fulfillment: {order_dto.delivery_method}",
    ]
    
    if order_dto.address:
        lines.append(f"📮 Address: {order_dto.address}")
    
    lines.append(f"\n💳 Payment: {order_dto.payment_method.replace('_', ' ').title()}")
    lines.append(f"💵 Status: {order_dto.payment_status}")
    
    # Show payment reference for bank transfers
    if order_dto.payment_method == "BANK_TRANSFER" and order_dto.payment_reference:
        lines.append(f"📌 Reference: `{order_dto.payment_reference}`")
        lines.append("\n⏳ _Awaiting bank transfer confirmation_")
    
    lines.append("\n\n*Items:*")
    for item in order_dto.items:
        rx_icon = " 💊" if item.get("requires_prescription") else ""
        lines.append(f"• {item['product_name']}{rx_icon} × {item['quantity']} = {item['line_total']:.2f} ETB")
    
    if order_dto.requires_rx_review:
        lines.append("\n\n⚠️ *PRESCRIPTION REVIEW REQUIRED*")
    
    return "\n".join(lines)


async def start_checkout(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Start the checkout process."""
    await update.callback_query.answer()
    
    if not is_private_chat(update):
        await update.callback_query.edit_message_text("Please use this in a private chat.")
        return ConversationHandler.END
    
    session_factory = context.application.bot_data["session_factory"]
    
    with get_session(session_factory) as session:
        tg_user = update.effective_user
        user = get_or_create_user(session, tg_user.id, tg_user.username, tg_user.full_name)
        cart_summary = get_cart_items(session, user)
    
    if not cart_summary.items:
        await update.callback_query.edit_message_text(
            "🛒 Your cart is empty. Add some products first!",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🛒 Browse Products", callback_data="CATALOG")],
                [InlineKeyboardButton("🏠 Main Menu", callback_data="MENU")],
            ])
        )
        return ConversationHandler.END
    
    # Store cart info in context
    context.user_data["checkout_cart"] = {
        "subtotal": cart_summary.subtotal,
        "item_count": cart_summary.item_count,
        "has_rx_items": cart_summary.has_rx_items,
    }
    
    await update.callback_query.edit_message_text(
        f"🛒 *Checkout* ({cart_summary.item_count} items, {cart_summary.subtotal:.2f} ETB)\n\n"
        "How would you like to receive your order?",
        reply_markup=_fulfillment_keyboard(),
        parse_mode="Markdown"
    )
    
    return CHECKOUT_FULFILLMENT


async def set_fulfillment(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handle fulfillment method selection."""
    await update.callback_query.answer()
    
    _, method = update.callback_query.data.split(":", 1)
    context.user_data["checkout_delivery_method"] = method
    
    if method == "DELIVERY":
        context.user_data["checkout_delivery_fee"] = DELIVERY_FEE
        await update.callback_query.edit_message_text(
            "📍 *Delivery Address*\n\n"
            "Please enter your delivery address or share your location:",
            parse_mode="Markdown"
        )
        # Send reply keyboard for location
        await update.effective_chat.send_message(
            "You can type your address or share your location:",
            reply_markup=location_share_keyboard()
        )
        return CHECKOUT_ADDRESS
    else:
        context.user_data["checkout_delivery_fee"] = 0.0
        context.user_data["checkout_address"] = None
        await update.callback_query.edit_message_text(
            "📞 *Contact Number*\n\n"
            "Please share your phone number so we can contact you when your order is ready:",
            parse_mode="Markdown"
        )
        await update.effective_chat.send_message(
            "Share your contact or type your phone number:",
            reply_markup=contact_share_keyboard()
        )
        return CHECKOUT_PHONE


async def set_address(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handle delivery address input."""
    if update.message and update.message.location:
        loc = update.message.location
        address = f"Location: {loc.latitude:.6f}, {loc.longitude:.6f}"
    elif update.message and update.message.text and validate_text_length(update.message.text, 300):
        address = update.message.text.strip()
    else:
        await update.effective_message.reply_text(
            "Please enter a valid address (up to 300 characters) or share your location.",
            reply_markup=location_share_keyboard()
        )
        return CHECKOUT_ADDRESS
    
    context.user_data["checkout_address"] = address
    
    await update.effective_message.reply_text(
        "📞 *Contact Number*\n\n"
        "Please share your phone number for delivery updates:",
        parse_mode="Markdown",
        reply_markup=ReplyKeyboardRemove()
    )
    await update.effective_message.reply_text(
        "Share your contact or type your phone number:",
        reply_markup=contact_share_keyboard()
    )
    
    return CHECKOUT_PHONE


async def set_phone(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handle phone number input."""
    if update.message and update.message.contact:
        phone = update.message.contact.phone_number
    elif update.message and update.message.text and validate_phone(update.message.text):
        phone = update.message.text.strip()
    else:
        await update.effective_message.reply_text(
            "Please enter a valid phone number or share your contact.",
            reply_markup=contact_share_keyboard()
        )
        return CHECKOUT_PHONE
    
    context.user_data["checkout_phone"] = phone
    
    # Remove reply keyboard
    await update.effective_message.reply_text(
        "✅ Phone saved. Loading summary...",
        reply_markup=ReplyKeyboardRemove()
    )
    
    # Show order summary
    session_factory = context.application.bot_data["session_factory"]
    
    with get_session(session_factory) as session:
        tg_user = update.effective_user
        user = get_or_create_user(session, tg_user.id, tg_user.username, tg_user.full_name)
        cart_summary = get_cart_items(session, user)
    
    delivery_method = context.user_data.get("checkout_delivery_method", "PICKUP")
    address = context.user_data.get("checkout_address")
    delivery_fee = context.user_data.get("checkout_delivery_fee", 0.0)
    
    summary_text = _format_checkout_summary(cart_summary, delivery_method, address, phone, delivery_fee)
    
    await update.effective_message.reply_text(
        summary_text,
        reply_markup=_summary_keyboard(),
        parse_mode="Markdown"
    )
    
    return CHECKOUT_SUMMARY


async def show_summary(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Show order summary (back from payment)."""
    await update.callback_query.answer()
    
    session_factory = context.application.bot_data["session_factory"]
    
    with get_session(session_factory) as session:
        tg_user = update.effective_user
        user = get_or_create_user(session, tg_user.id, tg_user.username, tg_user.full_name)
        cart_summary = get_cart_items(session, user)
    
    delivery_method = context.user_data.get("checkout_delivery_method", "PICKUP")
    address = context.user_data.get("checkout_address")
    phone = context.user_data.get("checkout_phone", "N/A")
    delivery_fee = context.user_data.get("checkout_delivery_fee", 0.0)
    
    summary_text = _format_checkout_summary(cart_summary, delivery_method, address, phone, delivery_fee)
    
    await update.callback_query.edit_message_text(
        summary_text,
        reply_markup=_summary_keyboard(),
        parse_mode="Markdown"
    )
    
    return CHECKOUT_SUMMARY


async def proceed_to_payment(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Show payment options."""
    await update.callback_query.answer()
    
    await update.callback_query.edit_message_text(
        "💳 *Payment Method*\n\n"
        "Choose how you would like to pay:\n\n"
        "• *Pay on Delivery* - Pay when you receive your order\n"
        "• *Bank Transfer* - Transfer to our bank account\n"
        "• *Pay Later* - Pay at pickup/delivery time",
        reply_markup=_payment_keyboard(),
        parse_mode="Markdown"
    )
    
    return CHECKOUT_PAYMENT


async def process_payment(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Process payment selection and place order."""
    await update.callback_query.answer("Processing order...")
    
    _, payment_method = update.callback_query.data.split(":", 1)
    
    session_factory = context.application.bot_data["session_factory"]
    cfg = context.application.bot_data["config"]
    
    with get_session(session_factory) as session:
        tg_user = update.effective_user
        user = get_or_create_user(session, tg_user.id, tg_user.username, tg_user.full_name)
        
        delivery_method = context.user_data.get("checkout_delivery_method", "PICKUP")
        address = context.user_data.get("checkout_address")
        phone = context.user_data.get("checkout_phone", "N/A")
        delivery_fee = context.user_data.get("checkout_delivery_fee", 0.0)
        
        order_dto, message = create_order_from_cart(
            session=session,
            user=user,
            delivery_method=delivery_method,
            address=address,
            phone=phone,
            payment_method=payment_method,
            delivery_fee=delivery_fee,
        )
        
        if not order_dto:
            await update.callback_query.edit_message_text(
                f"❌ {message}",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("🛒 View Cart", callback_data="CART")],
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="MENU")],
                ])
            )
            return ConversationHandler.END
        
        # Store user info for admin notification
        user_info = {
            "telegram_id": tg_user.id,
            "username": tg_user.username,
            "full_name": tg_user.full_name,
        }
    
    # Show confirmation to user
    confirmation_text = _format_order_confirmation(order_dto)
    
    await update.callback_query.edit_message_text(
        confirmation_text,
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🛒 Continue Shopping", callback_data="CATALOG")],
            [InlineKeyboardButton("🏠 Main Menu", callback_data="MENU")],
        ]),
        parse_mode="Markdown"
    )
    
    # Notify admins
    admin_text = _format_admin_notification(order_dto, user_info)
    
    # Build admin keyboard - add "Mark as Paid" button for bank transfers
    admin_buttons = []
    if order_dto.payment_method == "BANK_TRANSFER":
        admin_buttons.append([InlineKeyboardButton("💰 Mark as PAID", callback_data=f"ADMIN_PAYMENT:{order_dto.id}:PAID")])
    admin_buttons.extend([
        [InlineKeyboardButton("✅ Confirm", callback_data=f"ADMIN_STATUS:{order_dto.id}:CONFIRMED")],
        [InlineKeyboardButton("📦 Preparing", callback_data=f"ADMIN_STATUS:{order_dto.id}:PREPARING")],
        [InlineKeyboardButton("❌ Cancel", callback_data=f"ADMIN_STATUS:{order_dto.id}:CANCELLED")],
    ])
    admin_keyboard = InlineKeyboardMarkup(admin_buttons)
    
    await notify_admins(
        context.application,
        cfg.admin_ids,
        admin_text,
        keyboard=admin_keyboard,
    )
    
    # Clear checkout data
    context.user_data.pop("checkout_cart", None)
    context.user_data.pop("checkout_delivery_method", None)
    context.user_data.pop("checkout_address", None)
    context.user_data.pop("checkout_phone", None)
    context.user_data.pop("checkout_delivery_fee", None)
    
    return ConversationHandler.END


async def cancel_checkout(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Cancel the checkout process."""
    await update.callback_query.answer("Checkout cancelled")
    
    # Clear checkout data
    context.user_data.pop("checkout_cart", None)
    context.user_data.pop("checkout_delivery_method", None)
    context.user_data.pop("checkout_address", None)
    context.user_data.pop("checkout_phone", None)
    context.user_data.pop("checkout_delivery_fee", None)
    
    await update.callback_query.edit_message_text(
        "❌ Checkout cancelled.\n\nYour cart items are still saved.",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🛒 View Cart", callback_data="CART")],
            [InlineKeyboardButton("🏠 Main Menu", callback_data="MENU")],
        ])
    )
    
    return ConversationHandler.END

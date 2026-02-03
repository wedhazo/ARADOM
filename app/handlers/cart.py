"""Shopping cart handlers."""
from __future__ import annotations

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from app.db import get_session
from app.services.cart_service import (
    add_to_cart,
    get_cart_items,
    update_cart_item_qty,
    remove_cart_item,
    clear_cart,
    get_cart_item_count,
)
from app.services.catalog_service import get_product
from app.services.user_service import get_or_create_user
from app.utils.validators import is_private_chat


CART_CALLBACK = "CART"


def _cart_keyboard(cart_items: list) -> InlineKeyboardMarkup:
    """Build cart action keyboard with item controls."""
    rows = []
    
    for item in cart_items:
        # Item row with qty controls
        rows.append([
            InlineKeyboardButton("➖", callback_data=f"CART_DEC:{item.id}"),
            InlineKeyboardButton(f"{item.product_name[:20]} x{item.quantity}", callback_data="CART_NOOP"),
            InlineKeyboardButton("➕", callback_data=f"CART_INC:{item.id}"),
            InlineKeyboardButton("❌", callback_data=f"CART_REMOVE:{item.id}"),
        ])
    
    # Action buttons
    if cart_items:
        rows.append([
            InlineKeyboardButton("🧹 Clear Cart", callback_data="CART_CLEAR"),
            InlineKeyboardButton("✅ Checkout", callback_data="CHECKOUT_START"),
        ])
    
    rows.append([InlineKeyboardButton("🛒 Continue Shopping", callback_data="CATALOG")])
    rows.append([InlineKeyboardButton("🏠 Main Menu", callback_data="MENU")])
    
    return InlineKeyboardMarkup(rows)


def _format_cart_text(cart_summary) -> str:
    """Format cart contents for display."""
    if not cart_summary.items:
        return "🛒 Your cart is empty.\n\nBrowse our products to add items!"
    
    lines = ["🛒 *Your Shopping Cart*\n"]
    lines.append("─" * 25)
    
    for item in cart_summary.items:
        rx_icon = " 💊" if item.requires_prescription else ""
        stock_warn = " ⚠️" if not item.in_stock else ""
        lines.append(
            f"\n*{item.product_name}*{rx_icon}{stock_warn}\n"
            f"  {item.quantity} × {item.unit_price:.2f} = *{item.line_total:.2f} {item.currency}*"
        )
    
    lines.append("\n" + "─" * 25)
    lines.append(f"\n📦 *Subtotal:* {cart_summary.subtotal:.2f} {cart_summary.currency}")
    
    if cart_summary.has_rx_items:
        lines.append("\n\n⚠️ _Some items require prescription review._")
    
    return "\n".join(lines)


async def view_cart(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show the user's cart contents."""
    if not is_private_chat(update):
        return
    
    if update.callback_query:
        await update.callback_query.answer()
    
    session_factory = context.application.bot_data["session_factory"]
    
    with get_session(session_factory) as session:
        tg_user = update.effective_user
        user = get_or_create_user(session, tg_user.id, tg_user.username, tg_user.full_name)
        cart_summary = get_cart_items(session, user)
    
    text = _format_cart_text(cart_summary)
    keyboard = _cart_keyboard(cart_summary.items)
    
    if update.callback_query:
        await update.callback_query.edit_message_text(
            text, reply_markup=keyboard, parse_mode="Markdown"
        )
    else:
        await update.effective_message.reply_text(
            text, reply_markup=keyboard, parse_mode="Markdown"
        )


async def add_product_to_cart(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Add a product to cart from catalog."""
    await update.callback_query.answer()
    
    _, product_id_str = update.callback_query.data.split(":", 1)
    product_id = int(product_id_str)
    
    session_factory = context.application.bot_data["session_factory"]
    
    with get_session(session_factory) as session:
        tg_user = update.effective_user
        user = get_or_create_user(session, tg_user.id, tg_user.username, tg_user.full_name)
        success, message = add_to_cart(session, user, product_id, quantity=1)
        cart_count = get_cart_item_count(session, user)
    
    # Show confirmation with option to view cart
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton(f"🛒 View Cart ({cart_count})", callback_data="CART")],
        [InlineKeyboardButton("🛒 Continue Shopping", callback_data="CATALOG")],
        [InlineKeyboardButton("🏠 Main Menu", callback_data="MENU")],
    ])
    
    icon = "✅" if success else "❌"
    await update.callback_query.edit_message_text(
        f"{icon} {message}",
        reply_markup=keyboard
    )


async def increase_qty(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Increase cart item quantity by 1."""
    await update.callback_query.answer()
    
    _, item_id_str = update.callback_query.data.split(":", 1)
    item_id = int(item_id_str)
    
    session_factory = context.application.bot_data["session_factory"]
    
    with get_session(session_factory) as session:
        tg_user = update.effective_user
        user = get_or_create_user(session, tg_user.id, tg_user.username, tg_user.full_name)
        update_cart_item_qty(session, user, item_id, delta=+1)
        cart_summary = get_cart_items(session, user)
    
    text = _format_cart_text(cart_summary)
    keyboard = _cart_keyboard(cart_summary.items)
    
    await update.callback_query.edit_message_text(
        text, reply_markup=keyboard, parse_mode="Markdown"
    )


async def decrease_qty(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Decrease cart item quantity by 1 (removes if qty becomes 0)."""
    await update.callback_query.answer()
    
    _, item_id_str = update.callback_query.data.split(":", 1)
    item_id = int(item_id_str)
    
    session_factory = context.application.bot_data["session_factory"]
    
    with get_session(session_factory) as session:
        tg_user = update.effective_user
        user = get_or_create_user(session, tg_user.id, tg_user.username, tg_user.full_name)
        update_cart_item_qty(session, user, item_id, delta=-1)
        cart_summary = get_cart_items(session, user)
    
    text = _format_cart_text(cart_summary)
    keyboard = _cart_keyboard(cart_summary.items)
    
    await update.callback_query.edit_message_text(
        text, reply_markup=keyboard, parse_mode="Markdown"
    )


async def remove_item(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Remove an item from cart."""
    await update.callback_query.answer("Item removed")
    
    _, item_id_str = update.callback_query.data.split(":", 1)
    item_id = int(item_id_str)
    
    session_factory = context.application.bot_data["session_factory"]
    
    with get_session(session_factory) as session:
        tg_user = update.effective_user
        user = get_or_create_user(session, tg_user.id, tg_user.username, tg_user.full_name)
        remove_cart_item(session, user, item_id)
        cart_summary = get_cart_items(session, user)
    
    text = _format_cart_text(cart_summary)
    keyboard = _cart_keyboard(cart_summary.items)
    
    await update.callback_query.edit_message_text(
        text, reply_markup=keyboard, parse_mode="Markdown"
    )


async def clear_cart_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Clear all items from cart."""
    await update.callback_query.answer("Cart cleared")
    
    session_factory = context.application.bot_data["session_factory"]
    
    with get_session(session_factory) as session:
        tg_user = update.effective_user
        user = get_or_create_user(session, tg_user.id, tg_user.username, tg_user.full_name)
        clear_cart(session, user)
        cart_summary = get_cart_items(session, user)
    
    text = _format_cart_text(cart_summary)
    keyboard = _cart_keyboard(cart_summary.items)
    
    await update.callback_query.edit_message_text(
        text, reply_markup=keyboard, parse_mode="Markdown"
    )


async def cart_noop(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle no-op callback (clicking on item name)."""
    await update.callback_query.answer()

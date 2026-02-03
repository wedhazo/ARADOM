"""Admin Inbox - Dashboard for managing orders, refills, and tickets."""
from __future__ import annotations

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler

from app.db import get_session
from app.services.admin_service import (
    get_pending_orders,
    get_pending_refills,
    get_open_tickets,
    get_daily_summary,
    update_order_status,
    update_refill_status,
    update_ticket_status,
    get_user_telegram_id,
)

# Conversation states
ADMIN_MESSAGE_USER = 1


def is_admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """Check if user is an admin."""
    cfg = context.application.bot_data.get("config")
    if not cfg:
        return False
    return update.effective_user.id in cfg.admin_ids


# =============================================================================
# Admin Main Menu
# =============================================================================

async def admin_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Show admin inbox menu. Triggered by /admin command."""
    if not is_admin(update, context):
        await update.message.reply_text("⛔ Access denied. Admin only.")
        return ConversationHandler.END
    
    session_factory = context.application.bot_data["session_factory"]
    with get_session(session_factory) as session:
        summary = get_daily_summary(session)
    
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton(f"🧾 Orders ({summary['pending_orders']} pending)", callback_data="ADMIN_ORDERS:1")],
        [InlineKeyboardButton(f"🔁 Refills ({summary['pending_refills']} pending)", callback_data="ADMIN_REFILLS:1")],
        [InlineKeyboardButton(f"☎️ Tickets ({summary['open_tickets']} open)", callback_data="ADMIN_TICKETS:1")],
        [InlineKeyboardButton("📊 Daily Summary", callback_data="ADMIN_SUMMARY")],
    ])
    
    await update.message.reply_text(
        "🔐 **Admin Dashboard**\n\nSelect an option:",
        reply_markup=keyboard,
        parse_mode="Markdown"
    )
    return ConversationHandler.END


async def admin_menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Show admin menu from callback."""
    if not is_admin(update, context):
        await update.callback_query.answer("⛔ Access denied", show_alert=True)
        return ConversationHandler.END
    
    await update.callback_query.answer()
    session_factory = context.application.bot_data["session_factory"]
    with get_session(session_factory) as session:
        summary = get_daily_summary(session)
    
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton(f"🧾 Orders ({summary['pending_orders']} pending)", callback_data="ADMIN_ORDERS:1")],
        [InlineKeyboardButton(f"🔁 Refills ({summary['pending_refills']} pending)", callback_data="ADMIN_REFILLS:1")],
        [InlineKeyboardButton(f"☎️ Tickets ({summary['open_tickets']} open)", callback_data="ADMIN_TICKETS:1")],
        [InlineKeyboardButton("📊 Daily Summary", callback_data="ADMIN_SUMMARY")],
    ])
    
    await update.callback_query.edit_message_text(
        "🔐 **Admin Dashboard**\n\nSelect an option:",
        reply_markup=keyboard,
        parse_mode="Markdown"
    )
    return ConversationHandler.END


# =============================================================================
# Daily Summary
# =============================================================================

async def show_daily_summary(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Show daily statistics."""
    if not is_admin(update, context):
        await update.callback_query.answer("⛔ Access denied", show_alert=True)
        return ConversationHandler.END
    
    await update.callback_query.answer()
    session_factory = context.application.bot_data["session_factory"]
    with get_session(session_factory) as session:
        s = get_daily_summary(session)
    
    text = f"""📊 **Daily Summary**

📦 **Orders**
• Today: {s['orders_today']}
• Pending: {s['pending_orders']}

🔁 **Refills**
• Today: {s['refills_today']}
• Pending: {s['pending_refills']}

☎️ **Support Tickets**
• Today: {s['tickets_today']}
• Open: {s['open_tickets']}

👥 **Users**
• Total: {s['total_users']}
• New today: {s['new_users_today']}
"""
    
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔙 Back to Admin", callback_data="ADMIN_MENU")]
    ])
    
    await update.callback_query.edit_message_text(text, reply_markup=keyboard, parse_mode="Markdown")
    return ConversationHandler.END


# =============================================================================
# Orders Management
# =============================================================================

async def show_orders(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Show paginated pending orders."""
    if not is_admin(update, context):
        await update.callback_query.answer("⛔ Access denied", show_alert=True)
        return ConversationHandler.END
    
    await update.callback_query.answer()
    data = update.callback_query.data
    page = int(data.split(":")[1]) if ":" in data else 1
    
    session_factory = context.application.bot_data["session_factory"]
    with get_session(session_factory) as session:
        orders, total_pages = get_pending_orders(session, page)
        
        if not orders:
            keyboard = InlineKeyboardMarkup([
                [InlineKeyboardButton("🔙 Back to Admin", callback_data="ADMIN_MENU")]
            ])
            await update.callback_query.edit_message_text(
                "✅ No pending orders!",
                reply_markup=keyboard
            )
            return ConversationHandler.END
        
        # Build order list
        buttons = []
        for o in orders:
            user = session.get(type(o).user.property.mapper.class_, o.user_id)
            username = user.username or user.full_name or f"User #{user.telegram_id}" if user else "Unknown"
            label = f"#{o.id} | {o.status} | {username[:15]}"
            buttons.append([InlineKeyboardButton(label, callback_data=f"ADMIN_ORDER_DETAIL:{o.id}")])
    
    # Navigation
    nav_row = []
    if page > 1:
        nav_row.append(InlineKeyboardButton("⬅️ Prev", callback_data=f"ADMIN_ORDERS:{page-1}"))
    if page < total_pages:
        nav_row.append(InlineKeyboardButton("➡️ Next", callback_data=f"ADMIN_ORDERS:{page+1}"))
    if nav_row:
        buttons.append(nav_row)
    
    buttons.append([InlineKeyboardButton("🔙 Back to Admin", callback_data="ADMIN_MENU")])
    
    await update.callback_query.edit_message_text(
        f"🧾 **Pending Orders** (Page {page}/{total_pages})",
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="Markdown"
    )
    return ConversationHandler.END


async def show_order_detail(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Show order details with action buttons."""
    if not is_admin(update, context):
        await update.callback_query.answer("⛔ Access denied", show_alert=True)
        return ConversationHandler.END
    
    await update.callback_query.answer()
    order_id = int(update.callback_query.data.split(":")[1])
    
    session_factory = context.application.bot_data["session_factory"]
    with get_session(session_factory) as session:
        from app.models import Order
        order = session.get(Order, order_id)
        if not order:
            await update.callback_query.edit_message_text("Order not found.")
            return ConversationHandler.END
        
        user = session.get(type(order).user.property.mapper.class_, order.user_id)
        username = user.username or user.full_name or f"User #{user.telegram_id}" if user else "Unknown"
        
        # Get order items
        items_text = ""
        total = 0
        for item in order.items:
            product_name = item.product.name if item.product else "Unknown"
            subtotal = item.quantity * item.unit_price
            total += subtotal
            items_text += f"  • {product_name} x{item.quantity} = {subtotal:.0f} ETB\n"
        
        text = f"""🧾 **Order #{order.id}**

👤 Customer: {username}
📱 Phone: {order.phone}
🚚 Delivery: {order.delivery_method}
📍 Address: {order.address or 'Pickup'}
📅 Date: {order.created_at.strftime('%Y-%m-%d %H:%M')}

📦 **Items:**
{items_text or 'No items'}
💰 **Total: {total:.0f} ETB**

📊 Status: **{order.status}**
"""
    
    # Action buttons based on current status
    action_buttons = []
    if order.status in ["RECEIVED", "CONFIRMED"]:
        action_buttons.append(InlineKeyboardButton("✅ Approve", callback_data=f"ADMIN_ORDER_ACTION:{order_id}:CONFIRMED"))
        action_buttons.append(InlineKeyboardButton("❌ Reject", callback_data=f"ADMIN_ORDER_ACTION:{order_id}:CANCELLED"))
    if order.status in ["CONFIRMED", "PROCESSING"]:
        action_buttons.append(InlineKeyboardButton("🕒 Ready", callback_data=f"ADMIN_ORDER_ACTION:{order_id}:READY"))
    if order.status == "READY":
        action_buttons.append(InlineKeyboardButton("🚚 Delivered", callback_data=f"ADMIN_ORDER_ACTION:{order_id}:DELIVERED"))
    
    buttons = []
    if action_buttons:
        buttons.append(action_buttons[:2])  # Max 2 per row
        if len(action_buttons) > 2:
            buttons.append(action_buttons[2:])
    
    buttons.append([InlineKeyboardButton("✍️ Message User", callback_data=f"ADMIN_MSG_USER:ORDER:{order_id}")])
    buttons.append([InlineKeyboardButton("🔙 Back to Orders", callback_data="ADMIN_ORDERS:1")])
    
    await update.callback_query.edit_message_text(
        text,
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="Markdown"
    )
    return ConversationHandler.END


async def handle_order_action(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handle order status change."""
    if not is_admin(update, context):
        await update.callback_query.answer("⛔ Access denied", show_alert=True)
        return ConversationHandler.END
    
    parts = update.callback_query.data.split(":")
    order_id = int(parts[1])
    new_status = parts[2]
    admin_id = update.effective_user.id
    
    session_factory = context.application.bot_data["session_factory"]
    with get_session(session_factory) as session:
        order = update_order_status(session, order_id, new_status, admin_id)
        if order:
            user_telegram_id = get_user_telegram_id(session, order.user_id)
    
    if order and user_telegram_id:
        # Notify user
        status_messages = {
            "CONFIRMED": "✅ Your order #{} has been confirmed!",
            "CANCELLED": "❌ Your order #{} has been cancelled.",
            "READY": "🕒 Your order #{} is ready for pickup/delivery!",
            "DELIVERED": "🚚 Your order #{} has been delivered. Thank you!",
        }
        msg = status_messages.get(new_status, f"Order #{order_id} status: {new_status}")
        try:
            await context.bot.send_message(user_telegram_id, msg.format(order_id))
        except Exception:
            pass
    
    await update.callback_query.answer(f"✅ Order updated to {new_status}")
    # Refresh order detail
    context.user_data["_refresh_order"] = order_id
    return await show_order_detail(update, context)


# =============================================================================
# Refills Management
# =============================================================================

async def show_refills(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Show paginated pending refills."""
    if not is_admin(update, context):
        await update.callback_query.answer("⛔ Access denied", show_alert=True)
        return ConversationHandler.END
    
    await update.callback_query.answer()
    data = update.callback_query.data
    page = int(data.split(":")[1]) if ":" in data else 1
    
    session_factory = context.application.bot_data["session_factory"]
    with get_session(session_factory) as session:
        refills, total_pages = get_pending_refills(session, page)
        
        if not refills:
            keyboard = InlineKeyboardMarkup([
                [InlineKeyboardButton("🔙 Back to Admin", callback_data="ADMIN_MENU")]
            ])
            await update.callback_query.edit_message_text(
                "✅ No pending refill requests!",
                reply_markup=keyboard
            )
            return ConversationHandler.END
        
        buttons = []
        for r in refills:
            label = f"#{r.id} | {r.medication_name[:20]} | {r.patient_name[:10]}"
            buttons.append([InlineKeyboardButton(label, callback_data=f"ADMIN_REFILL_DETAIL:{r.id}")])
    
    # Navigation
    nav_row = []
    if page > 1:
        nav_row.append(InlineKeyboardButton("⬅️ Prev", callback_data=f"ADMIN_REFILLS:{page-1}"))
    if page < total_pages:
        nav_row.append(InlineKeyboardButton("➡️ Next", callback_data=f"ADMIN_REFILLS:{page+1}"))
    if nav_row:
        buttons.append(nav_row)
    
    buttons.append([InlineKeyboardButton("🔙 Back to Admin", callback_data="ADMIN_MENU")])
    
    await update.callback_query.edit_message_text(
        f"🔁 **Pending Refills** (Page {page}/{total_pages})",
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="Markdown"
    )
    return ConversationHandler.END


async def show_refill_detail(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Show refill details with action buttons."""
    if not is_admin(update, context):
        await update.callback_query.answer("⛔ Access denied", show_alert=True)
        return ConversationHandler.END
    
    await update.callback_query.answer()
    refill_id = int(update.callback_query.data.split(":")[1])
    
    session_factory = context.application.bot_data["session_factory"]
    with get_session(session_factory) as session:
        from app.models import RefillRequest
        refill = session.get(RefillRequest, refill_id)
        if not refill:
            await update.callback_query.edit_message_text("Refill request not found.")
            return ConversationHandler.END
        
        text = f"""🔁 **Refill Request #{refill.id}**

💊 Medication: {refill.medication_name}
📦 Quantity: {refill.quantity}
👤 Patient: {refill.patient_name}
📱 Phone: {refill.phone}
🚚 Delivery: {refill.delivery_method}
📅 Date: {refill.created_at.strftime('%Y-%m-%d %H:%M')}

📊 Status: **{refill.status}**
"""
        prescription_file_id = refill.prescription_file_id
        user_id = refill.user_id
    
    # Action buttons
    buttons = [
        [
            InlineKeyboardButton("✅ Approve", callback_data=f"ADMIN_REFILL_ACTION:{refill_id}:APPROVED"),
            InlineKeyboardButton("❌ Reject", callback_data=f"ADMIN_REFILL_ACTION:{refill_id}:REJECTED"),
        ],
        [
            InlineKeyboardButton("🕒 Ready", callback_data=f"ADMIN_REFILL_ACTION:{refill_id}:READY"),
            InlineKeyboardButton("🚚 Delivered", callback_data=f"ADMIN_REFILL_ACTION:{refill_id}:DELIVERED"),
        ],
        [InlineKeyboardButton("✍️ Message User", callback_data=f"ADMIN_MSG_USER:REFILL:{refill_id}")],
        [InlineKeyboardButton("🔙 Back to Refills", callback_data="ADMIN_REFILLS:1")],
    ]
    
    await update.callback_query.edit_message_text(
        text,
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="Markdown"
    )
    
    # Send prescription photo if exists
    if prescription_file_id:
        try:
            await context.bot.send_photo(
                update.effective_chat.id,
                prescription_file_id,
                caption="📋 Prescription image"
            )
        except Exception:
            pass
    
    return ConversationHandler.END


async def handle_refill_action(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handle refill status change."""
    if not is_admin(update, context):
        await update.callback_query.answer("⛔ Access denied", show_alert=True)
        return ConversationHandler.END
    
    parts = update.callback_query.data.split(":")
    refill_id = int(parts[1])
    new_status = parts[2]
    admin_id = update.effective_user.id
    
    session_factory = context.application.bot_data["session_factory"]
    with get_session(session_factory) as session:
        refill = update_refill_status(session, refill_id, new_status, admin_id)
        if refill:
            user_telegram_id = get_user_telegram_id(session, refill.user_id)
    
    if refill and user_telegram_id:
        status_messages = {
            "APPROVED": "✅ Your refill request #{} has been approved!",
            "REJECTED": "❌ Your refill request #{} has been rejected. Please contact support.",
            "READY": "🕒 Your refill #{} is ready for pickup/delivery!",
            "DELIVERED": "🚚 Your refill #{} has been delivered. Thank you!",
        }
        msg = status_messages.get(new_status, f"Refill #{refill_id} status: {new_status}")
        try:
            await context.bot.send_message(user_telegram_id, msg.format(refill_id))
        except Exception:
            pass
    
    await update.callback_query.answer(f"✅ Refill updated to {new_status}")
    return await show_refill_detail(update, context)


# =============================================================================
# Tickets Management
# =============================================================================

async def show_tickets(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Show paginated open tickets."""
    if not is_admin(update, context):
        await update.callback_query.answer("⛔ Access denied", show_alert=True)
        return ConversationHandler.END
    
    await update.callback_query.answer()
    data = update.callback_query.data
    page = int(data.split(":")[1]) if ":" in data else 1
    
    session_factory = context.application.bot_data["session_factory"]
    with get_session(session_factory) as session:
        tickets, total_pages = get_open_tickets(session, page)
        
        if not tickets:
            keyboard = InlineKeyboardMarkup([
                [InlineKeyboardButton("🔙 Back to Admin", callback_data="ADMIN_MENU")]
            ])
            await update.callback_query.edit_message_text(
                "✅ No open tickets!",
                reply_markup=keyboard
            )
            return ConversationHandler.END
        
        buttons = []
        for t in tickets:
            label = f"#{t.id} | {t.type} | {t.status}"
            buttons.append([InlineKeyboardButton(label, callback_data=f"ADMIN_TICKET_DETAIL:{t.id}")])
    
    # Navigation
    nav_row = []
    if page > 1:
        nav_row.append(InlineKeyboardButton("⬅️ Prev", callback_data=f"ADMIN_TICKETS:{page-1}"))
    if page < total_pages:
        nav_row.append(InlineKeyboardButton("➡️ Next", callback_data=f"ADMIN_TICKETS:{page+1}"))
    if nav_row:
        buttons.append(nav_row)
    
    buttons.append([InlineKeyboardButton("🔙 Back to Admin", callback_data="ADMIN_MENU")])
    
    await update.callback_query.edit_message_text(
        f"☎️ **Open Tickets** (Page {page}/{total_pages})",
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="Markdown"
    )
    return ConversationHandler.END


async def show_ticket_detail(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Show ticket details with action buttons."""
    if not is_admin(update, context):
        await update.callback_query.answer("⛔ Access denied", show_alert=True)
        return ConversationHandler.END
    
    await update.callback_query.answer()
    ticket_id = int(update.callback_query.data.split(":")[1])
    
    session_factory = context.application.bot_data["session_factory"]
    with get_session(session_factory) as session:
        from app.models import SupportTicket
        ticket = session.get(SupportTicket, ticket_id)
        if not ticket:
            await update.callback_query.edit_message_text("Ticket not found.")
            return ConversationHandler.END
        
        user = session.get(type(ticket).user.property.mapper.class_, ticket.user_id)
        username = user.username or user.full_name or f"User #{user.telegram_id}" if user else "Unknown"
        
        text = f"""☎️ **Ticket #{ticket.id}**

👤 User: {username}
📋 Type: {ticket.type}
📅 Date: {ticket.created_at.strftime('%Y-%m-%d %H:%M')}

💬 **Message:**
{ticket.message or 'No message'}

📊 Status: **{ticket.status}**
"""
        attachment_file_id = ticket.attachment_file_id
        attachment_type = ticket.attachment_type
    
    # Action buttons
    buttons = [
        [
            InlineKeyboardButton("🔄 In Progress", callback_data=f"ADMIN_TICKET_ACTION:{ticket_id}:IN_PROGRESS"),
            InlineKeyboardButton("✅ Close", callback_data=f"ADMIN_TICKET_ACTION:{ticket_id}:CLOSED"),
        ],
        [InlineKeyboardButton("✍️ Message User", callback_data=f"ADMIN_MSG_USER:TICKET:{ticket_id}")],
        [InlineKeyboardButton("🔙 Back to Tickets", callback_data="ADMIN_TICKETS:1")],
    ]
    
    await update.callback_query.edit_message_text(
        text,
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="Markdown"
    )
    
    # Send attachment if exists
    if attachment_file_id:
        try:
            if attachment_type == "photo":
                await context.bot.send_photo(update.effective_chat.id, attachment_file_id, caption="📎 Attachment")
            else:
                await context.bot.send_document(update.effective_chat.id, attachment_file_id, caption="📎 Attachment")
        except Exception:
            pass
    
    return ConversationHandler.END


async def handle_ticket_action(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handle ticket status change."""
    if not is_admin(update, context):
        await update.callback_query.answer("⛔ Access denied", show_alert=True)
        return ConversationHandler.END
    
    parts = update.callback_query.data.split(":")
    ticket_id = int(parts[1])
    new_status = parts[2]
    admin_id = update.effective_user.id
    
    session_factory = context.application.bot_data["session_factory"]
    with get_session(session_factory) as session:
        ticket = update_ticket_status(session, ticket_id, new_status, admin_id)
        if ticket:
            user_telegram_id = get_user_telegram_id(session, ticket.user_id)
    
    if ticket and user_telegram_id:
        status_messages = {
            "IN_PROGRESS": "🔄 Your support ticket #{} is being handled by our team.",
            "CLOSED": "✅ Your support ticket #{} has been resolved. Thank you!",
        }
        msg = status_messages.get(new_status, f"Ticket #{ticket_id} status: {new_status}")
        try:
            await context.bot.send_message(user_telegram_id, msg.format(ticket_id))
        except Exception:
            pass
    
    await update.callback_query.answer(f"✅ Ticket updated to {new_status}")
    return await show_ticket_detail(update, context)


# =============================================================================
# Message User
# =============================================================================

async def start_message_user(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Start conversation to message a user."""
    if not is_admin(update, context):
        await update.callback_query.answer("⛔ Access denied", show_alert=True)
        return ConversationHandler.END
    
    await update.callback_query.answer()
    parts = update.callback_query.data.split(":")
    entity_type = parts[1]  # ORDER, REFILL, TICKET
    entity_id = int(parts[2])
    
    # Store context for reply handler
    context.user_data["admin_msg_entity_type"] = entity_type
    context.user_data["admin_msg_entity_id"] = entity_id
    
    await update.callback_query.edit_message_text(
        f"✍️ **Message User**\n\nType your message for the user (regarding {entity_type} #{entity_id}):\n\n_Send /cancel to cancel_",
        parse_mode="Markdown"
    )
    return ADMIN_MESSAGE_USER


async def send_message_to_user(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Send message to user."""
    entity_type = context.user_data.get("admin_msg_entity_type")
    entity_id = context.user_data.get("admin_msg_entity_id")
    message_text = update.message.text
    
    if not entity_type or not entity_id:
        await update.message.reply_text("Session expired. Please try again from /admin.")
        return ConversationHandler.END
    
    session_factory = context.application.bot_data["session_factory"]
    user_telegram_id = None
    
    with get_session(session_factory) as session:
        if entity_type == "ORDER":
            from app.models import Order
            entity = session.get(Order, entity_id)
        elif entity_type == "REFILL":
            from app.models import RefillRequest
            entity = session.get(RefillRequest, entity_id)
        elif entity_type == "TICKET":
            from app.models import SupportTicket
            entity = session.get(SupportTicket, entity_id)
        else:
            entity = None
        
        if entity:
            user_telegram_id = get_user_telegram_id(session, entity.user_id)
    
    if user_telegram_id:
        try:
            admin_name = update.effective_user.first_name or "Admin"
            full_message = f"📩 **Message from {admin_name} (Aradom Pharmacy)**\n\nRegarding your {entity_type.lower()} #{entity_id}:\n\n{message_text}"
            await context.bot.send_message(user_telegram_id, full_message, parse_mode="Markdown")
            await update.message.reply_text("✅ Message sent to user!")
        except Exception as e:
            await update.message.reply_text(f"❌ Failed to send message: {e}")
    else:
        await update.message.reply_text("❌ User not found.")
    
    # Clear context
    context.user_data.pop("admin_msg_entity_type", None)
    context.user_data.pop("admin_msg_entity_id", None)
    
    return ConversationHandler.END


async def cancel_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Cancel message sending."""
    context.user_data.pop("admin_msg_entity_type", None)
    context.user_data.pop("admin_msg_entity_id", None)
    await update.message.reply_text("Cancelled. Use /admin to return to dashboard.")
    return ConversationHandler.END

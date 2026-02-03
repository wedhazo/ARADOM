"""Channel management handlers for Aradom Pharmacy Bot."""
from __future__ import annotations

import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from telegram.error import TelegramError

logger = logging.getLogger(__name__)


async def check_subscription(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """Check if user is subscribed to the channel. Returns True if subscribed or check disabled."""
    cfg = context.application.bot_data["config"]
    channel = cfg.channel_username
    
    if not channel:
        return True  # No channel configured, allow access
    
    user_id = update.effective_user.id
    
    try:
        # Check if user is member of channel
        member = await context.bot.get_chat_member(f"@{channel}", user_id)
        if member.status in ["member", "administrator", "creator"]:
            return True
        else:
            return False
    except TelegramError as e:
        logger.warning(f"Could not check channel membership: {e}")
        # If we can't check, allow access (bot might not be admin in channel yet)
        return True


def subscribe_keyboard(channel_username: str) -> InlineKeyboardMarkup:
    """Create keyboard with subscribe button."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📢 Subscribe to Channel", url=f"https://t.me/{channel_username}")],
        [InlineKeyboardButton("✅ I Subscribed", callback_data="CHECK_SUBSCRIPTION")]
    ])


async def subscription_required(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show subscription required message."""
    cfg = context.application.bot_data["config"]
    channel = cfg.channel_username
    
    text = (
        "📢 **Please Subscribe First!**\n\n"
        f"To use {cfg.pharmacy_name}, please subscribe to our channel:\n\n"
        f"👉 @{channel}\n\n"
        "Get updates on:\n"
        "• 💊 New medicines\n"
        "• 🏷️ Special offers\n"
        "• 🏥 Health tips\n"
        "• ⏰ Operating hours\n\n"
        "After subscribing, click '✅ I Subscribed' below."
    )
    
    await update.effective_message.reply_text(
        text,
        reply_markup=subscribe_keyboard(channel),
        parse_mode="Markdown"
    )


async def check_subscription_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle subscription check callback."""
    from app.utils.keyboards import main_menu
    from app.utils.texts import welcome_text
    
    query = update.callback_query
    await query.answer()
    
    cfg = context.application.bot_data["config"]
    
    if await check_subscription(update, context):
        await query.edit_message_text(
            welcome_text(cfg.pharmacy_name),
            reply_markup=main_menu()
        )
    else:
        await query.answer("❌ You haven't subscribed yet. Please subscribe first!", show_alert=True)


async def broadcast_to_channel(context: ContextTypes.DEFAULT_TYPE, message: str, photo_url: str = None) -> bool:
    """Send a message to the channel. Returns True if successful."""
    cfg = context.application.bot_data["config"]
    channel = cfg.channel_username
    
    if not channel:
        logger.warning("No channel configured for broadcast")
        return False
    
    try:
        if photo_url:
            await context.bot.send_photo(
                chat_id=f"@{channel}",
                photo=photo_url,
                caption=message,
                parse_mode="Markdown"
            )
        else:
            await context.bot.send_message(
                chat_id=f"@{channel}",
                text=message,
                parse_mode="Markdown"
            )
        return True
    except TelegramError as e:
        logger.error(f"Failed to broadcast to channel: {e}")
        return False


async def admin_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Admin command to broadcast message to channel. Usage: /broadcast <message>"""
    cfg = context.application.bot_data["config"]
    user_id = update.effective_user.id
    
    # Check if user is admin
    if user_id not in cfg.admin_ids:
        await update.effective_message.reply_text("❌ You are not authorized to use this command.")
        return
    
    # Get message from command
    if not context.args:
        await update.effective_message.reply_text(
            "📢 **Broadcast to Channel**\n\n"
            "Usage: `/broadcast Your message here`\n\n"
            "Example:\n"
            "`/broadcast 🎉 New medicines arrived! Check our catalog for Vitamin D3 and more!`",
            parse_mode="Markdown"
        )
        return
    
    message = " ".join(context.args)
    
    # Add pharmacy branding
    branded_message = f"📢 **{cfg.pharmacy_name}**\n\n{message}"
    
    success = await broadcast_to_channel(context, branded_message)
    
    if success:
        await update.effective_message.reply_text(f"✅ Message broadcasted to @{cfg.channel_username}")
    else:
        await update.effective_message.reply_text("❌ Failed to broadcast. Make sure the bot is admin in the channel.")


async def post_product_to_channel(context: ContextTypes.DEFAULT_TYPE, product_name: str, price: float, description: str = None) -> bool:
    """Post a new product announcement to channel."""
    cfg = context.application.bot_data["config"]
    
    message = (
        f"🆕 **New Product Available!**\n\n"
        f"💊 **{product_name}**\n"
        f"💰 Price: {price:.2f} ETB\n"
    )
    
    if description:
        message += f"\n📝 {description}\n"
    
    message += f"\n🛒 Order now: @{cfg.channel_username.replace('Pharmacy', '_Pharmacy_bot')}"
    
    return await broadcast_to_channel(context, message)

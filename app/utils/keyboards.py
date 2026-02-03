from __future__ import annotations

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup


MAIN_MENU_CALLBACK = "MENU"
CATALOG_CALLBACK = "CATALOG"
SEARCH_CALLBACK = "SEARCH"
ORDER_START_CALLBACK = "ORDER_START"
DELIVERY_CALLBACK = "DELIVERY"
REFILL_CALLBACK = "REFILL"
PHARMACIST_CALLBACK = "PHARMACIST"
HOURS_CALLBACK = "HOURS"
SUPPORT_CALLBACK = "SUPPORT"
CART_CALLBACK = "CART"

BACK_CALLBACK = "BACK"


def main_menu() -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton("🛒 Browse Products", callback_data=CATALOG_CALLBACK)],
        [InlineKeyboardButton("🔎 Search Product", callback_data=SEARCH_CALLBACK)],
        [InlineKeyboardButton("🛍️ View Cart", callback_data=CART_CALLBACK)],
        [InlineKeyboardButton("📦 Place Order", callback_data=ORDER_START_CALLBACK)],
        [InlineKeyboardButton("🚚 Delivery / 🧾 Pickup", callback_data=DELIVERY_CALLBACK)],
        [InlineKeyboardButton("💊 Refill Request (Prescription)", callback_data=REFILL_CALLBACK)],
        [InlineKeyboardButton("🧑‍⚕️ Ask Pharmacist (Info Only)", callback_data=PHARMACIST_CALLBACK)],
        [InlineKeyboardButton("🕒 Hours & 📍 Location", callback_data=HOURS_CALLBACK)],
        [InlineKeyboardButton("☎️ Contact Support", callback_data=SUPPORT_CALLBACK)],
    ]
    return InlineKeyboardMarkup(buttons)


def back_main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("🔙 Back", callback_data=BACK_CALLBACK)],
            [InlineKeyboardButton("🏠 Main Menu", callback_data=MAIN_MENU_CALLBACK)],
        ]
    )


def catalog_categories(categories: list[str]) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(cat, callback_data=f"CATALOG_CATEGORY:{cat}")] for cat in categories]
    rows.append([InlineKeyboardButton("🔙 Back", callback_data=BACK_CALLBACK)])
    rows.append([InlineKeyboardButton("🏠 Main Menu", callback_data=MAIN_MENU_CALLBACK)])
    return InlineKeyboardMarkup(rows)


def catalog_pagination(page: int, total_pages: int, category: str | None = None) -> InlineKeyboardMarkup:
    nav = []
    if page > 1:
        nav.append(InlineKeyboardButton("⏮️ Prev", callback_data=f"CATALOG_PAGE:{page-1}:{category or ''}"))
    if page < total_pages:
        nav.append(InlineKeyboardButton("⏭️ Next", callback_data=f"CATALOG_PAGE:{page+1}:{category or ''}"))
    rows = [nav] if nav else []
    rows.append([InlineKeyboardButton("🔙 Back", callback_data=CATALOG_CALLBACK)])
    rows.append([InlineKeyboardButton("🏠 Main Menu", callback_data=MAIN_MENU_CALLBACK)])
    return InlineKeyboardMarkup(rows)


def product_actions(product_id: int, back_cb: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("🛒 Add to Cart", callback_data=f"ADD_TO_CART:{product_id}")],
            [InlineKeyboardButton("🔙 Back", callback_data=back_cb)],
            [InlineKeyboardButton("🏠 Main Menu", callback_data=MAIN_MENU_CALLBACK)],
        ]
    )


def order_delivery_choice() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("🚚 Delivery", callback_data="DELIVERY:DELIVERY")],
            [InlineKeyboardButton("🧾 Pickup", callback_data="DELIVERY:PICKUP")],
            [InlineKeyboardButton("🔙 Back", callback_data=ORDER_START_CALLBACK)],
            [InlineKeyboardButton("🏠 Main Menu", callback_data=MAIN_MENU_CALLBACK)],
        ]
    )


def contact_share_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        [[KeyboardButton("Share Contact 📞", request_contact=True)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def location_share_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        [[KeyboardButton("Share Location 📍", request_location=True)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def confirm_cancel_keyboard(confirm_data: str, cancel_data: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("✅ Confirm", callback_data=confirm_data)],
            [InlineKeyboardButton("❌ Cancel", callback_data=cancel_data)],
            [InlineKeyboardButton("🔙 Back", callback_data=BACK_CALLBACK)],
            [InlineKeyboardButton("🏠 Main Menu", callback_data=MAIN_MENU_CALLBACK)],
        ]
    )


def admin_order_status_keyboard(order_id: int) -> InlineKeyboardMarkup:
    statuses = ["PREPARING", "READY", "OUT_FOR_DELIVERY", "COMPLETED", "CANCELLED"]
    rows = [[InlineKeyboardButton(s.replace("_", " "), callback_data=f"ADMIN_STATUS:{order_id}:{s}")]
            for s in statuses]
    return InlineKeyboardMarkup(rows)


def support_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("📦 Order help", callback_data="SUPPORT_TYPE:ORDER")],
            [InlineKeyboardButton("💳 Payment help", callback_data="SUPPORT_TYPE:PAYMENT")],
            [InlineKeyboardButton("🚚 Delivery help", callback_data="SUPPORT_TYPE:DELIVERY")],
            [InlineKeyboardButton("🧾 Insurance / Pricing help", callback_data="SUPPORT_TYPE:INSURANCE")],
            [InlineKeyboardButton("📝 Other", callback_data="SUPPORT_TYPE:OTHER")],
            [InlineKeyboardButton("🔙 Back", callback_data=BACK_CALLBACK)],
            [InlineKeyboardButton("🏠 Main Menu", callback_data=MAIN_MENU_CALLBACK)],
        ]
    )


def faq_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("🤕 OTC pain relief basics", callback_data="FAQ:PAIN")],
            [InlineKeyboardButton("🤧 Cold/flu general tips", callback_data="FAQ:COLD")],
            [InlineKeyboardButton("🌿 Allergy season tips", callback_data="FAQ:ALLERGY")],
            [InlineKeyboardButton("💊 Vitamins guidance (general)", callback_data="FAQ:VITAMINS")],
            [InlineKeyboardButton("⚠️ Side effects warning", callback_data="FAQ:SIDE_EFFECTS")],
            [InlineKeyboardButton("🔙 Back", callback_data=BACK_CALLBACK)],
            [InlineKeyboardButton("🏠 Main Menu", callback_data=MAIN_MENU_CALLBACK)],
        ]
    )


def chat_support_button(support_username: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton("Chat with support ☎️", url=f"https://t.me/{support_username}")]]
    )


def rx_redirect_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("💊 Refill Request", callback_data=REFILL_CALLBACK)],
            [InlineKeyboardButton("🏠 Main Menu", callback_data=MAIN_MENU_CALLBACK)],
        ]
    )

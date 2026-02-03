from __future__ import annotations

import logging

from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ConversationHandler,
    MessageHandler,
    filters,
)

from app.config import load_config
from app.logging_config import setup_logging
from app.db import Base, create_engine_and_session
from app.handlers.start import start
from app.handlers.menu import show_menu, handle_back, show_delivery_info, show_hours_location
from app.handlers.catalog import (
    show_catalog,
    show_category,
    show_page,
    show_product,
    search_start,
    search_query,
    toggle_filter,
    cycle_sort,
    SEARCH_QUERY,
)
from app.handlers.order import (
    start_order,
    set_order_product,
    set_order_product_from_callback,
    set_quantity,
    set_delivery_method,
    set_address,
    set_phone,
    confirm_order,
    cancel_order,
    ORDER_PRODUCT,
    ORDER_QTY,
    ORDER_DELIVERY,
    ORDER_ADDRESS,
    ORDER_PHONE,
    ORDER_CONFIRM,
)
from app.handlers.refill import (
    start_refill,
    set_med,
    set_qty,
    set_photo,
    set_name,
    set_phone as refill_phone,
    set_delivery as refill_delivery,
    confirm_refill,
    cancel_refill,
    REFILL_MED,
    REFILL_QTY,
    REFILL_PHOTO,
    REFILL_NAME,
    REFILL_PHONE,
    REFILL_DELIVERY,
    REFILL_CONFIRM,
)
from app.handlers.pharmacist import show_pharmacist, handle_faq, handle_question, ASK_QUESTION
from app.handlers.support import start_support, set_type, set_message, set_attachment, SUPPORT_TYPE, SUPPORT_MESSAGE, SUPPORT_ATTACHMENT
from app.handlers.admin import update_status, mark_payment_received
from app.handlers.channel import admin_broadcast, check_subscription_callback
from app.handlers.admin_inbox import (
    admin_menu,
    admin_menu_callback,
    show_daily_summary,
    show_orders,
    show_order_detail,
    handle_order_action,
    show_refills,
    show_refill_detail,
    handle_refill_action,
    show_tickets,
    show_ticket_detail,
    handle_ticket_action,
    start_message_user,
    send_message_to_user,
    cancel_message,
    ADMIN_MESSAGE_USER,
)
from app.handlers.cart import (
    view_cart,
    add_product_to_cart,
    increase_qty,
    decrease_qty,
    remove_item,
    clear_cart_handler,
    cart_noop,
    CART_CALLBACK,
)
from app.handlers.checkout import (
    start_checkout,
    set_fulfillment,
    set_address as checkout_set_address,
    set_phone as checkout_set_phone,
    show_summary,
    proceed_to_payment,
    process_payment,
    cancel_checkout,
    CHECKOUT_FULFILLMENT,
    CHECKOUT_ADDRESS,
    CHECKOUT_PHONE,
    CHECKOUT_SUMMARY,
    CHECKOUT_PAYMENT,
)
from app.utils.keyboards import (
    MAIN_MENU_CALLBACK,
    CATALOG_CALLBACK,
    SEARCH_CALLBACK,
    ORDER_START_CALLBACK,
    DELIVERY_CALLBACK,
    REFILL_CALLBACK,
    PHARMACIST_CALLBACK,
    HOURS_CALLBACK,
    SUPPORT_CALLBACK,
    BACK_CALLBACK,
    CART_CALLBACK,
    main_menu,
)
from app.utils.texts import error_text, private_chat_only_text, use_menu_text
from app.utils.rate_limit import RateLimiter
from app.utils.validators import is_private_chat


logger = logging.getLogger(__name__)


def _init_db(database_url: str) -> None:
    engine, _ = create_engine_and_session(database_url)
    Base.metadata.create_all(bind=engine)


def _build_app() -> Application:
    print("Booting Aradom bot…")
    print("Handlers registered: start, menu, catalog, search, cart, checkout, order, refill, pharmacist, support, admin, admin_inbox")
    cfg = load_config()
    setup_logging(cfg.log_level)

    engine, session_factory = create_engine_and_session(cfg.database_url)
    Base.metadata.create_all(bind=engine)

    app = Application.builder().token(cfg.bot_token).build()
    app.bot_data["config"] = cfg
    app.bot_data["session_factory"] = session_factory
    app.bot_data["rate_limiter"] = RateLimiter()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("broadcast", admin_broadcast))
    app.add_handler(CommandHandler("admin", admin_menu))
    
    # Admin inbox conversation (for messaging users)
    admin_msg_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(start_message_user, pattern=r"^ADMIN_MSG_USER:")],
        states={
            ADMIN_MESSAGE_USER: [
                CommandHandler("cancel", cancel_message),
                MessageHandler(filters.TEXT & ~filters.COMMAND, send_message_to_user),
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel_message)],
    )
    app.add_handler(admin_msg_conv)
    
    # Admin inbox callbacks
    app.add_handler(CallbackQueryHandler(admin_menu_callback, pattern=r"^ADMIN_MENU$"))
    app.add_handler(CallbackQueryHandler(show_daily_summary, pattern=r"^ADMIN_SUMMARY$"))
    app.add_handler(CallbackQueryHandler(show_orders, pattern=r"^ADMIN_ORDERS:"))
    app.add_handler(CallbackQueryHandler(show_order_detail, pattern=r"^ADMIN_ORDER_DETAIL:"))
    app.add_handler(CallbackQueryHandler(handle_order_action, pattern=r"^ADMIN_ORDER_ACTION:"))
    app.add_handler(CallbackQueryHandler(show_refills, pattern=r"^ADMIN_REFILLS:"))
    app.add_handler(CallbackQueryHandler(show_refill_detail, pattern=r"^ADMIN_REFILL_DETAIL:"))
    app.add_handler(CallbackQueryHandler(handle_refill_action, pattern=r"^ADMIN_REFILL_ACTION:"))
    app.add_handler(CallbackQueryHandler(show_tickets, pattern=r"^ADMIN_TICKETS:"))
    app.add_handler(CallbackQueryHandler(show_ticket_detail, pattern=r"^ADMIN_TICKET_DETAIL:"))
    app.add_handler(CallbackQueryHandler(handle_ticket_action, pattern=r"^ADMIN_TICKET_ACTION:"))
    
    # Channel subscription check callback
    app.add_handler(CallbackQueryHandler(check_subscription_callback, pattern=r"^CHECK_SUBSCRIPTION$"))

    app.add_handler(CallbackQueryHandler(show_menu, pattern=f"^{MAIN_MENU_CALLBACK}$"))
    app.add_handler(CallbackQueryHandler(handle_back, pattern=f"^{BACK_CALLBACK}$"))
    app.add_handler(CallbackQueryHandler(show_delivery_info, pattern=f"^{DELIVERY_CALLBACK}$"))
    app.add_handler(CallbackQueryHandler(show_hours_location, pattern=f"^{HOURS_CALLBACK}$"))

    app.add_handler(CallbackQueryHandler(show_catalog, pattern=f"^{CATALOG_CALLBACK}$"))
    app.add_handler(CallbackQueryHandler(show_category, pattern=r"^CATALOG_CATEGORY:"))
    app.add_handler(CallbackQueryHandler(show_page, pattern=r"^CATALOG_PAGE:"))
    app.add_handler(CallbackQueryHandler(show_product, pattern=r"^PRODUCT:"))
    
    # Catalog filters
    app.add_handler(CallbackQueryHandler(toggle_filter, pattern=r"^FILTER_TOGGLE:"))
    app.add_handler(CallbackQueryHandler(cycle_sort, pattern=r"^FILTER_SORT_CYCLE$"))

    # Cart handlers
    app.add_handler(CallbackQueryHandler(view_cart, pattern=f"^{CART_CALLBACK}$"))
    app.add_handler(CallbackQueryHandler(add_product_to_cart, pattern=r"^ADD_TO_CART:"))
    app.add_handler(CallbackQueryHandler(increase_qty, pattern=r"^CART_INC:"))
    app.add_handler(CallbackQueryHandler(decrease_qty, pattern=r"^CART_DEC:"))
    app.add_handler(CallbackQueryHandler(remove_item, pattern=r"^CART_REMOVE:"))
    app.add_handler(CallbackQueryHandler(clear_cart_handler, pattern=r"^CART_CLEAR$"))
    app.add_handler(CallbackQueryHandler(cart_noop, pattern=r"^CART_NOOP$"))
    
    # Checkout conversation handler
    checkout_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(start_checkout, pattern=r"^CHECKOUT_START$")],
        states={
            CHECKOUT_FULFILLMENT: [
                CallbackQueryHandler(set_fulfillment, pattern=r"^CHECKOUT_FULFILL:"),
            ],
            CHECKOUT_ADDRESS: [
                MessageHandler(filters.LOCATION | filters.TEXT, checkout_set_address),
            ],
            CHECKOUT_PHONE: [
                MessageHandler(filters.CONTACT | filters.TEXT, checkout_set_phone),
            ],
            CHECKOUT_SUMMARY: [
                CallbackQueryHandler(proceed_to_payment, pattern=r"^CHECKOUT_TO_PAYMENT$"),
                CallbackQueryHandler(view_cart, pattern=f"^{CART_CALLBACK}$"),
                CallbackQueryHandler(cancel_checkout, pattern=r"^CHECKOUT_CANCEL$"),
            ],
            CHECKOUT_PAYMENT: [
                CallbackQueryHandler(process_payment, pattern=r"^CHECKOUT_PAY:"),
                CallbackQueryHandler(show_summary, pattern=r"^CHECKOUT_BACK_SUMMARY$"),
                CallbackQueryHandler(cancel_checkout, pattern=r"^CHECKOUT_CANCEL$"),
            ],
        },
        fallbacks=[
            CallbackQueryHandler(cancel_checkout, pattern=r"^CHECKOUT_CANCEL$"),
            CallbackQueryHandler(view_cart, pattern=f"^{CART_CALLBACK}$"),
        ],
    )
    app.add_handler(checkout_conv)

    search_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(search_start, pattern=f"^{SEARCH_CALLBACK}$")],
        states={
            SEARCH_QUERY: [MessageHandler(filters.TEXT & ~filters.COMMAND, search_query)],
        },
        fallbacks=[],
    )
    app.add_handler(search_conv)

    order_conv = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(start_order, pattern=f"^{ORDER_START_CALLBACK}$"),
            CallbackQueryHandler(set_order_product_from_callback, pattern=r"^ADD_TO_ORDER:"),
        ],
        states={
            ORDER_PRODUCT: [MessageHandler(filters.TEXT & ~filters.COMMAND, set_order_product)],
            ORDER_QTY: [MessageHandler(filters.TEXT & ~filters.COMMAND, set_quantity)],
            ORDER_DELIVERY: [CallbackQueryHandler(set_delivery_method, pattern=r"^DELIVERY:")],
            ORDER_ADDRESS: [MessageHandler(filters.LOCATION | filters.TEXT, set_address)],
            ORDER_PHONE: [MessageHandler(filters.CONTACT | filters.TEXT, set_phone)],
            ORDER_CONFIRM: [
                CallbackQueryHandler(confirm_order, pattern=r"^ORDER_CONFIRM$"),
                CallbackQueryHandler(cancel_order, pattern=r"^ORDER_CANCEL$"),
            ],
        },
        fallbacks=[],
    )
    app.add_handler(order_conv)

    refill_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(start_refill, pattern=f"^{REFILL_CALLBACK}$")],
        states={
            REFILL_MED: [MessageHandler(filters.TEXT & ~filters.COMMAND, set_med)],
            REFILL_QTY: [MessageHandler(filters.TEXT & ~filters.COMMAND, set_qty)],
            REFILL_PHOTO: [MessageHandler(filters.PHOTO | filters.Document.ALL, set_photo)],
            REFILL_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, set_name)],
            REFILL_PHONE: [MessageHandler(filters.CONTACT | filters.TEXT, refill_phone)],
            REFILL_DELIVERY: [CallbackQueryHandler(refill_delivery, pattern=r"^REFILL_DELIVERY:")],
            REFILL_CONFIRM: [
                CallbackQueryHandler(confirm_refill, pattern=r"^REFILL_CONFIRM$"),
                CallbackQueryHandler(cancel_refill, pattern=r"^REFILL_CANCEL$"),
            ],
        },
        fallbacks=[],
    )
    app.add_handler(refill_conv)

    pharmacist_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(show_pharmacist, pattern=f"^{PHARMACIST_CALLBACK}$")],
        states={
            ASK_QUESTION: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_question)],
        },
        fallbacks=[],
    )
    app.add_handler(pharmacist_conv)
    app.add_handler(CallbackQueryHandler(handle_faq, pattern=r"^FAQ:"))

    support_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(start_support, pattern=f"^{SUPPORT_CALLBACK}$")],
        states={
            SUPPORT_TYPE: [CallbackQueryHandler(set_type, pattern=r"^SUPPORT_TYPE:")],
            SUPPORT_MESSAGE: [MessageHandler(filters.TEXT & ~filters.COMMAND, set_message)],
            SUPPORT_ATTACHMENT: [MessageHandler(filters.PHOTO | filters.Document.ALL | filters.TEXT, set_attachment)],
        },
        fallbacks=[],
    )
    app.add_handler(support_conv)

    app.add_handler(CallbackQueryHandler(update_status, pattern=r"^ADMIN_STATUS:"))
    app.add_handler(CallbackQueryHandler(mark_payment_received, pattern=r"^ADMIN_PAYMENT:"))

    async def fallback_message(update, context):
        if not is_private_chat(update):
            await update.effective_message.reply_text(private_chat_only_text())
            return
        await update.effective_message.reply_text(use_menu_text(), reply_markup=main_menu())

    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, fallback_message))

    async def error_handler(update, context):
        logger.exception("Unhandled error", exc_info=context.error)
        if update and update.effective_message:
            await update.effective_message.reply_text(error_text())

    app.add_error_handler(error_handler)
    return app


def main() -> None:
    app = _build_app()
    app.run_polling()


if __name__ == "__main__":
    main()

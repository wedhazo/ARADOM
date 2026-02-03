from __future__ import annotations

from telegram import Update
from telegram.ext import ContextTypes

from app.utils.keyboards import MAIN_MENU_CALLBACK, back_main_menu, main_menu
from app.utils.texts import delivery_info_text, hours_location_text, menu_title, private_chat_only_text
from app.utils.validators import is_private_chat


async def show_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_private_chat(update):
        await update.effective_message.reply_text(private_chat_only_text())
        return
    cfg = context.application.bot_data["config"]
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(
            menu_title(cfg.pharmacy_name), reply_markup=main_menu()
        )
    else:
        await update.effective_message.reply_text(
            menu_title(cfg.pharmacy_name), reply_markup=main_menu()
        )


async def handle_back(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await show_menu(update, context)


async def show_delivery_info(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(
            delivery_info_text(),
            reply_markup=back_main_menu(),
        )
    else:
        await update.effective_message.reply_text(
            delivery_info_text(),
            reply_markup=back_main_menu(),
        )


async def show_hours_location(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = hours_location_text()
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(text, reply_markup=back_main_menu())
    else:
        await update.effective_message.reply_text(text, reply_markup=back_main_menu())

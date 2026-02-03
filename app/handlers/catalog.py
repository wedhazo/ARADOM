from __future__ import annotations

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler

from app.services.catalog_service import (
    alternatives,
    get_product,
    list_categories,
    list_products_by_category,
    list_products_filtered,
    search_products,
    search_products_advanced,
    CatalogFilters,
)
from app.utils.keyboards import (
    CATALOG_CALLBACK,
    MAIN_MENU_CALLBACK,
    back_main_menu,
    catalog_categories,
    catalog_pagination,
    product_actions,
)
from app.utils.texts import (
    alternatives_message,
    alternatives_text,
    browse_title,
    category_page_text,
    no_products_found_text,
    product_card,
    private_chat_only_text,
    rate_limit_text,
    search_results_text,
    search_title,
    use_menu_text,
)
from app.utils.validators import is_private_chat, validate_text_length
from app.db import get_session

SEARCH_QUERY = 1
PER_PAGE = 10


def _get_filters(context: ContextTypes.DEFAULT_TYPE) -> CatalogFilters:
    """Get current catalog filters from user data."""
    user_data = context.user_data
    return CatalogFilters(
        in_stock_only=user_data.get("filter_in_stock", False),
        no_prescription=user_data.get("filter_no_rx", False),
        sort_by=user_data.get("filter_sort", "name"),
        category=user_data.get("filter_category"),
    )


def _build_filter_buttons(filters: CatalogFilters) -> list[list[InlineKeyboardButton]]:
    """Build filter toggle buttons."""
    stock_icon = "✅" if filters.in_stock_only else "⬜"
    rx_icon = "✅" if filters.no_prescription else "⬜"
    
    sort_labels = {"name": "A-Z", "price_asc": "💰↑", "price_desc": "💰↓"}
    
    return [
        [
            InlineKeyboardButton(f"{stock_icon} In Stock", callback_data="FILTER_TOGGLE:in_stock"),
            InlineKeyboardButton(f"{rx_icon} No Rx", callback_data="FILTER_TOGGLE:no_rx"),
        ],
        [
            InlineKeyboardButton(f"Sort: {sort_labels.get(filters.sort_by, 'A-Z')}", callback_data="FILTER_SORT_CYCLE"),
        ],
    ]


async def show_catalog(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not is_private_chat(update):
        await update.effective_message.reply_text(private_chat_only_text())
        return ConversationHandler.END
    await update.callback_query.answer()
    
    # Clear filters when returning to main catalog
    context.user_data.pop("filter_in_stock", None)
    context.user_data.pop("filter_no_rx", None)
    context.user_data.pop("filter_sort", None)
    context.user_data.pop("filter_category", None)
    
    session_factory = context.application.bot_data["session_factory"]
    with get_session(session_factory) as session:
        categories = list_categories(session)
    await update.callback_query.edit_message_text(
        browse_title(), reply_markup=catalog_categories(categories)
    )
    return ConversationHandler.END


async def show_category(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.callback_query.answer()
    data = update.callback_query.data
    _, category = data.split(":", 1)
    context.user_data["filter_category"] = category
    return await _render_category_filtered(update, context, 1)


async def show_page(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.callback_query.answer()
    _, page_str, category = update.callback_query.data.split(":", 2)
    page = int(page_str)
    if category:
        context.user_data["filter_category"] = category
    return await _render_category_filtered(update, context, page)


async def toggle_filter(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Toggle a catalog filter."""
    await update.callback_query.answer()
    data = update.callback_query.data
    _, filter_type = data.split(":", 1)
    
    if filter_type == "in_stock":
        current = context.user_data.get("filter_in_stock", False)
        context.user_data["filter_in_stock"] = not current
    elif filter_type == "no_rx":
        current = context.user_data.get("filter_no_rx", False)
        context.user_data["filter_no_rx"] = not current
    
    return await _render_category_filtered(update, context, 1)


async def cycle_sort(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Cycle through sort options."""
    await update.callback_query.answer()
    current = context.user_data.get("filter_sort", "name")
    
    sort_cycle = ["name", "price_asc", "price_desc"]
    current_idx = sort_cycle.index(current) if current in sort_cycle else 0
    next_idx = (current_idx + 1) % len(sort_cycle)
    context.user_data["filter_sort"] = sort_cycle[next_idx]
    
    return await _render_category_filtered(update, context, 1)


async def _render_category_filtered(update: Update, context: ContextTypes.DEFAULT_TYPE, page: int) -> int:
    """Render category with filters applied."""
    try:
        filters = _get_filters(context)
        session_factory = context.application.bot_data["session_factory"]
        
        with get_session(session_factory) as session:
            products, total_pages = list_products_filtered(session, filters, page, PER_PAGE)

            if not products:
                buttons = _build_filter_buttons(filters)
                buttons.append([InlineKeyboardButton("🔙 Back to Categories", callback_data=CATALOG_CALLBACK)])
                buttons.append([InlineKeyboardButton("🏠 Main Menu", callback_data=MAIN_MENU_CALLBACK)])
                
                await update.callback_query.edit_message_text(
                    "📦 No products match your filters.\n\nTry adjusting the filters above.",
                    reply_markup=InlineKeyboardMarkup(buttons)
                )
                return ConversationHandler.END

            # Build product list
            buttons = _build_filter_buttons(filters)
            
            for p in products:
                stock_icon = "✅" if p.in_stock else "❌"
                rx_icon = "💊" if p.requires_prescription else ""
                label = f"{stock_icon} {p.name} - {p.price:.0f} ETB {rx_icon}"
                buttons.append([InlineKeyboardButton(label, callback_data=f"PRODUCT:{p.id}:{filters.category or ''}")])
        
        # Navigation
        nav_row = []
        if page > 1:
            nav_row.append(InlineKeyboardButton("⬅️ Prev", callback_data=f"CATALOG_PAGE:{page-1}:{filters.category or ''}"))
        if page < total_pages:
            nav_row.append(InlineKeyboardButton("➡️ Next", callback_data=f"CATALOG_PAGE:{page+1}:{filters.category or ''}"))
        if nav_row:
            buttons.append(nav_row)
        
        buttons.append([InlineKeyboardButton("🔙 Back to Categories", callback_data=CATALOG_CALLBACK)])
        buttons.append([InlineKeyboardButton("🏠 Main Menu", callback_data=MAIN_MENU_CALLBACK)])
        keyboard = InlineKeyboardMarkup(buttons)
        
        category_name = filters.category or "All Products"
        filter_status = []
        if filters.in_stock_only:
            filter_status.append("In Stock")
        if filters.no_prescription:
            filter_status.append("No Rx")
        filter_text = f" ({', '.join(filter_status)})" if filter_status else ""
        
        text = f"📦 **{category_name}**{filter_text}\n\nPage {page}/{total_pages}\n\n✅ In Stock  ❌ Out  💊 Prescription"

        await update.callback_query.edit_message_text(text, reply_markup=keyboard, parse_mode="Markdown")
    except Exception as e:
        import logging
        logging.exception(f"Error in _render_category_filtered: {e}")
        await update.callback_query.edit_message_text(
            f"Error loading products. Please try again.", reply_markup=back_main_menu()
        )
    return ConversationHandler.END


# Keep old function for backward compatibility
async def _render_category(update: Update, context: ContextTypes.DEFAULT_TYPE, category: str | None, page: int) -> int:
    context.user_data["filter_category"] = category
    return await _render_category_filtered(update, context, page)


async def show_product(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.callback_query.answer()
    _, product_id, back_category = update.callback_query.data.split(":", 2)
    session_factory = context.application.bot_data["session_factory"]
    with get_session(session_factory) as session:
        product = get_product(session, int(product_id))
        if not product:
            await update.callback_query.edit_message_text(use_menu_text(), reply_markup=back_main_menu())
            return ConversationHandler.END
        msg = product_card(
            product.name,
            product.price,
            product.currency,
            product.in_stock,
            product.requires_prescription,
            product.description,
        )
        await update.callback_query.edit_message_text(
            msg, reply_markup=product_actions(product.id, f"CATALOG_CATEGORY:{back_category}")
        )
        if not product.in_stock:
            alts = alternatives(session, product.category, product.price)
            if alts:
                items_text = "\n".join(
                    [f"- {a.name} ({a.price:.2f} {a.currency})" for a in alts]
                )
                await update.effective_message.reply_text(alternatives_message(items_text))
    return ConversationHandler.END


async def search_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not is_private_chat(update):
        await update.effective_message.reply_text(private_chat_only_text())
        return ConversationHandler.END
    limiter = context.application.bot_data["rate_limiter"]
    if not limiter.allow(update.effective_user.id, "search_start", 10, 60):
        await update.effective_message.reply_text(rate_limit_text())
        return ConversationHandler.END
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(search_title(), reply_markup=back_main_menu())
    else:
        await update.effective_message.reply_text(search_title(), reply_markup=back_main_menu())
    return SEARCH_QUERY


async def search_query(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message or not validate_text_length(update.message.text, 100):
        await update.effective_message.reply_text(use_menu_text())
        return ConversationHandler.END
    query = update.message.text.strip()
    session_factory = context.application.bot_data["session_factory"]
    
    with get_session(session_factory) as session:
        # Use advanced search with typo tolerance
        products = search_products_advanced(session, query, limit=15)
        
        if not products:
            # Build results inside session
            pass
        else:
            # Build buttons inside session to avoid detached instance error
            buttons = []
            for p in products:
                stock_icon = "✅" if p.in_stock else "❌"
                label = f"{stock_icon} {p.name} - {p.price:.0f} ETB"
                buttons.append([InlineKeyboardButton(label, callback_data=f"PRODUCT:{p.id}:{p.category}")])
    
    if not products:
        await update.effective_message.reply_text(
            f"🔍 No products found for \"{query}\"\n\nTry a different search term or check spelling.",
            reply_markup=back_main_menu()
        )
        return ConversationHandler.END
    
    buttons.append([InlineKeyboardButton("🔙 Back", callback_data=CATALOG_CALLBACK)])
    buttons.append([InlineKeyboardButton("🏠 Main Menu", callback_data=MAIN_MENU_CALLBACK)])
    await update.effective_message.reply_text(
        f"🔍 Found {len(products)} result(s) for \"{query}\"",
        reply_markup=InlineKeyboardMarkup(buttons)
    )
    return ConversationHandler.END

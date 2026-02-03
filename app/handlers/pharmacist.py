from __future__ import annotations

from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler

from app.db import get_session
from app.services.support_service import create_ticket
from app.services.user_service import get_or_create_user
from app.services.admin_service import notify_admins
from app.utils.keyboards import back_main_menu, faq_menu
from app.utils.texts import (
    admin_new_question_text,
    faq_answer,
    pharmacist_disclaimer_text,
    pharmacist_question_prompt,
    pharmacist_received_text,
    pharmacist_title,
    private_chat_only_text,
    rate_limit_text,
    use_menu_text,
)
from app.utils.validators import is_private_chat, validate_text_length
from app.utils.safety_guard import (
    append_disclaimer,
    detect_red_flags,
    should_escalate,
    get_urgent_response,
    get_escalation_response,
    format_red_flag_alert,
    format_escalation_alert,
    sanitize_user_input,
)

ASK_QUESTION = 1

async def show_pharmacist(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not is_private_chat(update):
        await update.effective_message.reply_text(private_chat_only_text())
        return ConversationHandler.END
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(
            f"{pharmacist_title()}\n\n{pharmacist_disclaimer_text()}", reply_markup=faq_menu()
        )
    else:
        await update.effective_message.reply_text(
            f"{pharmacist_title()}\n\n{pharmacist_disclaimer_text()}", reply_markup=faq_menu()
        )
    await update.effective_message.reply_text(pharmacist_question_prompt())
    return ASK_QUESTION


async def handle_faq(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.callback_query.answer()
    _, key = update.callback_query.data.split(":", 1)
    text = faq_answer(key)
    # Always append disclaimer to FAQ answers
    await update.callback_query.edit_message_text(append_disclaimer(text))
    return ConversationHandler.END


async def handle_question(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message or not validate_text_length(update.message.text, 500):
        await update.effective_message.reply_text(use_menu_text(), reply_markup=back_main_menu())
        return ConversationHandler.END

    limiter = context.application.bot_data["rate_limiter"]
    user_id = update.effective_user.id
    if not limiter.allow(user_id, "pharmacist_question", 3, 3600):
        await update.effective_message.reply_text(rate_limit_text())
        return ConversationHandler.END

    cfg = context.application.bot_data["config"]
    session_factory = context.application.bot_data["session_factory"]
    
    # Sanitize input
    question_text = sanitize_user_input(update.message.text.strip(), max_length=500)
    username = update.effective_user.username
    
    # ==========================================================================
    # SAFETY CHECK 1: Red flags (emergency symptoms)
    # ==========================================================================
    is_red_flag, red_flag_keywords = detect_red_flags(question_text)
    if is_red_flag:
        # Send urgent response to user
        await update.effective_message.reply_text(get_urgent_response(), parse_mode="Markdown")
        
        # Alert admins
        alert = format_red_flag_alert(user_id, username, question_text, red_flag_keywords)
        await notify_admins(context.application, cfg.admin_ids, alert)
        
        # Still create ticket for follow-up
        with get_session(session_factory) as session:
            user = get_or_create_user(session, user_id, username, update.effective_user.full_name)
            create_ticket(
                session=session,
                user_id=user.id,
                ticket_type="EMERGENCY_RED_FLAG",
                message=f"[RED FLAG: {', '.join(red_flag_keywords)}]\n\n{question_text}",
            )
        return ConversationHandler.END
    
    # ==========================================================================
    # SAFETY CHECK 2: Dosage/prescription advice (escalate to pharmacist)
    # ==========================================================================
    needs_escalation, escalation_keywords = should_escalate(question_text)
    if needs_escalation:
        # Send escalation response to user
        await update.effective_message.reply_text(get_escalation_response(), parse_mode="Markdown")
        
        # Alert admins with full context
        alert = format_escalation_alert(user_id, username, question_text, escalation_keywords)
        await notify_admins(context.application, cfg.admin_ids, alert)
        
        # Create ticket for pharmacist follow-up
        with get_session(session_factory) as session:
            user = get_or_create_user(session, user_id, username, update.effective_user.full_name)
            create_ticket(
                session=session,
                user_id=user.id,
                ticket_type="PHARMACIST_ESCALATION",
                message=f"[Escalation: {', '.join(escalation_keywords[:3])}]\n\n{question_text}",
            )
        return ConversationHandler.END
    
    # ==========================================================================
    # Normal question - create ticket and notify admins
    # ==========================================================================
    with get_session(session_factory) as session:
        user = get_or_create_user(session, user_id, username, update.effective_user.full_name)
        ticket = create_ticket(
            session=session,
            user_id=user.id,
            ticket_type="PHARMACY_QUESTION",
            message=question_text,
        )
    
    await notify_admins(
        context.application,
        cfg.admin_ids,
        admin_new_question_text(question_text),
    )
    
    # Send confirmation with disclaimer
    await update.effective_message.reply_text(append_disclaimer(pharmacist_received_text()))
    return ConversationHandler.END

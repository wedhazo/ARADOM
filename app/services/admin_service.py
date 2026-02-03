from __future__ import annotations

import logging
import uuid
from datetime import datetime, timedelta
from typing import Iterable, Tuple, List

from sqlalchemy import select, func
from sqlalchemy.orm import Session
from telegram import InlineKeyboardMarkup
from telegram.ext import Application

from app.models import Order, RefillRequest, SupportTicket, AuditLog, User


logger = logging.getLogger(__name__)


# =============================================================================
# Admin Notification Functions
# =============================================================================

async def notify_admins(
    app: Application,
    admin_ids: Iterable[int],
    text: str,
    keyboard: InlineKeyboardMarkup | None = None,
) -> None:
    for admin_id in admin_ids:
        try:
            await app.bot.send_message(chat_id=admin_id, text=text, reply_markup=keyboard)
        except Exception:
            logger.exception("Failed to notify admin %s", admin_id)


async def notify_admins_with_attachment(
    app: Application,
    admin_ids: Iterable[int],
    text: str,
    file_id: str,
    file_type: str,
) -> None:
    for admin_id in admin_ids:
        try:
            if file_type == "photo":
                await app.bot.send_photo(chat_id=admin_id, photo=file_id, caption=text)
            else:
                await app.bot.send_document(chat_id=admin_id, document=file_id, caption=text)
        except Exception:
            logger.exception("Failed to notify admin with attachment %s", admin_id)


# =============================================================================
# Order Management
# =============================================================================

def get_pending_orders(session: Session, page: int = 1, per_page: int = 10) -> Tuple[List[Order], int]:
    """Get paginated pending orders."""
    statuses = ["RECEIVED", "CONFIRMED", "PROCESSING"]
    total = session.scalar(
        select(func.count()).select_from(Order).where(Order.status.in_(statuses))
    ) or 0
    total_pages = max(1, (total + per_page - 1) // per_page)
    
    orders = session.execute(
        select(Order)
        .where(Order.status.in_(statuses))
        .order_by(Order.created_at.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
    ).scalars().all()
    
    return list(orders), total_pages


def update_order_status(session: Session, order_id: int, new_status: str, admin_id: int) -> Order | None:
    """Update order status and create audit log."""
    order = session.get(Order, order_id)
    if not order:
        return None
    
    old_status = order.status
    order.status = new_status
    
    # Create audit log
    audit = AuditLog(
        event_id=str(uuid.uuid4()),
        admin_id=admin_id,
        action=f"STATUS_CHANGE",
        entity_type="ORDER",
        entity_id=order_id,
        old_status=old_status,
        new_status=new_status,
    )
    session.add(audit)
    session.commit()
    
    return order


# =============================================================================
# Refill Request Management
# =============================================================================

def get_pending_refills(session: Session, page: int = 1, per_page: int = 10) -> Tuple[List[RefillRequest], int]:
    """Get paginated pending refill requests."""
    total = session.scalar(
        select(func.count()).select_from(RefillRequest).where(RefillRequest.status == "PENDING")
    ) or 0
    total_pages = max(1, (total + per_page - 1) // per_page)
    
    refills = session.execute(
        select(RefillRequest)
        .where(RefillRequest.status == "PENDING")
        .order_by(RefillRequest.created_at.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
    ).scalars().all()
    
    return list(refills), total_pages


def update_refill_status(session: Session, refill_id: int, new_status: str, admin_id: int) -> RefillRequest | None:
    """Update refill status and create audit log."""
    refill = session.get(RefillRequest, refill_id)
    if not refill:
        return None
    
    old_status = refill.status
    refill.status = new_status
    
    # Create audit log
    audit = AuditLog(
        event_id=str(uuid.uuid4()),
        admin_id=admin_id,
        action=f"STATUS_CHANGE",
        entity_type="REFILL",
        entity_id=refill_id,
        old_status=old_status,
        new_status=new_status,
    )
    session.add(audit)
    session.commit()
    
    return refill


# =============================================================================
# Support Ticket Management
# =============================================================================

def get_open_tickets(session: Session, page: int = 1, per_page: int = 10) -> Tuple[List[SupportTicket], int]:
    """Get paginated open support tickets."""
    statuses = ["OPEN", "IN_PROGRESS"]
    total = session.scalar(
        select(func.count()).select_from(SupportTicket).where(SupportTicket.status.in_(statuses))
    ) or 0
    total_pages = max(1, (total + per_page - 1) // per_page)
    
    tickets = session.execute(
        select(SupportTicket)
        .where(SupportTicket.status.in_(statuses))
        .order_by(SupportTicket.created_at.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
    ).scalars().all()
    
    return list(tickets), total_pages


def update_ticket_status(session: Session, ticket_id: int, new_status: str, admin_id: int) -> SupportTicket | None:
    """Update ticket status and create audit log."""
    ticket = session.get(SupportTicket, ticket_id)
    if not ticket:
        return None
    
    old_status = ticket.status
    ticket.status = new_status
    
    # Create audit log
    audit = AuditLog(
        event_id=str(uuid.uuid4()),
        admin_id=admin_id,
        action=f"STATUS_CHANGE",
        entity_type="TICKET",
        entity_id=ticket_id,
        old_status=old_status,
        new_status=new_status,
    )
    session.add(audit)
    session.commit()
    
    return ticket


# =============================================================================
# Daily Summary
# =============================================================================

def get_daily_summary(session: Session) -> dict:
    """Get daily statistics for admin dashboard."""
    today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    
    # Orders today
    orders_today = session.scalar(
        select(func.count()).select_from(Order).where(Order.created_at >= today)
    ) or 0
    
    pending_orders = session.scalar(
        select(func.count()).select_from(Order).where(Order.status.in_(["RECEIVED", "CONFIRMED", "PROCESSING"]))
    ) or 0
    
    # Refills today
    refills_today = session.scalar(
        select(func.count()).select_from(RefillRequest).where(RefillRequest.created_at >= today)
    ) or 0
    
    pending_refills = session.scalar(
        select(func.count()).select_from(RefillRequest).where(RefillRequest.status == "PENDING")
    ) or 0
    
    # Tickets today
    tickets_today = session.scalar(
        select(func.count()).select_from(SupportTicket).where(SupportTicket.created_at >= today)
    ) or 0
    
    open_tickets = session.scalar(
        select(func.count()).select_from(SupportTicket).where(SupportTicket.status.in_(["OPEN", "IN_PROGRESS"]))
    ) or 0
    
    # Total users
    total_users = session.scalar(select(func.count()).select_from(User)) or 0
    new_users_today = session.scalar(
        select(func.count()).select_from(User).where(User.created_at >= today)
    ) or 0
    
    return {
        "orders_today": orders_today,
        "pending_orders": pending_orders,
        "refills_today": refills_today,
        "pending_refills": pending_refills,
        "tickets_today": tickets_today,
        "open_tickets": open_tickets,
        "total_users": total_users,
        "new_users_today": new_users_today,
    }


# =============================================================================
# User Lookup
# =============================================================================

def get_user_by_id(session: Session, user_id: int) -> User | None:
    """Get user by database ID."""
    return session.get(User, user_id)


def get_user_telegram_id(session: Session, user_id: int) -> int | None:
    """Get Telegram ID for a user."""
    user = session.get(User, user_id)
    return user.telegram_id if user else None

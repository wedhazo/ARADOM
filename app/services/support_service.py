from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import SupportTicket


def create_ticket(
    session: Session,
    user_id: int,
    ticket_type: str,
    message: str | None,
    attachment_file_id: str | None = None,
    attachment_type: str | None = None,
) -> SupportTicket:
    ticket = SupportTicket(
        user_id=user_id,
        type=ticket_type,
        message=message,
        attachment_file_id=attachment_file_id,
        attachment_type=attachment_type,
    )
    session.add(ticket)
    session.flush()
    return ticket

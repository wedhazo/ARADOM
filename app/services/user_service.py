from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User


def get_or_create_user(session: Session, telegram_id: int, username: str | None, full_name: str | None) -> User:
    user = session.execute(select(User).where(User.telegram_id == telegram_id)).scalar_one_or_none()
    if user:
        user.username = username
        user.full_name = full_name
        return user
    user = User(telegram_id=telegram_id, username=username, full_name=full_name)
    session.add(user)
    session.flush()
    return user

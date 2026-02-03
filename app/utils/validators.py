from __future__ import annotations

import html
import re
from telegram import Update


PHONE_RE = re.compile(r"^[0-9+\-() ]{7,20}$")


def sanitize_text(value: str) -> str:
    return html.escape(value or "")


def validate_phone(value: str) -> bool:
    return bool(PHONE_RE.match(value.strip()))


def validate_quantity(value: str) -> bool:
    return value.isdigit() and 1 <= int(value) <= 99


def validate_text_length(value: str, max_len: int = 500) -> bool:
    return 1 <= len(value.strip()) <= max_len


def is_private_chat(update: Update) -> bool:
    return update.effective_chat is not None and update.effective_chat.type == "private"

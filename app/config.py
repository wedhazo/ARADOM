from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import List

from dotenv import load_dotenv

# Load .env file from project root
env_path = Path(__file__).resolve().parent.parent / ".env"
if env_path.exists():
    load_dotenv(dotenv_path=env_path)


@dataclass(frozen=True)
class Config:
    bot_token: str
    database_url: str
    pharmacy_name: str
    support_username: str
    channel_username: str
    admin_ids: List[int]
    log_level: str


def _parse_admin_ids(value: str) -> List[int]:
    if not value:
        return []
    ids: List[int] = []
    for part in value.split(","):
        part = part.strip()
        if not part:
            continue
        if part.isdigit():
            ids.append(int(part))
    return ids


def load_config() -> Config:
    bot_token = os.getenv("BOT_TOKEN", "").strip()
    database_url = os.getenv(
        "DATABASE_URL", "sqlite:///./aradom.db"
    ).strip()
    pharmacy_name = os.getenv(
        "PHARMACY_NAME", "ኣርዓዶም ፋርማሲ (Aradom Pharmacy)"
    ).strip()
    support_username = os.getenv("SUPPORT_USERNAME", "AradomSupport").strip()
    channel_username = os.getenv("CHANNEL_USERNAME", "AradomPharmacy").strip()
    admin_ids = _parse_admin_ids(os.getenv("ADMIN_IDS", ""))
    log_level = os.getenv("LOG_LEVEL", "INFO").strip().upper()

    if not bot_token:
        raise RuntimeError("BOT_TOKEN is required")

    return Config(
        bot_token=bot_token,
        database_url=database_url,
        pharmacy_name=pharmacy_name,
        support_username=support_username,
        channel_username=channel_username,
        admin_ids=admin_ids,
        log_level=log_level,
    )

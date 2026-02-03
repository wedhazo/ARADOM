from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv


def load_env() -> Path | None:
    base_dir = Path(__file__).resolve().parent
    env_path = base_dir / ".env"
    env_example_path = base_dir / ".env.example"

    if env_path.exists():
        load_dotenv(dotenv_path=env_path)
        return env_path

    if env_example_path.exists():
        load_dotenv(dotenv_path=env_example_path)
        print("WARNING: .env not found; loaded .env.example read-only")
        return env_example_path

    print("WARNING: no .env or .env.example found")
    return None


def main() -> int:
    loaded_path = load_env()
    print(f"Env loaded from: {loaded_path if loaded_path else 'none'}")
    print("BOT_TOKEN set:", bool(os.getenv("BOT_TOKEN")))
    print("ADMIN_IDS set:", bool(os.getenv("ADMIN_IDS")))
    print("DATABASE_URL set:", bool(os.getenv("DATABASE_URL")))
    return 0 if os.getenv("BOT_TOKEN") else 1


if __name__ == "__main__":
    raise SystemExit(main())

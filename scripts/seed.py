"""CLI entry point for idempotent synthetic database seeding."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.database import get_sessionmaker  # noqa: E402
from backend.services.seed_service import DEMO_CREDENTIALS, seed_database  # noqa: E402


def main() -> int:
    SessionLocal = get_sessionmaker()
    with SessionLocal() as db:
        summary = seed_database(db)
    print("CAREMESH AI — Idempotent Synthetic Seed Complete")
    print(json.dumps(summary, indent=2))
    print("\nSeeded Demo Accounts (Prototype Only):")
    for role_key, info in DEMO_CREDENTIALS.items():
        print(f"  - {role_key.upper()}: {info['email']} / {info['password']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

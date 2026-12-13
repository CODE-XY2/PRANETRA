"""Standalone Supabase PostgreSQL connection verification script."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.database import check_database_health  # noqa: E402


def main() -> int:
    print("CAREMESH AI — PostgreSQL Connection Check")
    print("=" * 48)
    result = check_database_health()
    print(json.dumps(result, indent=2))
    if not result.get("database_connected"):
        print("\nNext steps:")
        print("1. Copy .env.example to .env at the repository root.")
        print("2. Replace [YOUR-DATABASE-PASSWORD] with your Supabase DB password.")
        print("3. See docs/DATABASE_SETUP.md for Session Pooler vs Direct details.")
        return 1
    print("\nPostgreSQL connection verified successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

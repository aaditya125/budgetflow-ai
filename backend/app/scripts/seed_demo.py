"""Seed synthetic demo data without affecting real-mode records.

Usage:
    python -m app.scripts.seed_demo [--reset]
"""

from __future__ import annotations

import argparse

from app.database.session import Base, get_engine, get_session_factory
from app.models import entities  # noqa: F401
from app.services.seed import seed_demo_data


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed BudgetFlow AI demo data.")
    parser.add_argument("--reset", action="store_true", help="Reset demo data before seeding.")
    args = parser.parse_args()

    Base.metadata.create_all(bind=get_engine())
    db = get_session_factory()()
    try:
        reqs, budgets = seed_demo_data(db, force_reset=args.reset)
        print(f"Seeded demo data: {reqs} synthetic request(s), {budgets} demo budget(s).")
    finally:
        db.close()


if __name__ == "__main__":
    main()

"""Reset synthetic demo data without touching real-mode records.

Usage:
    python -m app.scripts.reset_demo
"""

from __future__ import annotations

from app.database.session import Base, get_engine, get_session_factory
from app.models import entities  # noqa: F401
from app.services.seed import reset_demo_data


def main() -> None:
    Base.metadata.create_all(bind=get_engine())
    db = get_session_factory()()
    try:
        reqs, res = reset_demo_data(db)
        print(
            f"Reset demo data: removed {reqs} demo request(s) and {res} reservation(s). "
            "Real-mode data was untouched."
        )
    finally:
        db.close()


if __name__ == "__main__":
    main()

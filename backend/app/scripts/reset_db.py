"""Drop and recreate every table. Development only.

``Base.metadata.create_all`` creates missing tables but never alters existing
ones, so a schema change (for example the move from ``vendors`` +
``invoices`` to a single ``invoices`` entity) needs a fresh database. Alembic
is the production answer; this script is the quick local reset.

Usage:
    python -m app.scripts.reset_db --yes
"""

from __future__ import annotations

import argparse

from app import models  # noqa: F401  (register models before drop/create)
from app.database.connection import Base, engine


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Skip the interactive confirmation.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    if not args.yes:
        confirmation = input(
            "This deletes every row in every table. Type 'reset' to continue: "
        )
        if confirmation.strip().lower() != "reset":
            print("Aborted.")
            return 1

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    print("Database reset complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

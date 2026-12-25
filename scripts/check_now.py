"""Run one check without starting the app, and print what changed."""

import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import select  # noqa: E402

from japply.db import Base, Change, Session, engine, now  # noqa: E402
from japply.watcher import run_check  # noqa: E402

MAX_LINES = 5  # per change


def main():
    Base.metadata.create_all(engine)
    started = now() - timedelta(seconds=1)
    print("Checking every page, please wait...")
    summary = run_check()
    with Session() as session:
        for change in session.scalars(select(Change).where(Change.found_at >= started)):
            print(f"\n{change.page.school}: {change.page.url}")
            for sign, lines in (("+", change.added), ("-", change.removed)):
                for line in lines[:MAX_LINES]:
                    print(f"  {sign} {line[:150]}")
                if len(lines) > MAX_LINES:
                    print(f"  {sign} ...and {len(lines) - MAX_LINES} more")
    print()
    for name, value in summary.items():
        print(f"{name}: {value}")


if __name__ == "__main__":
    main()

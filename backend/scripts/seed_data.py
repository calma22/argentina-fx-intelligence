"""Seed initial historical data for development."""

import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.database import SessionLocal
from app.services.pipeline import DailyPipeline


def main():
    db = SessionLocal()
    try:
        for days_ago in range(30, -1, -1):
            target = date.today() - timedelta(days=days_ago)
            print(f"Seeding {target}...")
            DailyPipeline(db).run(target)
        print("Seed complete.")
    finally:
        db.close()


if __name__ == "__main__":
    main()

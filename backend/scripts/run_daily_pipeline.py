"""Run the daily pipeline (for GitHub Actions or manual cron)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.database import SessionLocal
from app.services.pipeline import DailyPipeline


def main() -> int:
    db = SessionLocal()
    try:
        report = DailyPipeline(db).run()
        print(f"Pipeline OK — score: {report['total_score']}, rec: {report['recommendation']}")
        return 0
    except Exception as e:
        print(f"Pipeline FAILED: {e}", file=sys.stderr)
        return 1
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())

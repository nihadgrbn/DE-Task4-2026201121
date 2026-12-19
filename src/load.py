import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd

from src.logger import get_logger

DEFAULT_DB_PATH = Path(os.getenv("DB_PATH", "data/warehouse.db"))
logger = get_logger("load")

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS gold_sensor_daily (
    sensor TEXT NOT NULL,
    day TEXT NOT NULL,
    city TEXT NOT NULL,
    avg_temp_c REAL NOT NULL,
    max_pm25 REAL NOT NULL,
    pm25_over_35_hours INTEGER NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (sensor, day)
);
"""

UPSERT_SQL = """
INSERT INTO gold_sensor_daily (
    sensor, day, city, avg_temp_c, max_pm25, pm25_over_35_hours, updated_at
) VALUES (?, ?, ?, ?, ?, ?, ?)
ON CONFLICT(sensor, day) DO UPDATE SET
    city = excluded.city,
    avg_temp_c = excluded.avg_temp_c,
    max_pm25 = excluded.max_pm25,
    pm25_over_35_hours = excluded.pm25_over_35_hours,
    updated_at = excluded.updated_at;
"""


def load_day(
    day: str,
    gold_root: Path = Path("gold"),
    db_path: Path = DEFAULT_DB_PATH,
) -> int:
    gold_path = gold_root / f"day={day}" / "daily_summary.parquet"
    if not gold_path.exists():
        raise FileNotFoundError(f"Gold file not found: {gold_path}")

    df = pd.read_parquet(gold_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    now_iso = datetime.now(timezone.utc).isoformat()

    rows = [
        (
            str(r.sensor),
            str(r.day),
            str(r.city),
            float(r.avg_temp_c),
            float(r.max_pm25),
            int(r.pm25_over_35_hours),
            now_iso,
        )
        for r in df.itertuples(index=False)
    ]

    with sqlite3.connect(db_path) as conn:
        conn.execute(CREATE_TABLE_SQL)
        conn.executemany(UPSERT_SQL, rows)
        conn.commit()
        total_count = conn.execute("SELECT COUNT(*) FROM gold_sensor_daily").fetchone()[0]

    logger.info("LOAD day=%s upserted=%d total_count=%d db=%s", day, len(rows), total_count, db_path)
    return total_count


if __name__ == "__main__":
    import sys
    target_day = sys.argv[1] if len(sys.argv) > 1 else "2026-11-03"
    count = load_day(target_day)
    print(f"Loaded {target_day}. Total rows in gold_sensor_daily: {count}")
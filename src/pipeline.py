import sqlite3
import sys

from src.extract import extract_day
from src.transform import transform_day
from src.load import load_day, DEFAULT_DB_PATH
from src.logger import get_logger

logger = get_logger("pipeline")


def run_pipeline(day: str) -> int:
    logger.info("PIPELINE_START day=%s", day)
    extract_day(day)
    transform_day(day)
    total_count = load_day(day)
    logger.info("PIPELINE_END day=%s total_count=%d", day, total_count)
    return total_count


def show_table_summary() -> None:
    with sqlite3.connect(DEFAULT_DB_PATH) as conn:
        count = conn.execute("SELECT COUNT(*) FROM gold_sensor_daily").fetchone()[0]
        rows = conn.execute(
            "SELECT sensor, day, avg_temp_c, max_pm25, pm25_over_35_hours "
            "FROM gold_sensor_daily ORDER BY day, sensor"
        ).fetchall()
    print(f"COUNT(*) = {count}")
    for row in rows:
        print(row)


if __name__ == "__main__":
    target_day = sys.argv[1] if len(sys.argv) > 1 else "2026-11-03"
    run_pipeline(target_day)
    show_table_summary()
import json
from pathlib import Path
import pandas as pd

from src.logger import get_logger

logger = get_logger("transform")


def transform_day(
    day: str,
    bronze_root: Path = Path("bronze"),
    silver_root: Path = Path("silver"),
    gold_root: Path = Path("gold"),
) -> Path:
    bronze_dir = bronze_root / day
    page_files = sorted(bronze_dir.glob("page_*.json"))
    if not page_files:
        raise FileNotFoundError(f"Bronze files not found in {bronze_dir}")

    records = []
    for pf in page_files:
        payload = json.loads(pf.read_text(encoding="utf-8"))
        records.extend(payload.get("items", []))

    df = pd.DataFrame(records)

    # Silver: düzgün tiplər və dublikatların təmizlənməsi
    df["sensor"] = df["sensor"].astype("string")
    df["city"] = df["city"].astype("string")
    df["ts"] = pd.to_datetime(df["ts"], format="%Y-%m-%dT%H:%M:%S")
    df["day"] = df["ts"].dt.strftime("%Y-%m-%d").astype("string")
    df["temp_c"] = pd.to_numeric(df["temp_c"], errors="raise").astype("float64")
    df["pm25"] = pd.to_numeric(df["pm25"], errors="raise").astype("float64")
    df = df.drop_duplicates(subset=["sensor", "ts"]).sort_values(["sensor", "ts"]).reset_index(drop=True)

    silver_dir = silver_root / f"day={day}"
    silver_dir.mkdir(parents=True, exist_ok=True)
    silver_path = silver_dir / "readings.parquet"
    df.to_parquet(silver_path, index=False, engine="pyarrow")
    logger.info("SILVER saved=%s rows=%d", silver_path, len(df))

    # Gold: hər sensor və gün üçün aqreqasiya
    df["is_pm25_over_35"] = df["pm25"] > 35.0
    gold_df = (
        df.groupby(["sensor", "day", "city"], as_index=False)
        .agg(
            avg_temp_c=("temp_c", "mean"),
            max_pm25=("pm25", "max"),
            pm25_over_35_hours=("is_pm25_over_35", "sum"),
        )
    )
    gold_df["avg_temp_c"] = gold_df["avg_temp_c"].round(2)
    gold_df["max_pm25"] = gold_df["max_pm25"].round(1)
    gold_df["pm25_over_35_hours"] = gold_df["pm25_over_35_hours"].astype("int64")

    gold_dir = gold_root / f"day={day}"
    gold_dir.mkdir(parents=True, exist_ok=True)
    gold_path = gold_dir / "daily_summary.parquet"
    gold_df.to_parquet(gold_path, index=False, engine="pyarrow")
    logger.info("GOLD saved=%s rows=%d", gold_path, len(gold_df))

    return gold_path


if __name__ == "__main__":
    import sys
    target_day = sys.argv[1] if len(sys.argv) > 1 else "2026-11-03"
    out = transform_day(target_day)
    print(pd.read_parquet(out))
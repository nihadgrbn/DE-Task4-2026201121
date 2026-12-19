import sys
from datetime import datetime, timedelta
from pathlib import Path

from airflow import DAG
from airflow.operators.python import PythonOperator

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.extract import extract_day
from src.transform import transform_day
from src.load import load_day


def _extract(day: str) -> None:
    extract_day(day, bronze_root=PROJECT_ROOT / "bronze")


def _transform(day: str) -> None:
    transform_day(
        day,
        bronze_root=PROJECT_ROOT / "bronze",
        silver_root=PROJECT_ROOT / "silver",
        gold_root=PROJECT_ROOT / "gold",
    )


def _load(day: str) -> None:
    load_day(
        day,
        gold_root=PROJECT_ROOT / "gold",
        db_path=PROJECT_ROOT / "data" / "warehouse.db",
    )


default_args = {
    "owner": "nihad_2026201121",
    "retries": 2,
    "retry_delay": timedelta(seconds=10),
}

with DAG(
    dag_id="week4_2026201121",
    default_args=default_args,
    description="Week 4 idempotent pipeline from unreliable API (SID 2026201121)",
    start_date=datetime(2026, 11, 1),
    schedule="@daily",
    catchup=False,
    tags=["aztu", "week4", "2026201121"],
) as dag:
    t_extract = PythonOperator(
        task_id="extract",
        python_callable=_extract,
        op_kwargs={"day": "{{ ds }}"},
    )

    t_transform = PythonOperator(
        task_id="transform",
        python_callable=_transform,
        op_kwargs={"day": "{{ ds }}"},
    )

    t_load = PythonOperator(
        task_id="load",
        python_callable=_load,
        op_kwargs={"day": "{{ ds }}"},
    )

    t_extract >> t_transform >> t_load
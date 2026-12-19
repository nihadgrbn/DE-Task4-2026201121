# Həftə 4 — Etibarsız API-dən İdempotent Data Pipeline

**Fənn:** Python ilə Data Mühəndisliyi (AzTU · Magistratura · Qrup M656a)  
**Tələbə:** Nihad Qurbanlı · **Tələbə ID:** `M2026201121` (API SID: `2026201121`)  
**Şəhər:** Bakı · **Sensorlar:** `S34-1`, `S34-2`, `S34-3`, `S34-4` · **Airflow DAG:** `week4_2026201121`

## Arxitektura
```text
Unreliable Mock API (localhost:8000, 16% fail rate: 429 & 503)
        │  retry + Retry-After + exponential backoff + jitter + generator
        ▼
Bronze: bronze/<YYYY-MM-DD>/page_<n>.json
        │  schema typing + deduplication
        ▼
Silver: silver/day=<YYYY-MM-DD>/readings.parquet
        │  daily sensor aggregation (avg_temp_c, max_pm25, pm25_over_35_hours)
        ▼
Gold:   gold/day=<YYYY-MM-DD>/daily_summary.parquet
        │  SQLite idempotent UPSERT ON CONFLICT(sensor, day)
        ▼
Warehouse: data/warehouse.db (gold_sensor_daily)

DE-Task4-2026201121/
├── mock_api_w4.py              # Fərdi etibarsız mock API serveri
├── requirements.txt            # Python asılılıqları
├── docker-compose.yml          # Apache Airflow 2.10 mühiti
├── src/
│   ├── logger.py               # Fayla (logs/pipeline.log) və terminala logging
│   ├── extract.py              # Timeout, Retry-After, backoff+jitter, generator
│   ├── transform.py            # Bronze → Silver (Parquet) → Gold aqreqasiya
│   ├── load.py                 # SQLite ON CONFLICT(sensor, day) upsert
│   └── pipeline.py             # Tam lokal CLI pipeline icrası
├── dags/
│   └── week4_2026201121.py     # Airflow DAG (extract >> transform >> load, ds)
├── logs/
│   └── pipeline.log            # Bütün icra və retry logları
├── screenshots/                # Terminal və Airflow UI sübut görüntüləri
├── REPORT.md                   # Log və Gold cədvəli əsasında hesabat
├── DECISIONS.md                # Arxitektura qərarları jurnalı
└── AI_USAGE.md                 # Süni intellekt istifadəsi qeydi

Necə İşə Salmaq Olar
1. Mock API-ni işə sal
Bash
python mock_api_w4.py 2026201121
2. Lokal Pipeline (bir gün üçün)
Bash
python -m src.pipeline 2026-11-03
(Retry parametrlərini müdafiə zamanı dəyişmək üçün MAX_RETRIES, BASE_DELAY, TIMEOUT_SEC environment dəyişənlərindən istifadə etmək olar.)

3. Airflow DAG və Backfill
Bash
airflow dags test week4_2026201121 2026-11-03
airflow dags backfill week4_2026201121 -s 2026-11-01 -e 2026-11-07
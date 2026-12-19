### 2. `DECISIONS.md`


## Qərar 1: Retry sayı və gecikmə strategiyası
- **Seçilən həll:** `MAX_RETRIES=6`, `TIMEOUT_SEC=5`, `5xx` və şəbəkə xətaları üçün `exponential backoff + jitter` (`0.5 * 2^(attempt-1) + uniform(0, 0.5)`, maksimum `16s`), `429` üçün serverin `Retry-After` başlığı + kiçik random jitter, digər `4xx` xətaları üçün isə fail-fast (təkrar cəhd etməmək). Parametrlər environment dəyişənləri (`MAX_RETRIES`, `BASE_DELAY`, `TIMEOUT_SEC`) ilə idarə olunur.
- **Rədd edilən alternativ:** Sabit interval (məsələn, hər dəfə 2 saniyə) və ya sonsuz retry dövrü.
- **Səbəb:** Sabit interval çoxsaylı klientlər eyni anda sorğu atdıqda *thundering herd* problemi yaradır, sonsuz retry isə Airflow worker-ini bloklayır. `429` zamanı `Retry-After` başlığına hörmət etmək rate-limit qaydalarına uyğundur.

## Qərar 2: İdempotentlik üsulu
- **Seçilən həll:** SQLite `gold_sensor_daily` cədvəlində `(sensor, day)` composite `PRIMARY KEY` və `INSERT INTO ... ON CONFLICT(sensor, day) DO UPDATE SET ...` (upsert).
- **Rədd edilən alternativ:** Hər icradan əvvəl bütün cədvəli `TRUNCATE` / `DELETE` etmək və ya sadə `INSERT` yazmaq.
- **Səbəb:** Sadə `INSERT` təkrar icrada dublikat yaradır; tam `TRUNCATE` isə əvvəlki günlərin tarixi datasını silir. `ON CONFLICT` upsert yalnız müvafiq `(sensor, day)` sətirlərini yeniləyərək backfill və təkrar icraları tam idempotent edir.

## Qərar 3: Partisiyalama (Partitioning)
- **Seçilən həll:** Bronze qatında tarixə görə qovluq (`bronze/<YYYY-MM-DD>/page_<n>.json`), Silver və Gold qatlarında isə Hive-style tarix partisiyalaması (`silver/day=<YYYY-MM-DD>/readings.parquet`, `gold/day=<YYYY-MM-DD>/daily_summary.parquet`).
- **Rədd edilən alternativ:** Bütün günlərin datasını tək bir böyük JSON və ya tək bir Parquet faylına append etmək.
- **Səbəb:** Tək fayla append etmək idempotentliyi pozur (eyni gün təkrar işləsə dublikat yaranır) və ayrıca bir günü yenidən emal etməyi çətinləşdirir. Günlük partisiya ilə Airflow-da istənilən `ds` gününü müstəqil şəkildə yenidən işlətmək mümkündür.
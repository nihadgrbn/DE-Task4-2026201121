# Həftə 4 — Hesabat: Etibarsız API-dən İdempotent Pipeline

- **Tələbə:** Nihad Qurbanlı
- **Tələbə ID:** M2026201121 (API SID: `2026201121`)
- **Qrup:** M656a
- **Şəhər:** Bakı
- **Sensorlar (4 ədəd):** `S34-1`, `S34-2`, `S34-3`, `S34-4`
- **API xəta tezliyi:** 16% (~5.3% `429`, ~10.7% `503`)
- **Airflow DAG:** `week4_2026201121` (backfill dövrü: `2026-11-01` – `2026-11-07`)

## 1. API Kəşfi
`per_page=20` parametri ilə bir günün datası 96 sətirdir (`4 sensor × 24 saat`) və **5 səhifədə** gəlir (ilk 4 səhifədə 20, 5-ci səhifədə 16 element; 6-cı səhifə boş `items: []` qaytarır). Test zamanı `200 OK`, `429 Too Many Requests` (`Retry-After: 2` başlığı ilə) və `503 Service Unavailable` status kodları müşahidə olundu.

## 2. Log Statistikası (`logs/pipeline.log`)
Aşağıdakı rəqəmlər birbaşa `logs/pipeline.log` faylından çıxarılıb:

| Göstərici | Dəyər |
|---|---|
| Cəmi HTTP sorğu (`REQUEST`) | **121** |
| Uğurlu cavab (`200 OK`) | **102** |
| Rate limit (`429 Too Many Requests`) | **8** |
| Server xətası (`503 Service Unavailable`) | **11** |
| Cəmi təkrar cəhd (`RETRY`) | **34** *(19 HTTP `429`/`503` + 15 ilkin Docker şəbəkə testi)* |
| Ən uzun gözləmə müddəti | **8.394 s** *(exponential backoff + jitter, 6-cı cəhd)* |

## 3. Gold Cədvəli Nəticələri (`gold_sensor_daily`)
İdempotentlik testi zamanı `2026-11-03` tarixi ardıcıl iki dəfə icra edildi və `COUNT(*)` hər iki halda dəyişməz qaldı (`COUNT(*) = 4`). Backfill və icralardan sonra cədvəldə cəmi **36** sətir mövcuddur.

**PM2.5 > 35 həddini ən çox aşan sensor və gün:**
- **1-ci yer:** Sensor **`S34-1`**, tarix **`2026-11-01`** (Bakı) — **10 saat** (`max_pm25 = 53.9`, `avg_temp_c = 13.15°C`)

Top 5 nəticə:

| Sensor | Tarix | Şəhər | Orta Temp (°C) | Maks PM2.5 | PM2.5 > 35 (saat) |
|---|---|---|---:|---:|---:|
| `S34-1` | `2026-11-01` | Bakı | 13.15 | 53.9 | **10** |
| `S34-1` | `2026-12-19` | Bakı | 11.88 | 58.2 | 9 |
| `S34-3` | `2026-11-06` | Bakı | 13.08 | 55.6 | 9 |
| `S34-2` | `2026-11-05` | Bakı | 10.62 | 54.4 | 8 |
| `S34-2` | `2026-11-01` | Bakı | 10.56 | 58.6 | 7 |

## 4. Sınanan Alətlər və Öyrənilənlər
- **`curl -i`:** Cavabın status kodunu və `Retry-After: 2` kimi HTTP başlıqlarını Python kodu yazmadan birbaşa terminalda yoxlamağı sürətləndirdi.
- **`airflow dags test week4_2026201121 2026-11-03`:** Airflow UI-a girmədən və scheduler gözləmədən bir run-ı terminalda tez debug etməyə imkan verdi.
- **`mock_api_w4.py` kodunu oxumaq:** Cəmi 30 sətirlik `http.server` ilə deterministik seed (`random.Random(SID)`) əsasında etibarsız API-ni necə simulyasiya etməyi göstərdi.
- **Jitter-in mənası:** Minlərlə klient eyni anda sabit "2 saniyə gözlə" desə, hamısı eyni anda serverə yenidən yüklənər (*thundering herd*); random jitter sorğuları zamana yayaraq serverin bərpa olunmasına imkan verir.
# Süni İntellekt İstifadəsi (AI_USAGE.md)

Bu tapşırıqda **Gemini** köməkçi alət kimi istifadə olunub. İşin mərhələlər üzrə təxmini bölgüsü aşağıdakı kimidir:

| Mərhələ | AI köməyi (%) | Şəxsi icra və yoxlama (%) | İzah |
|---|---:|---:|---|
| Struktur və planlama | 50% | 50% | Qovluq arxitekturası (`src/`, `dags/`, `logs/`, `screenshots/`) və 6 commit-lik planın qurulması |
| Kod yazımı (`extract`, `transform`, `load`, `DAG`) | 60% | 40% | Generator, `Retry-After`, exponential backoff + jitter, SQLite upsert və Airflow DAG kodlarının hazırlanması, lokalda adaptasiya və yoxlanması |
| Debug və mühit quraşdırılması | 50% | 50% | Windows MSYS2 Python wheel xətası, Docker `API_URL` əlaqəsi və Airflow 2.10.4 Graph UI (`id: null`) bug-ının həlli |
| İcra, test, backfill və sübutlar | 10% | 90% | Lokal API kəşfi, idempotentlik testi, 7 günlük Airflow backfill, logların toplanması və ekran görüntülərinin çəkilməsi |
| Sənədləşdirmə (`README.md`, `REPORT.md`, `DECISIONS.md`) | 60% | 40% | Mətn strukturunun hazırlanması (bütün rəqəmlər lokal `logs/pipeline.log` və `data/warehouse.db` nəticələrindən götürülüb) |

**Ümumi təxmini nisbət:** ~45% AI köməyi / ~55% şəxsi icra, test və inteqrasiya.

Bütün kod sətirləri, retry/jitter məntiqi, SQLite `ON CONFLICT` upsert mexanizmi və Airflow `ds`/backfill axını lokal mühitdə şəxsən icra edilib yoxlanılıb.
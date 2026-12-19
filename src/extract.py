import json
import os
import random
import time
from pathlib import Path
from typing import Generator, Dict, Any
import requests

from src.logger import get_logger

API_URL = os.getenv("API_URL", "http://localhost:8000/v1/readings")
PER_PAGE = 20
TIMEOUT_SEC = float(os.getenv("TIMEOUT_SEC", "5"))
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "6"))
BASE_DELAY = float(os.getenv("BASE_DELAY", "0.5"))
MAX_DELAY = float(os.getenv("MAX_DELAY", "16.0"))

logger = get_logger("extract")


def _request_with_retry(session: requests.Session, day: str, page: int, per_page: int) -> Dict[str, Any]:
    params = {"date": day, "page": page, "per_page": per_page}

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            resp = session.get(API_URL, params=params, timeout=TIMEOUT_SEC)
            status = resp.status_code
            logger.info("REQUEST day=%s page=%d status=%d attempt=%d", day, page, status, attempt)

            if status == 200:
                return resp.json()

            if status == 429:
                retry_after = float(resp.headers.get("Retry-After", BASE_DELAY))
                jitter = random.uniform(0.0, 0.5)
                sleep_sec = round(retry_after + jitter, 3)
                reason = "Retry-After+jitter"
            elif status >= 500:
                backoff = min(MAX_DELAY, BASE_DELAY * (2 ** (attempt - 1)))
                jitter = random.uniform(0.0, 0.5)
                sleep_sec = round(backoff + jitter, 3)
                reason = "exponential_backoff+jitter"
            else:
                logger.error("NON_RETRYABLE day=%s page=%d status=%d", day, page, status)
                resp.raise_for_status()

        except requests.RequestException as exc:
            backoff = min(MAX_DELAY, BASE_DELAY * (2 ** (attempt - 1)))
            sleep_sec = round(backoff + random.uniform(0.0, 0.5), 3)
            reason = f"network_error:{type(exc).__name__}"
            logger.warning("ERROR day=%s page=%d attempt=%d error=%s", day, page, attempt, exc)

        if attempt == MAX_RETRIES:
            logger.error("FAILED day=%s page=%d after %d attempts", day, page, MAX_RETRIES)
            raise RuntimeError(f"API failed for day={day}, page={page} after {MAX_RETRIES} attempts")

        logger.warning(
            "RETRY day=%s page=%d next_attempt=%d sleep=%.3fs reason=%s",
            day, page, attempt + 1, sleep_sec, reason,
        )
        time.sleep(sleep_sec)

    raise RuntimeError("Unreachable")


def fetch_pages(day: str, per_page: int = PER_PAGE) -> Generator[Dict[str, Any], None, None]:
    with requests.Session() as session:
        page = 1
        while True:
            payload = _request_with_retry(session, day, page, per_page)
            if not payload.get("items"):
                logger.info("DONE_PAGINATION day=%s empty_page=%d", day, page)
                break
            yield payload
            page += 1


def extract_day(day: str, bronze_root: Path = Path("bronze")) -> list[Path]:
    out_dir = bronze_root / day
    out_dir.mkdir(parents=True, exist_ok=True)
    saved_files: list[Path] = []

    for payload in fetch_pages(day):
        page_num = payload["page"]
        file_path = out_dir / f"page_{page_num}.json"
        file_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        saved_files.append(file_path)
        logger.info("SAVED bronze file=%s items=%d", file_path, len(payload["items"]))

    return saved_files


if __name__ == "__main__":
    import sys
    target_day = sys.argv[1] if len(sys.argv) > 1 else "2026-11-03"
    extract_day(target_day)
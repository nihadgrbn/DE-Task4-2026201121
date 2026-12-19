import json
from pathlib import Path
from typing import Generator, Dict, Any
import requests

from src.logger import get_logger

API_URL = "http://localhost:8000/v1/readings"
PER_PAGE = 20
TIMEOUT_SEC = 5

logger = get_logger("extract")


def fetch_pages(day: str, per_page: int = PER_PAGE) -> Generator[Dict[str, Any], None, None]:
    page = 1
    while True:
        params = {"date": day, "page": page, "per_page": per_page}
        resp = requests.get(API_URL, params=params, timeout=TIMEOUT_SEC)
        logger.info("REQUEST day=%s page=%d status=%d attempt=1", day, page, resp.status_code)
        resp.raise_for_status()
        payload = resp.json()
        if not payload.get("items"):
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
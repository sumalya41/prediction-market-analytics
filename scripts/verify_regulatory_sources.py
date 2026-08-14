from __future__ import annotations

import csv
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import requests

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

DEFAULT_SOURCE_CSV = Path("data/meta/regulatory_sources.csv")
DEFAULT_OUTPUT_CSV = Path("data/outputs/regulatory/source_verification.csv")


def _sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def verify_sources(csv_path: str | Path = DEFAULT_SOURCE_CSV, output_path: str | Path = DEFAULT_OUTPUT_CSV) -> list[dict[str, str]]:
    source_file = Path(csv_path)
    if not source_file.exists():
        raise FileNotFoundError(f"Source registry not found: {source_file}")

    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    rows: list[dict[str, str]] = []
    with source_file.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for record in reader:
            platform = (record.get("platform") or "").strip().lower()
            source_name = (record.get("source_name") or "").strip()
            source_url = (record.get("source_url") or "").strip()
            official_domain = (record.get("official_domain") or "").strip()
            if not platform:
                continue

            if not source_url:
                rows.append({
                    "platform": platform,
                    "source": source_name,
                    "http_status": "",
                    "final_url": "",
                    "content_type": "",
                    "content_length": "",
                    "sha256": "",
                    "domain_match": "",
                    "retrieved_at": "",
                    "error": "missing source_url",
                })
                continue

            try:
                response = requests.get(source_url, timeout=20, allow_redirects=True)
                final_url = response.url
                content_type = response.headers.get("Content-Type", "")
                content_length = str(len(response.content))
                digest = _sha256_bytes(response.content)
                domain_match = "yes" if official_domain and official_domain in final_url else "no"
                retrieved_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                error = ""
                status_code = str(response.status_code)
            except Exception as exc:  # pragma: no cover - network failures should be logged
                status_code = ""
                final_url = ""
                content_type = ""
                content_length = ""
                digest = ""
                domain_match = ""
                retrieved_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                error = str(exc)

            row = {
                "platform": platform,
                "source": source_name,
                "http_status": status_code,
                "final_url": final_url,
                "content_type": content_type,
                "content_length": content_length,
                "sha256": digest,
                "domain_match": domain_match,
                "retrieved_at": retrieved_at,
                "error": error,
            }
            rows.append(row)

    with output_file.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "platform",
                "source",
                "http_status",
                "final_url",
                "content_type",
                "content_length",
                "sha256",
                "domain_match",
                "retrieved_at",
                "error",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)

    return rows


def main() -> None:
    rows = verify_sources()
    print(f"Verified {len(rows)} source records")
    print(f"Output: {DEFAULT_OUTPUT_CSV}")


if __name__ == "__main__":
    main()

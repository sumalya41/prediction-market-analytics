from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import requests


def fetch_source_snapshot(url: str, out_dir: str | Path) -> dict[str, str]:
    """Fetch a source URL and save a reproducible snapshot for later review."""
    response = requests.get(url, timeout=20, allow_redirects=True)
    response.raise_for_status()

    destination = Path(out_dir)
    destination.mkdir(parents=True, exist_ok=True)
    file_name = hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]
    snapshot_path = destination / f"{file_name}.html"
    snapshot_path.write_bytes(response.content)

    payload = {
        "url": url,
        "final_url": response.url,
        "status_code": str(response.status_code),
        "content_type": response.headers.get("Content-Type", ""),
        "content_length": str(len(response.content)),
        "sha256": hashlib.sha256(response.content).hexdigest(),
        "retrieved_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "snapshot_path": str(snapshot_path),
    }
    return payload

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class SourceRecord:
    platform: str
    source_type: str
    source_name: str
    source_url: str
    official_domain: str
    priority: int
    verification_status: str
    notes: str


def load_regulatory_sources(csv_path: str | Path) -> list[SourceRecord]:
    """Load the source registry and validate the required columns and platform values."""

    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"Source registry not found: {path}")

    required = {
        "platform",
        "source_type",
        "source_name",
        "source_url",
        "official_domain",
        "priority",
        "verification_status",
        "notes",
    }

    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError(f"CSV is missing a header row: {path}")
        missing = required - set(reader.fieldnames)
        if missing:
            raise ValueError(f"CSV is missing required columns: {sorted(missing)}")

        rows: list[SourceRecord] = []
        for row in reader:
            platform = (row.get("platform") or "").strip().lower()
            if not platform:
                continue
            if platform not in {"polymarket", "kalshi", "predict_fun", "limitless"}:
                raise ValueError(f"Unsupported platform in registry: {platform!r}")

            source_url = (row.get("source_url") or "").strip()
            if source_url and not source_url.startswith(("http://", "https://")):
                raise ValueError(f"Invalid source_url for {platform}: {source_url!r}")

            rows.append(
                SourceRecord(
                    platform=platform,
                    source_type=(row.get("source_type") or "").strip(),
                    source_name=(row.get("source_name") or "").strip(),
                    source_url=source_url,
                    official_domain=(row.get("official_domain") or "").strip(),
                    priority=int((row.get("priority") or "0").strip()),
                    verification_status=(row.get("verification_status") or "").strip(),
                    notes=(row.get("notes") or "").strip(),
                )
            )

    return rows

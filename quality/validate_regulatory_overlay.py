from __future__ import annotations

import csv
from pathlib import Path

from regulatory.models import ACCESS_STATUSES, CONFIDENCE_LEVELS, PLATFORMS, RESTRICTION_BASES, VERIFICATION_STATUSES

REQUIRED_COLUMNS = [
    "country_code",
    "country_name",
    "platform",
    "access_status",
    "restriction_basis",
    "verification_status",
    "confidence",
    "source_url",
    "source_type",
    "evidence_text",
    "verified_at",
    "verified_by",
    "notes",
]


def validate_regulatory_overlay(csv_path: str | Path) -> list[dict[str, str]]:
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"Overlay file not found: {path}")

    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError(f"CSV is missing a header row: {path}")

        missing = [column for column in REQUIRED_COLUMNS if column not in reader.fieldnames]
        if missing:
            raise ValueError(f"Overlay CSV is missing required columns: {missing}")

        rows: list[dict[str, str]] = []
        seen: set[tuple[str, str]] = set()
        for row in reader:
            platform = (row.get("platform") or "").strip().lower()
            country_code = (row.get("country_code") or "").strip()
            pair = (country_code, platform)
            if pair in seen:
                raise ValueError(f"Duplicate country/platform pair in overlay: {pair}")
            seen.add(pair)

            if platform not in PLATFORMS:
                raise ValueError(f"Invalid platform: {platform!r}")
            if (row.get("access_status") or "").strip() not in ACCESS_STATUSES:
                raise ValueError(f"Invalid access_status: {row.get('access_status')!r}")
            if (row.get("restriction_basis") or "").strip() not in RESTRICTION_BASES:
                raise ValueError(f"Invalid restriction_basis: {row.get('restriction_basis')!r}")
            if (row.get("verification_status") or "").strip() not in VERIFICATION_STATUSES:
                raise ValueError(f"Invalid verification_status: {row.get('verification_status')!r}")
            if (row.get("confidence") or "").strip() not in CONFIDENCE_LEVELS:
                raise ValueError(f"Invalid confidence: {row.get('confidence')!r}")

            if (row.get("verification_status") or "").strip() == "verified":
                if not (row.get("source_url") or "").strip():
                    raise ValueError(f"Verified row requires source_url: {pair}")
                if not (row.get("source_type") or "").strip():
                    raise ValueError(f"Verified row requires source_type: {pair}")
                if not (row.get("evidence_text") or "").strip():
                    raise ValueError(f"Verified row requires evidence_text: {pair}")
                if not (row.get("verified_at") or "").strip():
                    raise ValueError(f"Verified row requires verified_at: {pair}")
                if not (row.get("verified_by") or "").strip():
                    raise ValueError(f"Verified row requires verified_by: {pair}")

            if (row.get("access_status") or "").strip() == "needs_verification":
                raise ValueError("access_status must not be 'needs_verification'; use verification_status instead")

            rows.append({key: value or "" for key, value in row.items()})

    return rows

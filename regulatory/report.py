from __future__ import annotations

import csv
from pathlib import Path


def summarize_verification_report(csv_path: str | Path) -> dict[str, int]:
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"Verification report not found: {path}")

    counts = {"total": 0, "verified": 0, "needs_verification": 0, "errors": 0}
    with path.open("r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            counts["total"] += 1
            if (row.get("error") or "").strip():
                counts["errors"] += 1
            if (row.get("http_status") or "").strip() == "200":
                counts["verified"] += 1
            else:
                counts["needs_verification"] += 1
    return counts

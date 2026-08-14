from __future__ import annotations

from dataclasses import dataclass

REGULATORY_STATUSES = ["allowed", "restricted", "blocked", "unclear", "unknown"]


@dataclass
class RegulatoryStatus:
    platform: str
    country_code: str
    website_access: str
    trading_access: str
    funding_access: str
    withdrawal_access: str
    status: str
    regulatory_score: float
    source: str
    source_date: str
    evidence_level: str = "synthetic"
    confidence: float = 0.0
    notes: str = "Synthetic placeholder. Not legal advice."

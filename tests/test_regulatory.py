from __future__ import annotations

from pathlib import Path

from regulatory.models import ACCESS_STATUSES, VERIFICATION_STATUSES
from regulatory.verifier import validate_overlay_row


def test_valid_verified_row_passes() -> None:
    row = {
        "country_code": "IN",
        "country_name": "India",
        "platform": "polymarket",
        "access_status": "blocked",
        "restriction_basis": "legal",
        "verification_status": "verified",
        "confidence": "high",
        "source_url": "https://polymarket.com/terms",
        "source_type": "policy",
        "evidence_text": "The platform restricts access in this jurisdiction.",
        "verified_at": "2026-08-12T00:00:00Z",
        "verified_by": "analyst",
        "notes": "Reviewed",
    }
    validate_overlay_row(row)


def test_unverified_row_passes() -> None:
    row = {
        "country_code": "US",
        "country_name": "United States",
        "platform": "kalshi",
        "access_status": "unknown",
        "restriction_basis": "unknown",
        "verification_status": "needs_verification",
        "confidence": "low",
        "source_url": "",
        "source_type": "",
        "evidence_text": "",
        "verified_at": "",
        "verified_by": "",
        "notes": "Pending",
    }
    validate_overlay_row(row)


def test_invalid_access_status_fails() -> None:
    row = {
        "country_code": "US",
        "country_name": "United States",
        "platform": "polymarket",
        "access_status": "needs_verification",
        "restriction_basis": "unknown",
        "verification_status": "needs_verification",
        "confidence": "low",
        "source_url": "",
        "source_type": "",
        "evidence_text": "",
        "verified_at": "",
        "verified_by": "",
        "notes": "Invalid state",
    }
    try:
        validate_overlay_row(row)
    except ValueError:
        return
    raise AssertionError("Expected ValueError for invalid access_status")


def test_missing_evidence_for_verified_row_fails() -> None:
    row = {
        "country_code": "GB",
        "country_name": "United Kingdom",
        "platform": "limitless",
        "access_status": "restricted",
        "restriction_basis": "geo_policy",
        "verification_status": "verified",
        "confidence": "medium",
        "source_url": "https://example.com",
        "source_type": "official",
        "evidence_text": "",
        "verified_at": "2026-08-12T00:00:00Z",
        "verified_by": "analyst",
        "notes": "",
    }
    try:
        validate_overlay_row(row)
    except ValueError:
        return
    raise AssertionError("Expected ValueError for missing evidence_text")


def test_invalid_platform_fails() -> None:
    row = {
        "country_code": "DE",
        "country_name": "Germany",
        "platform": "something_else",
        "access_status": "available",
        "restriction_basis": "legal",
        "verification_status": "verified",
        "confidence": "medium",
        "source_url": "https://example.com",
        "source_type": "official",
        "evidence_text": "Platform is available.",
        "verified_at": "2026-08-12T00:00:00Z",
        "verified_by": "analyst",
    }
    try:
        validate_overlay_row(row)
    except ValueError:
        return
    raise AssertionError("Expected ValueError for invalid platform")

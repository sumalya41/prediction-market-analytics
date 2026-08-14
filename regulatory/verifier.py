from __future__ import annotations

from typing import Any

from regulatory.models import ACCESS_STATUSES, CONFIDENCE_LEVELS, PLATFORMS, RESTRICTION_BASES, VERIFICATION_STATUSES


def _normalize(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def validate_overlay_row(row: dict[str, Any]) -> None:
    """Validate a regulatory overlay record according to the project source model."""

    platform = _normalize(row.get("platform"))
    access_status = _normalize(row.get("access_status"))
    restriction_basis = _normalize(row.get("restriction_basis"))
    verification_status = _normalize(row.get("verification_status"))
    confidence = _normalize(row.get("confidence"))
    source_url = _normalize(row.get("source_url"))
    source_type = _normalize(row.get("source_type"))
    evidence_text = _normalize(row.get("evidence_text"))
    verified_at = _normalize(row.get("verified_at"))
    verified_by = _normalize(row.get("verified_by"))

    if platform not in PLATFORMS:
        raise ValueError(f"Invalid platform: {platform!r}")

    if access_status not in ACCESS_STATUSES:
        raise ValueError(f"Invalid access_status: {access_status!r}")

    if restriction_basis not in RESTRICTION_BASES:
        raise ValueError(f"Invalid restriction_basis: {restriction_basis!r}")

    if verification_status not in VERIFICATION_STATUSES:
        raise ValueError(f"Invalid verification_status: {verification_status!r}")

    if confidence not in CONFIDENCE_LEVELS:
        raise ValueError(f"Invalid confidence: {confidence!r}")

    if verification_status == "verified":
        if not source_url:
            raise ValueError("Verified rows require a source_url")
        if not source_type:
            raise ValueError("Verified rows require a source_type")
        if not evidence_text:
            raise ValueError("Verified rows require evidence_text")
        if not verified_at:
            raise ValueError("Verified rows require verified_at")
        if not verified_by:
            raise ValueError("Verified rows require verified_by")

    if access_status == "needs_verification":
        raise ValueError("access_status must not be 'needs_verification'; use verification_status instead")

    if verification_status == "needs_verification" and access_status != "unknown":
        # unverified rows may keep a provisional state, but unknown is the preferred default.
        pass

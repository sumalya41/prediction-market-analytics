"""Normalize sample events and apply taxonomy rules in DuckDB."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class TaxonomyRule:
    rule_id: str
    platform: str
    field: str
    match_type: str
    pattern: str
    category: str | None
    region: str | None
    priority: int
    notes: str
    source_id: str


_FIELD_ORDER = {"tags": 3, "market_title": 2, "description": 1}


def normalize_raw_events(con) -> None:
    """Split pipe-delimited tags from raw.events into stg.events_normalized."""

    con.execute("DELETE FROM stg.events_normalized")
    con.execute(
        """
        INSERT INTO stg.events_normalized
        SELECT
            event_id,
            platform,
            chain,
            market_id,
            market_title,
            description,
            CASE
                WHEN tags IS NULL OR trim(tags) = '' THEN []::VARCHAR[]
                ELSE string_split(tags, '|')
            END AS tags,
            event_ts,
            amount_usd,
            source_id
        FROM raw.events
        """
    )


def _normalize_text(value: str | None) -> str:
    return (value or "").strip().lower()


def _tag_values(tags: Iterable[str] | None) -> list[str]:
    return [_normalize_text(tag) for tag in (tags or []) if _normalize_text(tag)]


def _match_value(value: str, pattern: str, match_type: str) -> bool:
    normalized_value = _normalize_text(value)
    normalized_pattern = _normalize_text(pattern)
    if not normalized_pattern:
        return False
    if match_type == "exact":
        return normalized_value == normalized_pattern
    if match_type == "contains":
        return normalized_pattern in normalized_value
    if match_type == "regex":
        return re.search(pattern, value or "", flags=re.IGNORECASE) is not None
    raise ValueError(f"Unsupported match_type: {match_type}")


def _tag_match(tags: list[str], pattern: str, match_type: str) -> bool:
    if not tags:
        return False
    if match_type == "exact":
        return any(tag == _normalize_text(pattern) for tag in tags)
    if match_type == "contains":
        normalized_pattern = _normalize_text(pattern)
        return any(normalized_pattern in tag for tag in tags)
    if match_type == "regex":
        compiled = re.compile(pattern, flags=re.IGNORECASE)
        return any(compiled.search(tag) for tag in tags)
    raise ValueError(f"Unsupported match_type: {match_type}")


def _rule_matches(rule: TaxonomyRule, event: dict) -> bool:
    field_value = event.get(rule.field)
    if rule.field == "tags":
        return _tag_match(field_value or [], rule.pattern, rule.match_type)
    return _match_value(str(field_value or ""), rule.pattern, rule.match_type)


def _candidate_priority(rule: TaxonomyRule) -> tuple[int, int, str]:
    return (rule.priority, _FIELD_ORDER.get(rule.field, 0), rule.rule_id)


def apply_taxonomy(con) -> None:
    """Label normalized events using taxonomy.category_map rules.

    Category and region are matched independently. Tag rules are evaluated
    before title rules, which are evaluated before description rules. Higher
    priority wins within each dimension.
    """

    con.execute("DELETE FROM marts.events_labeled")

    events = con.execute(
        """
        SELECT
            event_id,
            platform,
            chain,
            market_id,
            market_title,
            description,
            tags,
            event_ts,
            amount_usd,
            source_id
        FROM stg.events_normalized
        ORDER BY event_id
        """
    ).fetchall()

    columns = [
        "event_id",
        "platform",
        "chain",
        "market_id",
        "market_title",
        "description",
        "tags",
        "event_ts",
        "amount_usd",
        "source_id",
    ]
    event_dicts = [dict(zip(columns, row)) for row in events]

    rules = con.execute(
        """
        SELECT
            rule_id,
            platform,
            field,
            match_type,
            pattern,
            category,
            region,
            priority,
            notes,
            source_id
        FROM taxonomy.category_map
        ORDER BY platform, priority DESC, rule_id
        """
    ).fetchall()
    taxonomy_rules = [TaxonomyRule(*row) for row in rules]

    labeled_rows = []
    for event in event_dicts:
        category_match: TaxonomyRule | None = None
        region_match: TaxonomyRule | None = None
        event_platform = _normalize_text(event["platform"])
        platform_rules = [
            rule
            for rule in taxonomy_rules
            if _normalize_text(rule.platform) in {"", event_platform}
        ]

        for field_name in ("tags", "market_title", "description"):
            field_rules = [rule for rule in platform_rules if rule.field == field_name]
            for rule in field_rules:
                if category_match is None and rule.category and _rule_matches(rule, event):
                    category_match = rule
                if region_match is None and rule.region and _rule_matches(rule, event):
                    region_match = rule
            if category_match and region_match:
                break

        if category_match:
            category_rule_id = category_match.rule_id
            category_value = category_match.category or "other"
        else:
            category_rule_id = None
            category_value = "other"

        if region_match:
            region_rule_id = region_match.rule_id
            region_value = region_match.region or "global"
        else:
            region_rule_id = None
            region_value = "global"

        labeled_rows.append(
            (
                event["event_id"],
                event["platform"],
                event["chain"],
                event["market_id"],
                event["market_title"],
                event["description"],
                event["tags"],
                event["event_ts"],
                event["amount_usd"],
                category_value,
                region_value,
                category_rule_id,
                region_rule_id,
                event["source_id"],
            )
        )

    con.executemany(
        """
        INSERT INTO marts.events_labeled (
            event_id,
            platform,
            chain,
            market_id,
            market_title,
            description,
            tags,
            event_ts,
            amount_usd,
            category,
            region,
            category_rule_id,
            region_rule_id,
            source_id
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        labeled_rows,
    )

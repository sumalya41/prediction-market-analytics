"""Kalshi-specific universe discovery and classification integration."""

from __future__ import annotations

import json
from typing import Any

KEYWORD_RULES: list[tuple[str, tuple[str, str, str]]] = [
    ("fifa world cup", ("Sports", "Football", "FIFA World Cup")),
    ("world cup", ("Sports", "Football", "FIFA World Cup")),
    ("super bowl", ("Sports", "Football", "Super Bowl")),
    ("nba", ("Sports", "Basketball", "NBA")),
    ("nfl", ("Sports", "Football", "NFL")),
    ("bitcoin", ("Crypto", "Bitcoin", "BTC Price")),
    ("btc", ("Crypto", "Bitcoin", "BTC Price")),
    ("ethereum", ("Crypto", "Ethereum", "ETH Price")),
    ("eth", ("Crypto", "Ethereum", "ETH Price")),
    ("solana", ("Crypto", "Solana", "SOL Price")),
    ("presidential election", ("Politics", "Elections", "Presidential Election")),
    ("election", ("Politics", "Elections", "Election")),
    ("fed", ("Economics", "Monetary Policy", "Federal Reserve")),
    ("interest rate", ("Economics", "Monetary Policy", "Interest Rates")),
    ("hurricane", ("Climate and Weather", "Storms", "Hurricane")),
    ("temperature", ("Climate and Weather", "Temperature", "Temperature")),
    ("mention", ("Entertainment", "Mentions", "Public Mentions")),
]


def _split_tags(raw_tags: Any) -> list[str]:
    if raw_tags is None:
        return []
    if isinstance(raw_tags, str):
        return [tag.strip().lower() for tag in raw_tags.split("|") if tag.strip()]
    if isinstance(raw_tags, list):
        values: list[str] = []
        for item in raw_tags:
            if isinstance(item, str):
                values.append(item.strip().lower())
            elif isinstance(item, dict):
                name = item.get("name") or item.get("label") or item.get("slug")
                if isinstance(name, str) and name.strip():
                    values.append(name.strip().lower())
        return values
    if isinstance(raw_tags, dict):
        name = raw_tags.get("name") or raw_tags.get("label") or raw_tags.get("slug")
        if isinstance(name, str) and name.strip():
            return [name.strip().lower()]
    return []


def _keyword_match(text: str) -> tuple[str, str, str] | None:
    haystack = (text or "").lower()
    for keyword, (segment, subsegment, topic) in KEYWORD_RULES:
        if keyword in haystack:
            return segment, subsegment, topic
    return None


def _tag_hierarchy_for_events(events: list[Any]) -> dict[str, tuple[str, str]]:
    hierarchy: dict[str, tuple[str, str]] = {}
    for event in events:
        for tag in _split_tags(event.tags):
            if tag in hierarchy:
                continue
            match = _keyword_match(tag)
            if match:
                segment, subsegment, _ = match
                hierarchy[tag] = (segment, subsegment)
            elif tag == "crypto":
                hierarchy[tag] = ("Crypto", "Digital Assets")
            elif tag == "politics":
                hierarchy[tag] = ("Politics", "General")
            elif tag == "sports":
                hierarchy[tag] = ("Sports", "General")
            else:
                hierarchy[tag] = ("Unknown", "General")
    return hierarchy


def sync_kalshi_universe_and_classification(con, rows: list[Any], *, replace_platform: bool = False) -> tuple[int, int]:
    """Create a minimal Kalshi market universe and classification record set."""
    if not rows:
        return 0, 0

    market_ids = [row.market_id for row in rows if getattr(row, "market_id", None)]
    if replace_platform:
        if market_ids:
            placeholders = ", ".join(["?"] * len(market_ids))
            con.execute(
                f"DELETE FROM raw.market_universe WHERE market_ticker IN ({placeholders})",
                market_ids,
            )
            con.execute(
                f"DELETE FROM taxonomy.market_classification WHERE market_ticker IN ({placeholders})",
                market_ids,
            )

    universe_rows: list[tuple[Any, ...]] = []
    for row in rows:
        market_ticker = getattr(row, "market_id", None) or ""
        title = getattr(row, "market_title", "") or ""
        tags = _split_tags(getattr(row, "tags", None))
        event_title = title
        series_title = title
        category = "Unknown"
        keyword_hit = _keyword_match(f"{title} {event_title} {series_title} {','.join(tags)}")
        if keyword_hit:
            category = keyword_hit[0]
        elif tags:
            category = tags[0].title() if tags[0] != "crypto" else "Crypto"

        universe_rows.append(
            (
                market_ticker,
                market_ticker,
                market_ticker,
                title,
                event_title,
                series_title,
                "open",
                category,
                json.dumps(tags),
                0.0,
                0.0,
                None,
                None,
                None,
                None,
            )
        )

    if universe_rows:
        con.executemany(
            """
            INSERT INTO raw.market_universe (
                market_ticker, event_ticker, series_ticker,
                market_title, event_title, series_title,
                market_status, kalshi_category, tags,
                contract_volume, open_interest,
                open_time, close_time, discovered_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT (market_ticker) DO UPDATE SET
                event_ticker = EXCLUDED.event_ticker,
                series_ticker = EXCLUDED.series_ticker,
                market_title = EXCLUDED.market_title,
                event_title = EXCLUDED.event_title,
                series_title = EXCLUDED.series_title,
                market_status = EXCLUDED.market_status,
                kalshi_category = EXCLUDED.kalshi_category,
                tags = EXCLUDED.tags,
                contract_volume = EXCLUDED.contract_volume,
                open_interest = EXCLUDED.open_interest,
                open_time = EXCLUDED.open_time,
                close_time = EXCLUDED.close_time,
                updated_at = EXCLUDED.updated_at
            """,
            universe_rows,
        )

    tag_hierarchy = _tag_hierarchy_for_events(rows)
    classified_rows: list[tuple[Any, ...]] = []
    for row in rows:
        market_ticker = getattr(row, "market_id", None) or ""
        title = getattr(row, "market_title", "") or ""
        tags = _split_tags(getattr(row, "tags", None))
        haystack = " ".join(filter(None, [title, getattr(row, "description", None)]))
        keyword_result = _keyword_match(haystack)
        if keyword_result:
            primary_segment, secondary_segment, topic = keyword_result
            method = "keyword_rule"
            confidence = 0.6
        elif tags:
            primary_segment, secondary_segment = tag_hierarchy.get(tags[0], ("Unknown", "General"))
            topic = None
            method = "tag_hierarchy"
            confidence = 0.85
        else:
            primary_segment, secondary_segment, topic = ("Unknown", None, None)
            method = "fallback"
            confidence = 0.0

        classified_rows.append(
            (
                market_ticker,
                primary_segment,
                secondary_segment,
                topic,
                json.dumps([]),
                json.dumps(tags),
                None,
                None,
                None,
                method,
                confidence,
                None,
                "kalshi-taxonomy-v1",
            )
        )

    if classified_rows:
        con.executemany(
            """
            INSERT INTO taxonomy.market_classification (
                market_ticker, primary_segment, secondary_segment, topic,
                entities, tags, country, region, geographic_scope,
                classification_method, classification_confidence,
                classified_at, classifier_version
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT (market_ticker) DO UPDATE SET
                primary_segment = EXCLUDED.primary_segment,
                secondary_segment = EXCLUDED.secondary_segment,
                topic = EXCLUDED.topic,
                entities = EXCLUDED.entities,
                tags = EXCLUDED.tags,
                classification_method = EXCLUDED.classification_method,
                classification_confidence = EXCLUDED.classification_confidence,
                classifier_version = EXCLUDED.classifier_version
            """,
            classified_rows,
        )

    return len(universe_rows), len(classified_rows)

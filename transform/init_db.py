"""DuckDB initialization helpers for the local sample-data pipeline."""

from __future__ import annotations

import os
from pathlib import Path


DEFAULT_DUCKDB_PATH = Path("data/duckdb/prediction_markets.duckdb")


def get_duckdb_path() -> Path:
    """Return the canonical DuckDB path from DUCKDB_PATH or the default."""

    raw_path = os.getenv("DUCKDB_PATH", str(DEFAULT_DUCKDB_PATH))
    return Path(raw_path)


def connect(db_path: Path | None = None):
    """Open a DuckDB connection, creating parent directories as needed."""

    import duckdb

    resolved_path = db_path or get_duckdb_path()
    resolved_path.parent.mkdir(parents=True, exist_ok=True)
    return duckdb.connect(str(resolved_path))


def init_db(db_path: Path | None = None) -> Path:
    """Create schemas and tables required by the local pipeline.

    The operation is idempotent; running it multiple times is safe.
    """

    resolved_path = db_path or get_duckdb_path()
    with connect(resolved_path) as con:
        con.execute("CREATE SCHEMA IF NOT EXISTS meta")
        con.execute("CREATE SCHEMA IF NOT EXISTS taxonomy")
        con.execute("CREATE SCHEMA IF NOT EXISTS raw")
        con.execute("CREATE SCHEMA IF NOT EXISTS stg")
        con.execute("CREATE SCHEMA IF NOT EXISTS marts")

        con.execute(
            """
            CREATE TABLE IF NOT EXISTS meta.regulatory_overlay (
                country_code VARCHAR,
                country_name VARCHAR,
                platform VARCHAR,
                access_status VARCHAR,
                restriction_basis VARCHAR,
                verification_status VARCHAR,
                confidence VARCHAR,
                source_url VARCHAR,
                source_type VARCHAR,
                evidence_text VARCHAR,
                verified_at TIMESTAMP,
                verified_by VARCHAR,
                notes VARCHAR,
                loaded_at TIMESTAMP DEFAULT current_timestamp
            )
            """
        )  
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS meta.sources (
                source_id VARCHAR PRIMARY KEY,
                platform VARCHAR,
                name VARCHAR,
                url VARCHAR,
                access_date DATE,
                purpose VARCHAR,
                tos_url VARCHAR,
                legal_notes VARCHAR,
                status VARCHAR,
                created_at TIMESTAMP DEFAULT current_timestamp
            )
            """
        )

        con.execute(
            """
            CREATE TABLE IF NOT EXISTS taxonomy.category_map (
                rule_id VARCHAR PRIMARY KEY,
                platform VARCHAR,
                field VARCHAR,
                match_type VARCHAR,
                pattern VARCHAR,
                category VARCHAR,
                region VARCHAR,
                priority INTEGER,
                notes VARCHAR,
                source_id VARCHAR
            )
            """
        )

        con.execute(
            """
            CREATE TABLE IF NOT EXISTS raw.events (
                event_id VARCHAR PRIMARY KEY,
                platform VARCHAR,
                chain VARCHAR,
                market_id VARCHAR,
                market_title VARCHAR,
                description VARCHAR,
                tags VARCHAR,
                event_ts TIMESTAMP,
                amount_usd DOUBLE,
                source_id VARCHAR,
                raw_json VARCHAR,
                ingested_at TIMESTAMP DEFAULT current_timestamp
            )
            """
        )

        con.execute(
            """
            CREATE TABLE IF NOT EXISTS raw.market_universe (
                market_ticker VARCHAR PRIMARY KEY,
                event_ticker VARCHAR,
                series_ticker VARCHAR,
                market_title VARCHAR,
                event_title VARCHAR,
                series_title VARCHAR,
                market_status VARCHAR,
                kalshi_category VARCHAR,
                tags VARCHAR,
                contract_volume DOUBLE,
                open_interest DOUBLE,
                open_time TIMESTAMP,
                close_time TIMESTAMP,
                discovered_at TIMESTAMP,
                updated_at TIMESTAMP
            )
            """
        )

        con.execute(
            """
            CREATE TABLE IF NOT EXISTS taxonomy.tag_hierarchy (
                tag VARCHAR PRIMARY KEY,
                segment VARCHAR,
                subsegment VARCHAR,
                fetched_at TIMESTAMP DEFAULT current_timestamp
            )
            """
        )

        con.execute(
            """
            CREATE TABLE IF NOT EXISTS taxonomy.market_classification (
                market_ticker VARCHAR PRIMARY KEY,
                primary_segment VARCHAR,
                secondary_segment VARCHAR,
                topic VARCHAR,
                entities VARCHAR,
                tags VARCHAR,
                country VARCHAR,
                region VARCHAR,
                geographic_scope VARCHAR,
                classification_method VARCHAR,
                classification_confidence DOUBLE,
                classified_at TIMESTAMP,
                classifier_version VARCHAR
            )
            """
        )

        con.execute(
            """
            CREATE TABLE IF NOT EXISTS marts.category_demand (
                category VARCHAR,
                market_count BIGINT,
                total_volume DOUBLE,
                created_at TIMESTAMP DEFAULT current_timestamp
            )
            """
        )

        con.execute(
            """
            CREATE TABLE IF NOT EXISTS stg.events_normalized (
                event_id VARCHAR,
                platform VARCHAR,
                chain VARCHAR,
                market_id VARCHAR,
                market_title VARCHAR,
                description VARCHAR,
                tags VARCHAR[],
                event_ts TIMESTAMP,
                amount_usd DOUBLE,
                source_id VARCHAR
            )
            """
        )

        con.execute(
            """
            CREATE TABLE IF NOT EXISTS marts.events_labeled (
                event_id VARCHAR,
                platform VARCHAR,
                chain VARCHAR,
                market_id VARCHAR,
                market_title VARCHAR,
                description VARCHAR,
                tags VARCHAR[],
                event_ts TIMESTAMP,
                amount_usd DOUBLE,
                category VARCHAR,
                region VARCHAR,
                category_rule_id VARCHAR,
                region_rule_id VARCHAR,
                source_id VARCHAR
            )
            """
        )

    return resolved_path

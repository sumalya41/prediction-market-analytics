# Architecture Overview

This repository is a local analytics project for prediction-market data. It is organized as a lightweight data pipeline with a DuckDB warehouse, stage-based API ingestion, normalization, taxonomy labeling, and export tools for downstream analysis.

## 1. Project goal

The project aims to aggregate structured market-event data from multiple prediction-market platforms, normalize it into a common schema, label it by category and region, and export both raw datasets and derived analytics tables for local analysis.

The current codebase is intentionally local-first and script-driven, with most work happening in Python and DuckDB rather than in a full production service architecture.

---

## 2. High-level architecture

The system is composed of five main layers:

1. Source adapters
   - Platform-specific ingestion modules under `ingest/`
   - Each adapter fetches data from a public API endpoint and maps it to a common `RawEvent` shape

2. Shared ingestion utilities
   - `ingest/base.py` handles common HTTP fetches, timestamp conversion, tag normalization, JSON serialization, and Parquet export
   - `ingest/settings.py` centralizes environment and `.env` configuration

3. Local warehouse
   - `transform/init_db.py` creates the DuckDB schema and tables
   - DuckDB stores raw, staging, taxonomy, and marts data locally under `data/duckdb/`

4. Transform and labeling pipeline
   - `transform/normalize_events.py` converts raw rows into `stg.events_normalized`
   - `transform/load_taxonomy.py` loads taxonomy rules from CSV
   - Taxonomy rules are applied to create `marts.events_labeled`

5. Analysis and export scripts
   - `scripts/` contains one-off runners for ingestion, exports, and summary generation
   - `tests/` validates the smoke path and stagewise ingest workflow

---

## 3. Repository structure

### Core folders

- `ingest/`
  - API-specific adapters for Polymarket, Kalshi, Predict.fun, and Limitless
  - Shared base helpers and settings

- `transform/`
  - Database schema creation
  - Event normalization
  - Taxonomy loading and category labeling

- `scripts/`
  - Runnable pipeline entry points
  - Example: `ingest_api_stagewise.py`, `build_onchain_participation_report.py`, `collect_google_trends.py`

- `data/`
  - `duckdb/` holds the local DuckDB database
  - `raw/`, `processed/`, `sample/`, `taxonomy/`, `outputs/` contain source data and exports

- `analyze/`
  - SQL and analysis artifacts, including metrics and reporting patterns

- `docs/`
  - Source verification notes, assumptions, and project TODOs

- `tests/`
  - Smoke tests and pipeline validation tests

---

## 4. Implemented data flow

### A. Database initialization

`transform/init_db.py` creates the base schema:

- `meta.sources`
- `taxonomy.category_map`
- `raw.events`
- `stg.events_normalized`
- `marts.events_labeled`

This makes the database idempotent and safe to run repeatedly.

### B. Source ingestion

The project defines a common `RawEvent` structure in `ingest/base.py`:

- `event_id`
- `platform`
- `chain`
- `market_id`
- `market_title`
- `description`
- `tags`
- `event_ts`
- `amount_usd`
- `source_id`
- `raw_json`

Each platform adapter maps API responses into this structure:

- `ingest/polymarket.py`
- `ingest/kalshi.py`
- `ingest/predictfun.py`
- `ingest/limitless.py`

These adapters normalize timestamps, flatten nested payloads, convert tags to a consistent form, and emit a deterministic `event_id`.

### C. Stagewise ingestion runner

`scripts/ingest_api_stagewise.py` is the main orchestration script. It supports:

- stage selection: `polymarket`, `kalshi`, `predict_fun`, `limitless`, or `all`
- optional replacement of prior platform rows
- optional Parquet export
- optional on-chain snapshot collection

The ingestion flow is:

1. call platform fetcher
2. insert events into `raw.events`
3. optionally export raw events to Parquet
4. optionally collect supplemental API snapshots
5. write export summary report

### D. Normalization and labeling

`transform/normalize_events.py` takes rows from `raw.events` and copies them into `stg.events_normalized`, splitting the tag string into an array and preserving market metadata.

`transform/load_taxonomy.py` loads taxonomy CSV rules into `taxonomy.category_map`.

`apply_taxonomy()` then evaluates rules per event to assign:

- `category`
- `region`
- `category_rule_id`
- `region_rule_id`

This produces the labeled mart table `marts.events_labeled`.

### E. Parquet exports and reporting

The ingest script writes export files to:

- `data/outputs/parquet`

Each run produces timestamped dataset files and an `export_summary.md` with row counts and a Mermaid pie chart.

### E.1 Synthetic geography and opportunity engine (Phase 4/5)

The repository also includes a synthetic geographic analysis layer for Phase 4/5 validation. This engine is intentionally separate from observed production data and is designed to model the future Phase 3 replacement cleanly.

Key additions:

- `src/geography/` provides country/region models, evidence normalization, synthetic provider interfaces, and a provider factory
- `src/scoring/` computes activity, interest, participation, demand, and opportunity scores from normalized evidence
- `src/regulation/` handles synthetic accessibility and regulatory overlays without implying legal conclusions
- `src/pipelines/geography_pipeline.py` runs the synthetic geography estimation flow
- `src/pipelines/scoring_pipeline.py` runs synthetic opportunity and regulatory scoring
- `src/synthetic/fixtures.py` generates deterministic synthetic traffic, wallet, social, platform activity, participant, market, event, and regulatory evidence

All synthetic-derived outputs carry the required metadata:

- `evidence_level = synthetic`
- `data_status = synthetic | derived | estimated`
- `confidence_semantics = pipeline_confidence_only`
- `method_version`, `run_id`, and provenance metadata are attached to outputs

The architecture is intentionally provider-agnostic: the future real provider swap happens only in the provider layer and does not require changing downstream estimation, scoring, or analytics logic.

### E.2 Live market dashboard

The user-facing local dashboard now uses a direct Python path rather than the retired Next.js/API combination:

1. `dashboard.py` calls the Polymarket Gamma and Kalshi REST adapters.
2. `RawEvent` rows are normalized into observed live market records.
3. Category labels are inferred from API titles, descriptions, and tags.
4. The normalized snapshot is written to `data/outputs/parquet/live_market_events.parquet`.
5. Streamlit renders platform, category, volume, and market-level views from that snapshot.

This path deliberately does not manufacture country demand. Public event endpoints do not contain participant geography, so live records use `GLOBAL`/`Global`. Synthetic geography marts remain available for pipeline validation but are excluded from the live dashboard.

### F. On-chain participation report

`scripts/build_onchain_participation_report.py` constructs a normalized table from parquet exports:

- `marts.onchain_participation`
- columns include `wallet`, `chain`, `source`, `volume`, and timestamps

It identifies wallet and volume columns across a set of likely schema variants and normalizes them into a single report.

### G. Google Trends collection

`scripts/collect_google_trends.py` is a separate demand-proxy collection pipeline. It gathers:

- country-level interest snapshots
- over-time interest series
- normalized baseline comparison against `prediction markets`

These outputs are written to `data/outputs/csv` and can also be loaded into DuckDB via `scripts/load_google_trends_to_duckdb.py`.

---

## 5. Current status: what has been done

### Completed

- Local DuckDB schema and initialization are in place
- Shared settings and `.env` loader are implemented
- Platform adapters exist for four sources:
  - Polymarket
  - Kalshi
  - Predict.fun
  - Limitless
- Raw event ingestion follows a consistent schema
- Parquet export and summary generation are implemented
- Event normalization and taxonomy labeling are working in the sample pipeline
- A smoke test validates the sample path
- A stagewise ingestion test exists for the insert/export flow
- An on-chain participation report builder exists and is tested
- Google Trends collection tooling exists

### Example working flow

The current project is designed to support local runs like:

- `python scripts/ingest_api_stagewise.py`
- `python scripts/build_onchain_participation_report.py`
- `python scripts/collect_google_trends.py`
- `python scripts/demo_pipeline.py`

This means the basic pipeline is already in place and can be run locally from the repository root.

---

## 6. What is still left / gaps

### A. Legal and source verification

This is the biggest remaining issue.

The docs clearly note that source verification is still pending. `docs/SOURCES.md` contains many entries marked as `needs_verification`, and `docs/TODO.md` identifies these follow-ups:

- verify URLs for all sources
- verify Terms of Service URLs before live ingestion
- confirm exact Dune table names and query sources for Polymarket
- confirm exact Base subgraph or RPC details for Limitless
- confirm exact BNB Chain subgraph or RPC details for Predict.fun

This means the project is functionally implemented, but not yet legally or operationally locked down for production-grade use.

### B. Source reliability and API contract assumptions

The adapters are designed around public endpoints and common response shapes, but several endpoints rely on assumptions such as:

- response keys like `events`, `data`, `results`, `markets`, etc.
- lightweight normalization without deep schema validation
- default endpoints and query parameters that may change over time

These are appropriate for a local prototype, but they still need hardening for stable production ingestion.

### C. Production hardening

Remaining work likely includes:

- explicit retry/backoff policies
- rate-limit handling and quota safety
- API-failure alerting and partial ingestion controls
- schema validation and data-quality checks
- deduplication strategy beyond deterministic `event_id`
- incremental ingestion instead of full refresh behavior

### D. Analysis layer expansion

The repository has a strong ingestion and transform foundation, but the downstream analytics layer is still underdeveloped compared to the ingestion side. The project currently has the building blocks for analysis, but not a mature reporting layer with curated metrics and dashboards.

### E. Source coverage completion

The current architecture suggests a staged model, but some stages are still more mature than others:

- Polymarket is the leading example with richer snapshot collection and wallet data support
- Kalshi is implemented but may require more validation against real payloads
- Predict.fun and Limitless are implemented as initial adapters, but their live API contracts and blockchain source details still require verification

---

## 7. Data model summary

### Raw layer

`raw.events`

- one row per ingested market event
- stores source payload as `raw_json`
- used as the canonical ingestion record

### Staging layer

`stg.events_normalized`

- tag array normalization
- consistent schema for downstream labeling

### Taxonomy layer

`taxonomy.category_map`

- rule-driven classification
- includes platform, field, pattern, match type, category, region, priority, and source metadata

### Marts layer

`marts.events_labeled`

- category and region labels applied to each normalized event

`marts.onchain_participation`

- combined on-chain wallet participation table built from exported parquet inputs

---

## 8. Key design decisions

### Local-first architecture

The project chooses simplicity and portability over enterprise infrastructure. This makes it easy to run and inspect locally, especially for analytics prototypes.

### Shared canonical event schema

By mapping every source to a common `RawEvent`, the platform adapters avoid source-specific logic leaking into the rest of the pipeline.

### CSV-driven taxonomy

Taxonomy rules are data-based rather than hard-coded, making classification flexible and easy to evolve without code changes.

### DuckDB as the analytical store

DuckDB is a good fit for this project because it provides SQL analytics, columnar performance, simple local storage, and compatibility with Parquet-based exports.

---

## 9. Recommended next priorities

1. Source verification and legal review
   - verify each platform API and Terms of Service
   - confirm eligibility for automated ingestion

2. Harden API ingestion
   - add robust retry logic and rate-limit control
   - validate schema drift and missing fields

3. Expand the analysis layer
   - create metrics marts, trend dashboards, and report queries

4. Standardize data quality checks
   - row counts, null fraction monitoring, schema audits, duplicate detection

5. Decide whether this remains a local research tool or becomes a production ingest pipeline

---

## 10. Bottom line

The project has already achieved a meaningful prototype milestone:

- the ingestion architecture is there,
- the local DuckDB pipeline is functioning,
- taxonomy labeling is implemented,
- export and summary tooling exists,
- and the main remaining work is verification, hardening, and broader analytics development.

In short: the project is structurally solid and operationally runnable as a local prototype, but it is not yet fully production-ready from a legal and reliability standpoint.

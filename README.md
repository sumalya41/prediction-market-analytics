# prediction-market-analytics

Local analytics project for prediction-market data pipelines.

## Current Status

The local DuckDB pipeline is implemented for sample data, and API ingestion is now wired stagewise:

- Stage 1: Polymarket
- Stage 2: Kalshi
- Stage 3: Predict.fun
- Stage 4: Limitless

Core API coverage:

- Polymarket Gamma (`https://gamma-api.polymarket.com`)
- Polymarket CLOB reads (`https://clob.polymarket.com`)
- Polymarket Data API (`https://data-api.polymarket.com`)
- Polymarket Relayer API (`https://relayer-v2.polymarket.com`)
- Polymarket Leaderboard (`https://lb-api.polymarket.com/leaderboard`)
- Kalshi REST (`https://api.elections.kalshi.com/trade-api/v2`)
- Predict.fun (docs/API as available)
- Limitless (docs/API as available)

On-chain coverage:

- Dune API (`https://api.dune.com`) via `DUNE_API_KEY` and `DUNE_QUERY_ID`
- PolygonScan / BscScan / BaseScan wallet tx list APIs (keyed by `ONCHAIN_WALLET_ADDRESS`)
- Public RPC nodes (`polygon-rpc.com`, `mainnet.base.org`, `bsc-dataseed.binance.org`) for latest block snapshots

## Planned Folder Structure

- `docs/`: assumptions and task TODOs
- `data/`: local raw/processed/sample/taxonomy/duckdb folders
- `ingest/`: future ingestion modules
- `transform/`: future transformation modules
- `analyze/`: future analysis SQL and notes
- `viz/`: future visualization notes and code
- `scripts/`: future runnable project scripts
- `tests/`: future and smoke tests

## Future Setup Instructions

Detailed setup, initialization, demo pipeline, and testing commands will be expanded in later parts.

## API Keys And Secrets

All API keys and runtime settings are centralized in one local env sheet:

- Copy `.env.example` to `.env`
- Fill your local key values in `.env`
- Keep `.env` local only (`.gitignore` already excludes it)

Ingestion modules read settings through a shared loader (`ingest/settings.py`), so keys do not need to be hardcoded in individual files.

The Graph gateway settings are also supported in the shared env pattern when a subgraph-backed adapter is used:

- `GRAPH_API_KEY`
- `PREDICTFUN_SUBGRAPH_ID`
- `LIMITLESS_SUBGRAPH_ID`
- Optional extras such as `PREDICTFUN_POSITIONS_SUBGRAPH_ID`, `PREDICTFUN_YIELD_SUBGRAPH_ID`, and `LIMITLESS_NEGRISK_SUBGRAPH_ID`

These are ID-based subgraph values; the Studio variables remain unset unless you explicitly have a Studio-hosted deployment.

## Stagewise API Ingestion

Run stage 1 only (default):

```bash
python scripts/ingest_api_stagewise.py
```

Run a specific stage:

```bash
python scripts/ingest_api_stagewise.py --stage kalshi --replace-platform
python scripts/ingest_api_stagewise.py --stage predict_fun --replace-platform
python scripts/ingest_api_stagewise.py --stage limitless --replace-platform
```

Run all sources:

```bash
python scripts/ingest_api_stagewise.py --stage all --replace-platform
```

Parquet export is enabled by default to a separate folder. Explicit example:

```bash
python scripts/ingest_api_stagewise.py --stage all --replace-platform --export-parquet
```

Disable Parquet export when needed:

```bash
python scripts/ingest_api_stagewise.py --stage all --replace-platform --no-export-parquet
```

Disable on-chain snapshots when needed:

```bash
python scripts/ingest_api_stagewise.py --stage all --replace-platform --no-include-onchain
```

Parquet output folder:

- `data/outputs/parquet`
- Each run writes timestamped Parquet files per dataset (for example raw events, Polymarket CLOB snapshots, leaderboard snapshots, Kalshi events/markets/series/trades snapshots).
- Each run also writes `export_summary.md` with dataset row counts and a Mermaid pie chart.

## Live Streamlit Dashboard

The dashboard at `dashboard.py` reads observed market events directly from the public Polymarket Gamma API and Kalshi REST API. Start it with:

```bash
python -m streamlit run dashboard.py
```

The dashboard normalizes live events into `data/outputs/parquet/live_market_events.parquet`, infers display categories from market text and tags, and keeps the last successful live snapshot when a later refresh cannot reach an API. It does not fall back to synthetic marts.

### Deploy To Streamlit Community Cloud

This repository is ready for Streamlit Cloud deployment.

Live deployed app:

- https://prediction-market-analytics-gysvbsyvscushyhwjmxaws.streamlit.app/

1. Open https://share.streamlit.io and sign in with GitHub.
2. Click New app.
3. Select repository `sumalya41/prediction-market-analytics`.
4. Select branch `main`.
5. Set Main file path to `streamlit_app.py`.
6. Click Deploy.

If you need API-backed panels (Dune or other providers), add secrets in Streamlit Cloud:

- Open App settings -> Secrets.
- Add keys such as `DUNE_API_KEY` and `DUNE_QUERY_ID` as needed.

If the in-app Deploy button shows "app code is not connected to a remote GitHub repository", redeploy from https://share.streamlit.io using the steps above. That path is the most reliable for first-time app creation.

The public event feeds do not expose participant country or region. Accordingly, live rows use `country_code=GLOBAL` and `region=Global`; country-level demand estimates remain a separate synthetic validation workflow until a geographic participant source is connected.

Optional environment variables:

- `POLYMARKET_API_URL`, `POLYMARKET_LIMIT`, `POLYMARKET_TIMEOUT_SECONDS`
- `POLYMARKET_GAMMA_BASE_URL`, `POLYMARKET_CLOB_BASE_URL`, `POLYMARKET_DATA_API_BASE_URL`, `POLYMARKET_RELAYER_BASE_URL`, `POLYMARKET_LEADERBOARD_BASE_URL`
- `POLYMARKET_WALLET`, `POLYMARKET_LEADERBOARD_TIMEFRAME`
- `KALSHI_API_URL`, `KALSHI_API_BASE_URL`, `KALSHI_LIMIT`, `KALSHI_TIMEOUT_SECONDS`
- `PREDICT_FUN_API_URL`, `PREDICT_FUN_LIMIT`, `PREDICT_FUN_TIMEOUT_SECONDS`
- `LIMITLESS_API_URL`, `LIMITLESS_LIMIT`, `LIMITLESS_TIMEOUT_SECONDS`
- `DUNE_API_KEY`, `DUNE_QUERY_ID`, `DUNE_LIMIT`, `DUNE_TIMEOUT_SECONDS`
- `ONCHAIN_WALLET_ADDRESS`, `SCANNER_LIMIT`, `SCANNER_TIMEOUT_SECONDS`
- `POLYGONSCAN_API_KEY`, `BSCSCAN_API_KEY`, `BASESCAN_API_KEY`
- `POLYGON_RPC_URL`, `BASE_RPC_URL`, `BNB_RPC_URL`, `RPC_TIMEOUT_SECONDS`

## On-chain Participation Report (DuckDB)

Build one combined table from all parquet outputs:

```bash
python scripts/build_onchain_participation_report.py
```

This creates/replaces `marts.onchain_participation` in DuckDB with normalized columns:

- `wallet`
- `chain`
- `source`
- `volume`

You can override inputs and target table:

```bash
python scripts/build_onchain_participation_report.py --parquet-glob "data/outputs/parquet/*.parquet" --table-name marts.onchain_participation
```

## Wallet-level Dataset Export

Export wallet-level datasets from:

- Polymarket Data API (`trades`, `positions`, `holders`, `activity`)
- Dune query results
- PolygonScan/BscScan/BaseScan tx lists

Run:

```bash
python scripts/export_wallet_datasets.py --wallet 0xYourWallet --limit 200
```

Outputs are written as parquet files into `data/outputs/parquet` by default.

Required or recommended configuration:

- Dune: `DUNE_API_KEY`, `DUNE_QUERY_ID`
- Scan APIs: `POLYGONSCAN_API_KEY`, `BSCSCAN_API_KEY`, `BASESCAN_API_KEY`
- Wallet: `--wallet` (or env `POLYMARKET_WALLET` / `ONCHAIN_WALLET_ADDRESS`)

## Google Trends Collector

Collect Google Trends demand proxy datasets for prediction market platforms.

- No API key required
- Country-level demand snapshot (last 12 months by default)
- Global over-time interest series (last 5 years by default)
- Country-level normalization against a baseline keyword (`prediction markets`)

Install dependencies:

```bash
pip install -r requirements.txt
```

Run with defaults:

```bash
python scripts/collect_google_trends.py
```

Makefile shortcuts:

```bash
make trends-collect
make trends-load
make trends-e2e
```

Run with custom platforms and timeframes:

```bash
python scripts/collect_google_trends.py --platform "Polymarket" --platform "Kalshi" --baseline "prediction markets" --country-timeframe "today 12-m" --timeseries-timeframe "today 5-y"
```

CSV outputs are written to `data/outputs/csv` with UTC timestamps:

- `trends_interest_by_country_<timestamp>.csv`
- `trends_interest_by_country_normalized_<timestamp>.csv`
- `trends_interest_timeseries_<timestamp>.csv`

## Phase 4 Social And Community Signals

Collect free-tier "restricted-but-interested" geography proxies for underserved-regions analysis:

- LunarCrush (global social baseline momentum, no country split on free tier)
- Google Trends (country-level search intensity for restricted-access queries)
- Reddit (qualitative geo/VPN chatter by country mentions)

Set these optional credentials in `.env`:

- `LUNARCRUSH_API_KEY`
- `REDDIT_CLIENT_ID`
- `REDDIT_CLIENT_SECRET`
- `REDDIT_USER_AGENT`

Run:

```bash
python scripts/collect_social_signals.py
```

Or with Make:

```bash
make social-signals-collect
```

Outputs:

- `data/outputs/csv/lunarcrush_social_volume.csv`
- `data/outputs/csv/trends_interest_by_country.csv`
- `data/outputs/csv/trends_restricted_interest_summary.csv`
- `data/outputs/csv/reddit_geo_vpn_chatter.csv`
- `data/outputs/csv/phase4_social_signal_summary.csv`
- `data/outputs/csv/phase4_social_signal_summary.md`
- `data/marts/underserved_regions_phase4.parquet`

The Streamlit dashboard auto-loads this dataset and renders an "Underserved Regions Signals (Phase 4)" section when files are present.

## Challenge Write-up Requirements (Underserved Regions First)

Use the following structure for any challenge submission or internal memo generated from this repo.

### 1) Put underserved-region findings first

- Lead with the underserved-country and underserved-region results, not platform-wide totals.
- Make the first table "High-interest / low-access" country-platform combinations from Phase 4 + traffic-share context.
- Keep aggregate platform activity (volume, engagement, totals) as supporting evidence after the underserved findings.

### 2) Source every number with pull date (snapshot mode)

- Every metric in the write-up must include:
	- source dataset/file,
	- pull or generation date in UTC,
	- whether it is observed, estimated, or derived.
- Treat all values in this workflow as free-tier snapshots, not guaranteed real-time/live values.
- Minimum citation format (inline or footnote):
	- `metric_name = value (source: <dataset/file>, pulled: YYYY-MM-DD UTC, status: observed|estimated|derived)`
- Keep a compact "numbers and sources" appendix in each report to ensure auditability.

### 3) State confidence per claim (required)

- Use this confidence convention consistently:
	- High confidence: on-chain or directly observed platform/API volumes.
	- Medium confidence: country/region demand inference from proxy datasets (traffic/search/wallet mixes).
	- Low confidence (directional only): social sentiment/chatter signals (LunarCrush/Reddit-style qualitative interest).
- Do not present low-confidence directional signals as hard demand estimates.
- If a conclusion combines multiple evidence tiers, label it by the weakest critical component.

### 4) Recommended report order

1. Underserved-region headline findings (centerpiece)
2. Country-platform evidence table with confidence labels
3. Supporting demand context (traffic, participation, activity)
4. Social/community directional context and caveats
5. Method notes, assumptions, and source-date appendix

### 5) Example claim style

- "Country X shows high restricted-interest signal for Platform Y with low observed access share (medium confidence; sources: trends summary snapshot + traffic-share snapshot, pulled YYYY-MM-DD UTC)."
- "On-chain participation increased WoW for Platform Z (high confidence; source: on-chain participation parquet snapshot, pulled YYYY-MM-DD UTC)."
- "Social momentum appears to be improving in Region R (low confidence, directional only; source: social snapshot, pulled YYYY-MM-DD UTC)."

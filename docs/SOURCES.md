# Sources

## Source Template

Source ID:
Platform:
Name:
URL:
Access date:
Purpose:
Data used:
Authentication required:
Rate limits:
Terms of Service URL:
ToS notes:
Legal/risk notes:
Status:

## Global Demand Analysis Verification Model

For geographic-access analysis, source verification should not be reduced to a simple yes/no availability flag. Use the richer field set below for each source and each jurisdictional observation.

- access_status: `available`, `close_only`, `restricted`, `blocked`, `unknown`
- restriction_basis: `legal`, `regulatory`, `contractual`, `geo_policy`, `operational`, `unknown`
- verification_status: `verified`, `needs_verification`, `disputed`, `deprecated`
- confidence: `high`, `medium`, `low`
- source_url: canonical URL or document link
- source_type: `official`, `policy`, `member_agreement`, `docs`, `subgraph`, `rpc`, `forum`, `third_party`
- evidence_text: short quotation or summary of the governing language
- verified_at: ISO timestamp in UTC, e.g. `2026-08-12T00:00:00Z`

This matters because official material often distinguishes between full blocking and a narrower `close-only` restriction, and the legal basis may differ across platforms and jurisdictions.

Example row:

- access_status: `close_only`
- restriction_basis: `contractual`
- verification_status: `verified`
- confidence: `medium`
- source_url: `https://example.com/terms`
- source_type: `member_agreement`
- evidence_text: "Users in certain jurisdictions may access the platform but may only close positions; account creation and new trading are restricted."
- verified_at: `2026-08-12T00:00:00Z`

## Initial Source Log

### SRC-0001
Source ID: SRC-0001
Platform: polymarket
Name: Polymarket official documentation
URL: TODO
Access date: 2026-08-08
Purpose: Future Polymarket ingestion and citation review
Data used: None yet
Authentication required: Unknown; needs verification
Rate limits: Unknown; needs verification
Terms of Service URL: TODO
ToS notes: Do not ingest until URL and ToS are verified.
Legal/risk notes: Do not ingest until URL and ToS are verified.
Status: needs_verification

### SRC-0002
Source ID: SRC-0002
Platform: polymarket
Name: Polymarket Dune decoded tables / Dune query source
URL: TODO
Access date: 2026-08-08
Purpose: Future Polymarket onchain analytics source
Data used: None yet
Authentication required: Unknown; needs verification
Rate limits: Unknown; needs verification
Terms of Service URL: TODO
ToS notes: Do not ingest until URL and ToS are verified.
Legal/risk notes: Do not ingest until URL and ToS are verified.
Status: needs_verification

### SRC-0003
Source ID: SRC-0003
Platform: polymarket
Name: Dune documentation
URL: TODO
Access date: 2026-08-08
Purpose: Future Dune source documentation and query guidance
Data used: None yet
Authentication required: Unknown; needs verification
Rate limits: Unknown; needs verification
Terms of Service URL: TODO
ToS notes: Do not ingest until URL and ToS are verified.
Legal/risk notes: Do not ingest until URL and ToS are verified.
Status: needs_verification

### SRC-0004
Source ID: SRC-0004
Platform: limitless
Name: Limitless official documentation
URL: TODO
Access date: 2026-08-08
Purpose: Future Limitless ingestion and citation review
Data used: None yet
Authentication required: Unknown; needs verification
Rate limits: Unknown; needs verification
Terms of Service URL: TODO
ToS notes: Do not ingest until URL and ToS are verified.
Legal/risk notes: Do not ingest until URL and ToS are verified.
Status: needs_verification

### SRC-0005
Source ID: SRC-0005
Platform: limitless
Name: Limitless Base subgraph or RPC source
URL: TODO
Access date: 2026-08-08
Purpose: Future Limitless market ingestion source
Data used: None yet
Authentication required: Unknown; needs verification
Rate limits: Unknown; needs verification
Terms of Service URL: TODO
ToS notes: Do not ingest until URL and ToS are verified.
Legal/risk notes: Do not ingest until URL and ToS are verified.
Status: needs_verification

### SRC-0006
Source ID: SRC-0006
Platform: predict_fun
Name: Predict.fun official documentation
URL: TODO
Access date: 2026-08-08
Purpose: Future Predict.fun ingestion and citation review
Data used: None yet
Authentication required: Unknown; needs verification
Rate limits: Unknown; needs verification
Terms of Service URL: TODO
ToS notes: Do not ingest until URL and ToS are verified.
Legal/risk notes: Do not ingest until URL and ToS are verified.
Status: needs_verification

### SRC-0007
Source ID: SRC-0007
Platform: predict_fun
Name: Predict.fun BNB Chain subgraph or RPC source
URL: TODO
Access date: 2026-08-08
Purpose: Future Predict.fun market ingestion source
Data used: None yet
Authentication required: Unknown; needs verification
Rate limits: Unknown; needs verification
Terms of Service URL: TODO
ToS notes: Do not ingest until URL and ToS are verified.
Legal/risk notes: Do not ingest until URL and ToS are verified.
Status: needs_verification

### SRC-0008
Source ID: SRC-0008
Platform: limitless
Name: Base documentation
URL: TODO
Access date: 2026-08-08
Purpose: Future Base chain documentation for Limitless ingestion
Data used: None yet
Authentication required: Unknown; needs verification
Rate limits: Unknown; needs verification
Terms of Service URL: TODO
ToS notes: Do not ingest until URL and ToS are verified.
Legal/risk notes: Do not ingest until URL and ToS are verified.
Status: needs_verification

### SRC-0009
Source ID: SRC-0009
Platform: predict_fun
Name: BNB Chain documentation
URL: TODO
Access date: 2026-08-08
Purpose: Future BNB chain documentation for Predict.fun ingestion
Data used: None yet
Authentication required: Unknown; needs verification
Rate limits: Unknown; needs verification
Terms of Service URL: TODO
ToS notes: Do not ingest until URL and ToS are verified.
Legal/risk notes: Do not ingest until URL and ToS are verified.
Status: needs_verification

### SRC-0010
Source ID: SRC-0010
Platform: kalshi
Name: Kalshi Trading API
URL: https://api.elections.kalshi.com/trade-api/v2
Access date: 2026-08-09
Purpose: Stage 2 market-event ingestion
Data used: Events metadata and volume/open-interest style fields
Authentication required: No for public events endpoint
Rate limits: Unknown; needs verification
Terms of Service URL: TODO
ToS notes: Verify ToS URL and automated usage permissions.
Legal/risk notes: Do not use restricted endpoints without account approval.
Status: needs_verification

### SRC-0011
Source ID: SRC-0011
Platform: predict_fun
Name: Predict.fun API endpoint
URL: https://api.predict.fun/markets
Access date: 2026-08-09
Purpose: Stage 3 market ingestion
Data used: Market metadata and volume/liquidity style fields
Authentication required: Unknown; needs verification
Rate limits: Unknown; needs verification
Terms of Service URL: TODO
ToS notes: Verify API and ToS support automated data retrieval.
Legal/risk notes: Keep ingestion disabled in production until ToS is verified.
Status: needs_verification

### SRC-0012
Source ID: SRC-0012
Platform: polymarket
Name: Polymarket Gamma API events endpoint
URL: https://gamma-api.polymarket.com/events
Access date: 2026-08-09
Purpose: Stage 1 market-event ingestion
Data used: Event metadata and volume/liquidity style fields
Authentication required: No for public events endpoint
Rate limits: Unknown; needs verification
Terms of Service URL: TODO
ToS notes: Verify ToS URL and automated usage permissions.
Legal/risk notes: Keep citation log and ToS review up to date.
Status: needs_verification

### SRC-0013
Source ID: SRC-0013
Platform: limitless
Name: Limitless API markets endpoint
URL: https://api.limitless.exchange/markets
Access date: 2026-08-09
Purpose: Stage 4 market ingestion
Data used: Market metadata and volume/liquidity style fields
Authentication required: Unknown; needs verification
Rate limits: Unknown; needs verification
Terms of Service URL: TODO
ToS notes: Verify API and ToS support automated data retrieval.
Legal/risk notes: Keep ingestion restricted to verified and permitted endpoints.
Status: needs_verification

### SRC-0014
Source ID: SRC-0014
Platform: polymarket
Name: Polymarket CLOB read API
URL: https://clob.polymarket.com
Access date: 2026-08-09
Purpose: Order books, spreads, midpoint and prices-history snapshots
Data used: Public read endpoints
Authentication required: No for public reads
Rate limits: Unknown; needs verification
Terms of Service URL: TODO
ToS notes: Verify allowed polling rates and archival usage.
Legal/risk notes: Avoid abusive polling; use bounded intervals.
Status: needs_verification

### SRC-0015
Source ID: SRC-0015
Platform: polymarket
Name: Polymarket Data API
URL: https://data-api.polymarket.com
Access date: 2026-08-09
Purpose: Wallet-level trades, positions, holders, and activity snapshots
Data used: Public endpoints keyed by wallet address
Authentication required: No for public reads
Rate limits: Unknown; needs verification
Terms of Service URL: TODO
ToS notes: Verify terms for wallet analytics usage.
Legal/risk notes: Treat wallet data as sensitive behavioral metadata.
Status: needs_verification

### SRC-0016
Source ID: SRC-0016
Platform: polymarket
Name: Polymarket Leaderboard API
URL: https://lb-api.polymarket.com/leaderboard
Access date: 2026-08-09
Purpose: Top-wallet concentration snapshots by timeframe
Data used: Volume-ranked wallet aggregates
Authentication required: No for public reads
Rate limits: Unknown; needs verification
Terms of Service URL: TODO
ToS notes: Verify terms for handle and ranking analysis.
Legal/risk notes: Use for aggregate concentration metrics; avoid identity inference.
Status: needs_verification

### SRC-0017
Source ID: SRC-0017
Platform: multi
Name: Dune API
URL: https://api.dune.com
Access date: 2026-08-09
Purpose: Wallet-level volume and decoded trade analytics via SQL query results
Data used: Query result rows from configured query IDs
Authentication required: Yes (API key)
Rate limits: Unknown; needs verification
Terms of Service URL: TODO
ToS notes: Confirm permitted automated extraction and retention.
Legal/risk notes: Preserve query provenance and assumptions.
Status: needs_verification

### SRC-0018
Source ID: SRC-0018
Platform: polygon
Name: PolygonScan API
URL: https://api.polygonscan.com/api
Access date: 2026-08-09
Purpose: Wallet-level tx fallback when Dune coverage is incomplete
Data used: Account transaction lists
Authentication required: Yes (API key)
Rate limits: Unknown; needs verification
Terms of Service URL: TODO
ToS notes: Verify usage quotas and backfill limits.
Legal/risk notes: Wallet data can be behaviorally sensitive.
Status: needs_verification

### SRC-0019
Source ID: SRC-0019
Platform: bnb
Name: BscScan API
URL: https://api.bscscan.com/api
Access date: 2026-08-09
Purpose: Wallet-level tx fallback for BNB chain analytics
Data used: Account transaction lists
Authentication required: Yes (API key)
Rate limits: Unknown; needs verification
Terms of Service URL: TODO
ToS notes: Verify usage quotas and retention constraints.
Legal/risk notes: Wallet data can be behaviorally sensitive.
Status: needs_verification

### SRC-0020
Source ID: SRC-0020
Platform: base
Name: BaseScan API
URL: https://api.basescan.org/api
Access date: 2026-08-09
Purpose: Wallet-level tx fallback for Base analytics
Data used: Account transaction lists
Authentication required: Yes (API key)
Rate limits: Unknown; needs verification
Terms of Service URL: TODO
ToS notes: Verify usage quotas and retention constraints.
Legal/risk notes: Wallet data can be behaviorally sensitive.
Status: needs_verification

### SRC-0021
Source ID: SRC-0021
Platform: multi
Name: Public EVM RPC endpoints
URL: https://polygon-rpc.com, https://mainnet.base.org, https://bsc-dataseed.binance.org
Access date: 2026-08-09
Purpose: Latest chain-state snapshots and fallback log ingestion path
Data used: RPC block height / logs
Authentication required: No for listed public endpoints
Rate limits: Unknown; needs verification
Terms of Service URL: TODO
ToS notes: Verify fair-use and availability guarantees.
Legal/risk notes: Public RPC reliability may vary; use managed providers for production.
Status: needs_verification

## Regulatory Verification Sources

These sources are used only for country × platform accessibility verification.
They must not be treated as market-volume or trading-data sources.

### REG-0001

Source ID: REG-0001
Platform: polymarket
Name: Polymarket geographic restrictions
URL: <verified official URL>
Access date: 2026-08-12
Purpose: Country-level accessibility verification
Data used: Geographic restriction / eligibility language
Authentication required: No
Rate limits: N/A
Terms of Service URL: <verified official ToS URL>
ToS notes: Record the relevant eligibility/restriction language.
Legal/risk notes: Verify physical-location/residency conditions separately where applicable.
Status: needs_verification
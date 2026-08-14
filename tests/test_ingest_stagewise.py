from __future__ import annotations

from pathlib import Path

import ingest.kalshi as kalshi
import ingest.limitless as limitless
import ingest.polymarket as polymarket
import ingest.predictfun as predictfun
from ingest.base import RawEvent
from ingest.settings import get_graph_gateway_url
from scripts.ingest_api_stagewise import ingest_stagewise
from transform.init_db import connect, init_db


def test_polymarket_mapping(monkeypatch) -> None:
    sample_payload = [
        {
            "id": "pm-1",
            "title": "Will BTC close above 80k?",
            "description": "Sample",
            "tags": [{"name": "crypto"}, {"name": "bitcoin"}],
            "endDate": "2026-08-10T00:00:00Z",
            "volume": "1234.5",
        }
    ]

    monkeypatch.setattr(polymarket, "fetch_json", lambda *args, **kwargs: sample_payload)
    events = polymarket.fetch_events(limit=1)

    assert len(events) == 1
    row = events[0]
    assert row.platform == "polymarket"
    assert row.market_id == "pm-1"
    assert row.tags == "crypto|bitcoin"
    assert row.amount_usd == 1234.5


def test_kalshi_mapping(monkeypatch) -> None:
    sample_payload = {
        "events": [
            {
                "event_ticker": "KXBTC",
                "title": "BTC weekly range",
                "category": "crypto",
                "close_time": "2026-08-10T00:00:00Z",
                "volume": 99,
            }
        ]
    }

    monkeypatch.setattr(kalshi, "fetch_json", lambda *args, **kwargs: sample_payload)
    events = kalshi.fetch_events(limit=1)

    assert len(events) == 1
    row = events[0]
    assert row.platform == "kalshi"
    assert row.market_id == "KXBTC"
    assert row.tags == "crypto"
    assert row.amount_usd == 99.0


def test_predict_fun_mapping(monkeypatch) -> None:
    sample_payload = {
        "markets": [
            {
                "id": "pf-1",
                "question": "Will ETH beat BTC this week?",
                "categories": ["crypto", "eth"],
                "resolveTime": "2026-08-11T00:00:00Z",
                "volumeUsd": "88.7",
            }
        ]
    }

    monkeypatch.setattr(predictfun, "fetch_json", lambda *args, **kwargs: sample_payload)
    events = predictfun.fetch_events(limit=1)

    assert len(events) == 1
    row = events[0]
    assert row.platform == "predict_fun"
    assert row.market_id == "pf-1"
    assert row.tags == "crypto|eth"
    assert row.amount_usd == 88.7


def test_limitless_mapping(monkeypatch) -> None:
    sample_payload = {
        "markets": [
            {
                "id": "ll-1",
                "title": "Will SOL outperform ETH this month?",
                "categories": ["crypto", "solana"],
                "endTime": "2026-08-12T00:00:00Z",
                "volumeUsd": "145.2",
            }
        ]
    }

    monkeypatch.setattr(limitless, "fetch_json", lambda *args, **kwargs: sample_payload)
    events = limitless.fetch_events(limit=1)

    assert len(events) == 1
    row = events[0]
    assert row.platform == "limitless"
    assert row.market_id == "ll-1"
    assert row.tags == "crypto|solana"
    assert row.amount_usd == 145.2


def test_graph_gateway_url_uses_shared_env(monkeypatch) -> None:
    monkeypatch.setenv("GRAPH_API_KEY", "gateway-key-123")
    monkeypatch.setenv("PREDICTFUN_SUBGRAPH_ID", "predictfun-subgraph-id")
    monkeypatch.setenv("LIMITLESS_SUBGRAPH_ID", "limitless-subgraph-id")

    assert get_graph_gateway_url("predictfun") == (
        "https://gateway.thegraph.com/api/gateway-key-123/subgraphs/id/predictfun-subgraph-id"
    )
    assert get_graph_gateway_url("limitless") == (
        "https://gateway.thegraph.com/api/gateway-key-123/subgraphs/id/limitless-subgraph-id"
    )

    monkeypatch.delenv("GRAPH_API_KEY", raising=False)
    assert get_graph_gateway_url("predictfun") is None


def test_polymarket_relayer_helpers_are_configurable(monkeypatch) -> None:
    monkeypatch.setenv("POLYMARKET_RELAYER_BASE_URL", "https://relayer-v2.polymarket.com")

    def fake_fetch_json(url, **kwargs):
        assert url == "https://relayer-v2.polymarket.com/health"
        return {"status": "ok"}

    monkeypatch.setattr(polymarket, "fetch_json", fake_fetch_json)

    assert polymarket.get_relayer_base_url() == "https://relayer-v2.polymarket.com"
    assert polymarket.fetch_relayer_status() == {"status": "ok"}


def test_stagewise_ingest_inserts_rows(tmp_path: Path, monkeypatch) -> None:
    db_path = tmp_path / "stagewise.duckdb"
    init_db(db_path)

    monkeypatch.setattr("scripts.ingest_api_stagewise.init_db", lambda: db_path)

    fake_row = RawEvent(
        event_id="polymarket:pm-1:2026-08-10T00:00:00+00:00",
        platform="polymarket",
        chain="polygon",
        market_id="pm-1",
        market_title="Example",
        description="Example",
        tags="crypto",
        event_ts="2026-08-10T00:00:00+00:00",
        amount_usd=10.0,
        source_id="SRC-0012",
        raw_json="{}",
    )

    monkeypatch.setattr("scripts.ingest_api_stagewise.fetch_polymarket_events", lambda limit: [fake_row])
    monkeypatch.setattr("scripts.ingest_api_stagewise.collect_polymarket_snapshots", lambda limit: {})
    monkeypatch.setattr("scripts.ingest_api_stagewise.collect_onchain_snapshots", lambda limit: {})

    counts = ingest_stagewise(
        stage="polymarket",
        limit=1,
        replace_platform=True,
        export_parquet=False,
        output_dir=tmp_path / "outputs",
        include_onchain=False,
    )
    assert counts == {"polymarket": 1}

    with connect(db_path) as con:
        inserted = con.execute("SELECT count(*) FROM raw.events").fetchone()[0]

    assert inserted == 1


def test_stagewise_ingest_exports_parquet(tmp_path: Path, monkeypatch) -> None:
    db_path = tmp_path / "stagewise_parquet.duckdb"
    output_dir = tmp_path / "parquet_outputs"
    init_db(db_path)

    monkeypatch.setattr("scripts.ingest_api_stagewise.init_db", lambda: db_path)

    fake_row = RawEvent(
        event_id="polymarket:pm-2:2026-08-10T00:00:00+00:00",
        platform="polymarket",
        chain="polygon",
        market_id="pm-2",
        market_title="Example 2",
        description="Example 2",
        tags="crypto",
        event_ts="2026-08-10T00:00:00+00:00",
        amount_usd=11.0,
        source_id="SRC-0012",
        raw_json="{}",
    )

    monkeypatch.setattr("scripts.ingest_api_stagewise.fetch_polymarket_events", lambda limit: [fake_row])
    monkeypatch.setattr(
        "scripts.ingest_api_stagewise.collect_polymarket_snapshots",
        lambda limit: {"polymarket_gamma_events": [{"id": "pm-2", "title": "Example 2"}]},
    )
    monkeypatch.setattr(
        "scripts.ingest_api_stagewise.collect_onchain_snapshots",
        lambda limit: {"polygon_rpc_block": [{"rpc_url": "https://polygon-rpc.com", "block_number": 1}]},
    )

    ingest_stagewise(
        stage="polymarket",
        limit=1,
        replace_platform=True,
        export_parquet=True,
        output_dir=output_dir,
        include_onchain=True,
    )

    parquet_files = list(output_dir.glob("*.parquet"))
    assert any("polymarket_raw_events" in file.name for file in parquet_files)


def test_kalshi_stage_populates_market_universe_and_classification(tmp_path: Path, monkeypatch) -> None:
    db_path = tmp_path / "kalshi_universe.duckdb"
    init_db(db_path)

    monkeypatch.setattr("scripts.ingest_api_stagewise.init_db", lambda: db_path)

    fake_row = RawEvent(
        event_id="kalshi:KXBTC:2026-08-10T00:00:00+00:00",
        platform="kalshi",
        chain="offchain",
        market_id="KXBTC",
        market_title="Will BTC be above $80k?",
        description="Bitcoin market",
        tags="crypto|bitcoin",
        event_ts="2026-08-10T00:00:00+00:00",
        amount_usd=123.0,
        source_id="SRC-0010",
        raw_json="{}",
    )

    monkeypatch.setattr("scripts.ingest_api_stagewise.fetch_kalshi_events", lambda limit: [fake_row])
    monkeypatch.setattr("scripts.ingest_api_stagewise.collect_kalshi_snapshots", lambda limit: {})
    monkeypatch.setattr("scripts.ingest_api_stagewise.collect_onchain_snapshots", lambda limit: {})

    counts = ingest_stagewise(
        stage="kalshi",
        limit=1,
        replace_platform=True,
        export_parquet=False,
        output_dir=tmp_path / "outputs",
        include_onchain=False,
    )

    assert counts == {"kalshi": 1}

    with connect(db_path) as con:
        universe_count = con.execute("SELECT count(*) FROM raw.market_universe").fetchone()[0]
        classification_count = con.execute("SELECT count(*) FROM taxonomy.market_classification").fetchone()[0]
        first_category = con.execute(
            "SELECT primary_segment FROM taxonomy.market_classification WHERE market_ticker = 'KXBTC'"
        ).fetchone()

    assert universe_count == 1
    assert classification_count == 1
    assert first_category is not None
    assert first_category[0] == "Crypto"
    assert any("polymarket_gamma_events" in file.name for file in parquet_files)
    assert any("polygon_rpc_block" in file.name for file in parquet_files)
    assert (output_dir / "export_summary.md").exists()

from types import SimpleNamespace

import pandas as pd

import dashboard


def test_live_api_data_is_preferred_when_available(monkeypatch, tmp_path):
    polydf = pd.DataFrame(
        [
            {
                "id": "poly-1",
                "title": "Will BTC exceed $100k by year-end?",
                "description": "Crypto market question",
                "tags": "Crypto|Markets",
                "event_ts": "2026-08-13T00:00:00Z",
                "platform": "polymarket",
            }
        ]
    )
    kalshidf = pd.DataFrame(
        [
            {
                "id": "kalshi-1",
                "title": "Will the Fed cut rates in Sep?",
                "description": "Economics question",
                "tags": "Economics|Politics",
                "event_ts": "2026-08-13T00:00:00Z",
                "platform": "kalshi",
            }
        ]
    )

    monkeypatch.setattr(dashboard, "MARTS_ROOT", tmp_path)
    monkeypatch.setattr(dashboard, "DATA_OUTPUT_ROOT", tmp_path / "outputs")
    monkeypatch.setattr(
        dashboard,
        "_fetch_live_events",
        lambda: {
            "polymarket": [SimpleNamespace(platform="polymarket", market_title="Will BTC exceed $100k by year-end?", description="Crypto market question", tags="Crypto|Markets", event_ts="2026-08-13T00:00:00Z")],
            "kalshi": [SimpleNamespace(platform="kalshi", market_title="Will the Fed cut rates in Sep?", description="Economics question", tags="Economics|Politics", event_ts="2026-08-13T00:00:00Z")],
        },
    )

    result = dashboard._load_country_dataframe()

    assert not result.empty
    assert set(result["data_source"]) == {"live_api"}
    assert set(result["platform"]) == {"polymarket", "kalshi"}
    assert "category" in result.columns
    assert "country_code" in result.columns

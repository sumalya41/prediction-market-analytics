from __future__ import annotations

from pathlib import Path

from scripts.export_wallet_datasets import export_wallet_datasets


def test_export_wallet_datasets_writes_parquet(tmp_path: Path, monkeypatch) -> None:
    output_dir = tmp_path / "parquet"

    monkeypatch.setattr(
        "scripts.export_wallet_datasets.collect_wallet_data_api_snapshots",
        lambda wallet, limit: {
            "polymarket_data_trades": [{"wallet": wallet or "0xabc", "volume": 10.0}],
            "polymarket_data_positions": [],
            "polymarket_data_holders": [],
            "polymarket_data_activity": [],
        },
    )
    monkeypatch.setattr(
        "scripts.export_wallet_datasets.collect_wallet_onchain_snapshots",
        lambda limit: {
            "dune_query_results": [{"wallet": "0xabc", "volume_usd": 22.5}],
            "polygonscan_wallet_txlist": [{"from": "0xabc", "value": "1"}],
            "bscscan_wallet_txlist": [],
            "basescan_wallet_txlist": [],
        },
    )

    counts = export_wallet_datasets(wallet="0xabc", limit=1, output_dir=output_dir)

    assert counts["polymarket_data_trades"] == 1
    assert counts["dune_query_results"] == 1
    assert counts["polygonscan_wallet_txlist"] == 1

    files = list(output_dir.glob("*.parquet"))
    assert any("polymarket_data_trades" in file.name for file in files)
    assert any("dune_query_results" in file.name for file in files)
    assert any("polygonscan_wallet_txlist" in file.name for file in files)

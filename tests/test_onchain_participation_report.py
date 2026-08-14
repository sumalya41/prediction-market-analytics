from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

from scripts.build_onchain_participation_report import build_onchain_participation_table
from transform.init_db import connect, init_db


def _write_parquet(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(rows)
    with duckdb.connect(":memory:") as con:
        con.register("df", df)
        escaped = str(path).replace("'", "''")
        con.execute(f"COPY df TO '{escaped}' (FORMAT PARQUET)")


def test_build_onchain_participation_table(tmp_path: Path) -> None:
    output_dir = tmp_path / "outputs"
    db_path = tmp_path / "report.duckdb"

    _write_parquet(
        output_dir / "polygonscan_wallet_txlist_20260809T000000Z.parquet",
        [
            {
                "from": "0xfrom1",
                "to": "0xto1",
                "value": "120.5",
                "hash": "0xhash1",
                "time": "2026-08-09T00:00:00+00:00",
            }
        ],
    )

    _write_parquet(
        output_dir / "dune_query_results_20260809T000000Z.parquet",
        [
            {
                "wallet": "0xwallet2",
                "volume_usd": 45.0,
                "source": "dune",
                "chain": "polygon",
            }
        ],
    )

    init_db(db_path)
    total_rows, wallet_rows = build_onchain_participation_table(
        parquet_glob=str(output_dir / "*.parquet"),
        db_path=db_path,
    )

    assert total_rows == 2
    assert wallet_rows == 2

    with connect(db_path) as con:
        rows = con.execute(
            """
            SELECT source_dataset, source, chain, wallet, volume
            FROM marts.onchain_participation
            ORDER BY source_dataset, wallet
            """
        ).fetchall()

    assert len(rows) == 2
    assert any(row[2] == "polygon" for row in rows)
    assert any(row[3] == "0xwallet2" for row in rows)

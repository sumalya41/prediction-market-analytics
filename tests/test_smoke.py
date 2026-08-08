from __future__ import annotations

from pathlib import Path

from transform.init_db import init_db, connect
from scripts.demo_pipeline import label_events, load_sample_events, load_taxonomy, normalize_events


def test_smoke_pipeline(tmp_path: Path) -> None:
    db_path = tmp_path / "test_prediction_markets.duckdb"
    init_db(db_path)

    with connect(db_path) as con:
        loaded = load_sample_events(con)
        normalize_events(con)
        load_taxonomy(con)
        label_events(con)

        labeled_count = con.execute("SELECT count(*) FROM marts.events_labeled").fetchone()[0]

    assert loaded >= 10
    assert labeled_count > 0

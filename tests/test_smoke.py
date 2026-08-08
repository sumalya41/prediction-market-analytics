from __future__ import annotations

from pathlib import Path

from scripts.demo_pipeline import load_sample_events
from transform.init_db import connect, init_db
from transform.load_taxonomy import load_taxonomy_csv
from transform.normalize_events import apply_taxonomy, normalize_raw_events


TAXONOMY_PATH = Path("data/taxonomy/category_map.csv")


def test_smoke_pipeline(tmp_path: Path) -> None:
    db_path = tmp_path / "test_prediction_markets.duckdb"
    init_db(db_path)

    with connect(db_path) as con:
        loaded = load_sample_events(con)
        normalize_raw_events(con)
        load_taxonomy_csv(con, TAXONOMY_PATH)
        apply_taxonomy(con)

        labeled_count = con.execute("SELECT count(*) FROM marts.events_labeled").fetchone()[0]
        categories = {
            row[0]
            for row in con.execute("SELECT DISTINCT category FROM marts.events_labeled").fetchall()
        }
        regions = {
            row[0]
            for row in con.execute("SELECT DISTINCT region FROM marts.events_labeled").fetchall()
        }

    assert loaded >= 10
    assert labeled_count > 0
    assert "politics" in categories
    assert "crypto" in categories
    assert "other" in categories
    assert any(region != "global" for region in regions)

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.common import SyntheticDataLeakError


REQUIRED_METADATA_COLUMNS = {"evidence_level", "run_id", "method_version"}


def validate_synthetic_mode(df: pd.DataFrame, label: str) -> None:
    if df.empty:
        return
    missing = REQUIRED_METADATA_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"{label} missing required columns: {sorted(missing)}")
    non_synthetic = df.loc[df["evidence_level"].astype(str).str.lower() != "synthetic"]
    if not non_synthetic.empty:
        raise SyntheticDataLeakError(f"Synthetic mode rejected {label} with evidence_level != synthetic")


def validate_mart_files(marts: dict[str, Path]) -> None:
    for name, path in marts.items():
        if not path.exists():
            raise FileNotFoundError(f"Missing mart: {name} at {path}")

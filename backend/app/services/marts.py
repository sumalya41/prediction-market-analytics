from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

from backend.app.config import DATA_MODE, MARTS_PATH
from backend.app.utils.validation import validate_mart_files, validate_synthetic_mode
from src.common import SyntheticDataLeakError


@dataclass(frozen=True)
class MartSpec:
    name: str
    path: Path


class MartRepository:
    def __init__(self, root: str | Path | None = None):
        self.root = Path(root) if root is not None else MARTS_PATH
        self.specs = {
            "country_demand": MartSpec("country_demand", self.root / "country_demand.parquet"),
            "regional_demand": MartSpec("regional_demand", self.root / "regional_demand.parquet"),
            "expansion_opportunities": MartSpec("expansion_opportunities", self.root / "expansion_opportunities.parquet"),
            "regulatory_overlay": MartSpec("regulatory_overlay", self.root / "regulatory_overlay.parquet"),
            "evidence_provenance": MartSpec("evidence_provenance", self.root / "evidence_provenance.parquet"),
        }
        validate_mart_files({k: v.path for k, v in self.specs.items()})
        if DATA_MODE == "synthetic":
            self._validate_synthetic_mode()

    def _read_parquet(self, key: str) -> pd.DataFrame:
        df = pd.read_parquet(self.specs[key].path)
        return df

    def _validate_synthetic_mode(self) -> None:
        for key, spec in self.specs.items():
            df = self._read_parquet(key)
            validate_synthetic_mode(df, key)

    def get_country_demand(self, filters: dict[str, Any] | None = None, limit: int = 50, offset: int = 0, sort_by: str | None = None, sort_order: str = "desc") -> pd.DataFrame:
        df = self._read_parquet("country_demand")
        if filters:
            for key, value in filters.items():
                if value is None or value == "":
                    continue
                if key in {"date", "start_date", "end_date"}:
                    continue
                if key in df.columns:
                    df = df[df[key].astype(str) == str(value)]
        if sort_by and sort_by in df.columns:
            ascending = sort_order.lower() == "asc"
            df = df.sort_values(sort_by, ascending=ascending, kind="mergesort")
        return df.iloc[offset: offset + limit].copy()

    def get_regional_demand(self, filters: dict[str, Any] | None = None) -> pd.DataFrame:
        df = self._read_parquet("regional_demand")
        if filters:
            for key, value in filters.items():
                if value is None or value == "":
                    continue
                if key in df.columns:
                    df = df[df[key].astype(str) == str(value)]
        return df

    def get_regulatory_overlay(self, filters: dict[str, Any] | None = None) -> pd.DataFrame:
        df = self._read_parquet("regulatory_overlay")
        if filters:
            for key, value in filters.items():
                if value is None or value == "":
                    continue
                if key in df.columns:
                    df = df[df[key].astype(str) == str(value)]
        return df

    def get_expansion_opportunities(self, filters: dict[str, Any] | None = None, limit: int = 50, offset: int = 0) -> pd.DataFrame:
        df = self._read_parquet("expansion_opportunities")
        if filters:
            for key, value in filters.items():
                if value is None or value == "":
                    continue
                if key in df.columns:
                    df = df[df[key].astype(str) == str(value)]
        return df.sort_values("expansion_score", ascending=False, kind="mergesort").iloc[offset: offset + limit].copy()

    def get_metadata(self) -> dict[str, Any]:
        country_df = self._read_parquet("country_demand")
        region_df = self._read_parquet("regional_demand")
        metadata = {
            "mode": DATA_MODE,
            "evidence_level": "synthetic",
            "run_id": country_df["run_id"].iloc[0] if not country_df.empty else None,
            "method_versions": {
                "geography": country_df["method_version"].iloc[0] if not country_df.empty else None,
                "regulation": self._read_parquet("regulatory_overlay")["method_version"].iloc[0] if not self._read_parquet("regulatory_overlay").empty else None,
            },
            "generated_at": country_df["calculation_timestamp"].iloc[0] if "calculation_timestamp" in country_df.columns and not country_df.empty else None,
            "platforms": sorted(country_df["platform"].dropna().unique().tolist()) if not country_df.empty else [],
            "categories": sorted(country_df["category"].dropna().unique().tolist()) if not country_df.empty else [],
            "countries": sorted(country_df["country_code"].dropna().unique().tolist()) if not country_df.empty else [],
            "regions": sorted(country_df["region"].dropna().unique().tolist()) if not country_df.empty else [],
        }
        return metadata

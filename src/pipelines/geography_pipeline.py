from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from src.common import get_run_id, synthetic_banner, validate_weight_groups, write_json, write_parquet
from src.geography.models import add_region
from src.geography.providers import get_evidence_provider
from src.geography.normalization import normalize_series
from src.synthetic.fixtures import generate_synthetic_fixtures


def build_geography_pipeline(mode: str = "synthetic", output_dir: str | Path = "data/marts", date: str | None = None) -> dict[str, Path]:
    synthetic_banner()
    run_id = get_run_id(prefix="geo")
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    if mode == "synthetic":
        fixture_paths = generate_synthetic_fixtures(Path("data"))
        traffic = pd.read_csv(fixture_paths["traffic"])
        wallets = pd.read_csv(fixture_paths["wallets"])
        social = pd.read_csv(fixture_paths["social"])
        platform_activity = pd.read_csv(fixture_paths["platform_activity"])
        participants = pd.read_csv(fixture_paths["participants"])

        traffic = add_region(traffic)
        wallets = add_region(wallets)
        social = add_region(social)
        platform_activity = add_region(platform_activity)
        participants = add_region(participants)

        # Synthetic platform totals are not country-level and therefore keep a neutral region label.
        platform_activity["region"] = "Other"

        traffic["traffic_component"] = normalize_series(traffic["traffic_share"], method="minmax", winsorize=False)
        wallets["wallet_component"] = normalize_series(wallets["wallet_share"], method="minmax", winsorize=False)
        social["social_interest"] = normalize_series(social["social_interest_score"], method="minmax", winsorize=False)
        social["search_interest"] = normalize_series(social["search_interest"], method="minmax", winsorize=False)
        participants["participant_component"] = normalize_series(participants["participant_share"], method="minmax", winsorize=False)

        category_levels = pd.DataFrame({"category": sorted(set(social["category"]).union(participants["category"]))})

        social_country = social.groupby(["date", "platform", "country_code", "category"], as_index=False).agg(
            social_interest_score=("social_interest_score", "mean"),
            social_interest=("social_interest", "mean"),
            search_interest=("search_interest", "mean"),
        )
        participants_country = participants.groupby(["date", "platform", "country_code", "category"], as_index=False).agg(
            participant_share=("participant_share", "sum"),
            participant_component=("participant_component", "mean"),
        )

        traffic_country = traffic[["date", "platform", "country_code", "traffic_share", "traffic_component"]].drop_duplicates().copy()
        wallets_country = wallets[["date", "platform", "country_code", "wallet_share", "wallet_count", "wallet_component"]].drop_duplicates().copy()

        traffic_country = traffic_country.merge(category_levels, how="cross")
        wallets_country = wallets_country.merge(category_levels, how="cross")

        merged = traffic_country.merge(wallets_country, on=["date", "platform", "country_code", "category"], how="left")
        merged = merged.merge(social_country, on=["date", "platform", "country_code", "category"], how="left")
        merged = merged.merge(participants_country, on=["date", "platform", "country_code", "category"], how="left")

        merged["traffic_component"] = merged["traffic_component"].fillna(0.0)
        merged["wallet_component"] = merged["wallet_component"].fillna(0.0)
        merged["participant_component"] = merged["participant_component"].fillna(0.0)
        merged["social_interest"] = merged["social_interest"].fillna(0.0)
        merged["search_interest"] = merged["search_interest"].fillna(0.0)

        merged["activity_score"] = 0.45 * merged["traffic_component"] + 0.35 * merged["wallet_component"] + 0.20 * merged["participant_component"]
        merged["interest_score"] = 0.50 * merged["search_interest"] + 0.30 * merged["social_interest"] + 0.20 * merged["traffic_component"]
        merged["participation_score"] = 0.60 * merged["wallet_component"] + 0.40 * merged["participant_component"]
        merged["demand_score"] = 0.45 * merged["activity_score"] + 0.35 * merged["interest_score"] + 0.20 * merged["participation_score"]
        merged["demand_score"] = merged["demand_score"].clip(0.0, 1.0)
        merged["data_status"] = "estimated"
        merged["evidence_level"] = "synthetic"
        merged["method_version"] = "geo_demand_v1"
        merged["run_id"] = run_id
        merged["confidence_score"] = 0.62
        merged["confidence_semantics"] = "pipeline_confidence_only"

        country_demand = merged[[
            "date", "platform", "country_code", "region", "category", "traffic_share", "wallet_share", "social_interest_score",
            "activity_score", "interest_score", "participation_score", "demand_score", "confidence_score", "confidence_semantics",
            "data_status", "evidence_level", "method_version", "run_id"
        ]].copy()
        country_demand = country_demand.rename(columns={"social_interest_score": "social_interest"})

        country_path = output_dir / "country_demand.parquet"
        regional_path = output_dir / "regional_demand.parquet"
        provenance_path = output_dir / "evidence_provenance.parquet"
        metadata_path = output_dir.parent / "run_metadata.json"

        write_parquet(country_demand, country_path)

        regional = country_demand.groupby(["date", "platform", "region"], as_index=False).agg(
            regional_volume=("demand_score", "sum"),
            regional_demand_score=("demand_score", "mean"),
        )
        regional["data_status"] = "estimated"
        regional["evidence_level"] = "synthetic"
        regional["method_version"] = "geo_demand_v1"
        regional["run_id"] = run_id
        write_parquet(regional, regional_path)

        provenance = country_demand[["date", "platform", "country_code", "region", "category", "evidence_level", "method_version", "run_id"]].copy()
        provenance["source_evidence_ids"] = provenance.apply(lambda row: [f"traffic_SYN_{row['date']}_{row['platform']}_{row['country_code']}", f"wallet_SYN_{row['date']}_{row['platform']}_{row['country_code']}", f"social_SYN_{row['date']}_{row['platform']}_{row['country_code']}_{row['category']}"], axis=1)
        provenance["input_sources"] = "synthetic_fixture"
        write_parquet(provenance, provenance_path)

        metadata = {
            "run_id": run_id,
            "mode": "synthetic",
            "generated_at": pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%dT%H:%M:%SZ"),
            "method_versions": {
                "geography": "geo_demand_v1",
                "opportunity": "opportunity_v1",
                "regulation": "regulatory_overlay_v1",
            },
            "evidence_level": "synthetic",
            "synthetic": True,
            "seed": 42,
            "confidence_semantics": "pipeline_confidence_only",
            "banner": [
                "WARNING: SYNTHETIC DATA MODE",
                "All geographic estimates generated by this run are synthetic fixtures for pipeline validation.",
                "They are NOT empirical estimates of real prediction-market demand.",
                "evidence_level = synthetic",
            ],
        }
        write_json(metadata, metadata_path)

        return {"country_demand": country_path, "regional_demand": regional_path, "evidence_provenance": provenance_path, "run_metadata": metadata_path}

    raise ValueError(f"Unsupported mode: {mode}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Synthetic geography estimation pipeline")
    parser.add_argument("--mode", choices=["synthetic"], default="synthetic")
    parser.add_argument("--date", default=None)
    parser.add_argument("--output", default="data/marts")
    args = parser.parse_args()
    build_geography_pipeline(mode=args.mode, output_dir=args.output, date=args.date)


if __name__ == "__main__":
    main()

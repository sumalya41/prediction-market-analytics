from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from src.common import load_yaml

SEED = 42


def _country_region_map() -> dict[str, str]:
    return {
        "US": "North America",
        "CA": "North America",
        "MX": "Latin America",
        "BR": "Latin America",
        "AR": "Latin America",
        "GB": "Europe",
        "DE": "Europe",
        "FR": "Europe",
        "IN": "Asia-Pacific",
        "JP": "Asia-Pacific",
        "KR": "Asia-Pacific",
        "AU": "Asia-Pacific",
        "SG": "Asia-Pacific",
        "AE": "Middle East",
        "ZA": "Africa",
    }


def generate_synthetic_fixtures(data_dir: str | Path) -> dict[str, Path]:
    """Generate deterministic synthetic fixtures for validation. These values are synthetic placeholders and should not be interpreted as empirical observations."""
    rng = np.random.default_rng(SEED)
    root = Path(data_dir)
    config = load_yaml(Path("config/synthetic.yml"))
    countries = config.get("countries", [])
    platforms = config.get("platforms", [])
    categories = config.get("categories", [])
    start_date = config.get("start_date", "2026-05-04")
    end_date = config.get("end_date", "2026-08-01")

    dates = pd.date_range(start=start_date, end=end_date, freq="D").strftime("%Y-%m-%d").tolist()
    traffic_records = []
    wallet_records = []
    social_records = []
    platform_activity_records = []
    participant_records = []
    market_records = []
    event_records = []
    regulatory_records = []

    for platform in platforms:
        for date in dates:
            traffic_shares = rng.random(len(countries))
            traffic_shares = traffic_shares / traffic_shares.sum()
            visits_base = np.linspace(9000, 60000, len(countries))
            for country, share, visits in zip(countries, traffic_shares, visits_base):
                traffic_records.append({
                    "date": date,
                    "platform": platform,
                    "country_code": country,
                    "traffic_share": round(float(share), 12),
                    "traffic_visits": int(round(float(visits * (1 + rng.random() * 0.4)))),
                    "evidence_level": "synthetic",
                    "evidence_id": f"traffic_SYN_{date}_{platform}_{country}",
                })

            wallet_shares = rng.random(len(countries))
            wallet_shares = wallet_shares / wallet_shares.sum()
            for country, share in zip(countries, wallet_shares):
                wallet_records.append({
                    "date": date,
                    "platform": platform,
                    "country_code": country,
                    "wallet_count": int(round(float(1000 + rng.random() * 5000))),
                    "active_wallet_count": int(round(float(400 + rng.random() * 2500))),
                    "wallet_share": round(float(share), 12),
                    "evidence_level": "synthetic",
                    "evidence_id": f"wallet_SYN_{date}_{platform}_{country}",
                })

            for category in categories:
                base = 1.0 + 0.3 * (len(platforms) / 4)
                social_interest = min(1.0, max(0.05, float(rng.random()) * 0.8 + 0.2))
                for country in countries:
                    social_records.append({
                        "date": date,
                        "platform": platform,
                        "country_code": country,
                        "category": category,
                        "mentions": int(round(float(rng.integers(100, 5000)))),
                        "engagement": int(round(float(rng.integers(50, 4000)))),
                        "search_interest": round(float(rng.random()), 6),
                        "social_interest_score": round(float(social_interest), 6),
                        "evidence_level": "synthetic",
                        "evidence_id": f"social_SYN_{date}_{platform}_{country}_{category}",
                    })

                platform_activity_records.append({
                    "date": date,
                    "platform": platform,
                    "category": category,
                    "market_count": int(round(float(rng.integers(80, 250) * base))),
                    "trade_count": int(round(float(rng.integers(5000, 200000) * base))),
                    "participant_count": int(round(float(rng.integers(1200, 12000) * base))),
                    "volume": float(round(float(rng.uniform(5_000_000, 90_000_000) * base), 2)),
                    "liquidity": float(round(float(rng.uniform(2_000_000, 50_000_000)), 2)),
                    "depth": float(round(float(rng.uniform(1_000_000, 25_000_000)), 2)),
                    "spread": float(round(float(rng.uniform(0.01, 0.12)), 6)),
                    "evidence_level": "synthetic",
                    "evidence_id": f"platform_SYN_{date}_{platform}_{category}",
                })

                for country in countries:
                    participant_shares = rng.random(len(countries))
                    participant_shares = participant_shares / participant_shares.sum()
                    participant_records.append({
                        "date": date,
                        "platform": platform,
                        "country_code": country,
                        "category": category,
                        "participant_count": int(round(float(rng.integers(50, 3000)))),
                        "participant_share": round(float(participant_shares[countries.index(country)]), 12),
                        "evidence_level": "synthetic",
                        "evidence_id": f"participant_SYN_{date}_{platform}_{country}_{category}",
                    })

    for platform in platforms:
        for date in dates:
            for i in range(20):
                market_records.append({
                    "date": date,
                    "platform": platform,
                    "category": categories[i % len(categories)],
                    "market_id": f"synthetic_{platform}_{date}_{i}",
                    "market_volume": float(round(float(rng.uniform(250000, 5000000)), 2)),
                    "evidence_level": "synthetic",
                    "evidence_id": f"market_SYN_{date}_{platform}_{i}",
                })

    event_records = [
        {
            "canonical_event_id": "SYN_FIFA_WC_2026",
            "platform_event_id": "synthetic_polymarket_001",
            "platform": "polymarket",
            "category": "Sports",
            "event_date": "2026-06-15",
            "event_name": "FIFA World Cup synthetic event",
            "evidence_level": "synthetic",
        },
        {
            "canonical_event_id": "SYN_US_ELECTION_2026",
            "platform_event_id": "synthetic_kalshi_001",
            "platform": "kalshi",
            "category": "Politics",
            "event_date": "2026-07-01",
            "event_name": "US Election synthetic event",
            "evidence_level": "synthetic",
        },
        {
            "canonical_event_id": "SYN_BTC_EVENT_2026",
            "platform_event_id": "synthetic_limitless_001",
            "platform": "limitless",
            "category": "Crypto",
            "event_date": "2026-07-20",
            "event_name": "BTC synthetic event",
            "evidence_level": "synthetic",
        },
    ]

    for platform in platforms:
        for country in countries:
            status_choices = ["allowed", "restricted", "blocked", "unclear", "unknown"]
            status = status_choices[(hash(f"{platform}:{country}") % len(status_choices))]
            regulatory_records.append({
                "platform": platform,
                "country_code": country,
                "website_access": 1.0 if status == "allowed" else 0.5 if status == "restricted" else 0.0,
                "trading_access": 1.0 if status == "allowed" else 0.5 if status == "restricted" else 0.0,
                "funding_access": 1.0 if status == "allowed" else 0.5 if status == "restricted" else 0.0,
                "withdrawal_access": 1.0 if status == "allowed" else 0.5 if status == "restricted" else 0.0,
                "status": status,
                "regulatory_score": round(float(rng.random()), 6),
                "source": "synthetic_fixture",
                "source_date": "2026-08-01",
                "evidence_level": "synthetic",
                "confidence": round(float(rng.random()), 6),
                "notes": "Regulatory statuses in Phase 4/5 are synthetic placeholders and must not be interpreted as legal conclusions.",
            })

    synthetic_root = root / "synthetic"
    (synthetic_root / "traffic").mkdir(parents=True, exist_ok=True)
    (synthetic_root / "wallets").mkdir(parents=True, exist_ok=True)
    (synthetic_root / "social").mkdir(parents=True, exist_ok=True)
    (synthetic_root / "platform_activity").mkdir(parents=True, exist_ok=True)
    (synthetic_root / "regulation").mkdir(parents=True, exist_ok=True)

    traffic_df = pd.DataFrame(traffic_records)
    wallet_df = pd.DataFrame(wallet_records)
    social_df = pd.DataFrame(social_records)
    activity_df = pd.DataFrame(platform_activity_records)
    participant_df = pd.DataFrame(participant_records)
    market_df = pd.DataFrame(market_records)
    event_df = pd.DataFrame(event_records)
    regulatory_df = pd.DataFrame(regulatory_records)

    traffic_path = synthetic_root / "traffic" / "synthetic_traffic.csv"
    wallet_path = synthetic_root / "wallets" / "synthetic_wallets.csv"
    social_path = synthetic_root / "social" / "synthetic_social.csv"
    activity_path = synthetic_root / "platform_activity" / "synthetic_platform_activity.csv"
    participant_path = synthetic_root / "platform_activity" / "synthetic_participants.csv"
    market_path = synthetic_root / "platform_activity" / "synthetic_markets.csv"
    event_path = synthetic_root / "platform_activity" / "synthetic_events.csv"
    regulatory_path = synthetic_root / "regulation" / "synthetic_regulatory.csv"

    traffic_df.to_csv(traffic_path, index=False)
    wallet_df.to_csv(wallet_path, index=False)
    social_df.to_csv(social_path, index=False)
    activity_df.to_csv(activity_path, index=False)
    participant_df.to_csv(participant_path, index=False)
    market_df.to_csv(market_path, index=False)
    event_df.to_csv(event_path, index=False)
    regulatory_df.to_csv(regulatory_path, index=False)

    return {
        "traffic": traffic_path,
        "wallets": wallet_path,
        "social": social_path,
        "platform_activity": activity_path,
        "participants": participant_path,
        "markets": market_path,
        "events": event_path,
        "regulation": regulatory_path,
    }

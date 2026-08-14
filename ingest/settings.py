"""Centralized runtime settings and secret access for ingestion modules.

This module loads variables from a local `.env` file once and provides
helpers to read values without scattering environment access logic.
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv


_PROJECT_ROOT = Path(__file__).resolve().parents[1]
_ENV_PATH = _PROJECT_ROOT / ".env"

# Never override existing environment variables so CI/terminal exports win.
load_dotenv(dotenv_path=_ENV_PATH, override=False)


def get_setting(name: str, default: str | None = None) -> str | None:
    """Return an environment-backed setting, falling back to the provided default."""

    value = os.getenv(name)
    return value if value is not None else default


def get_secret(name: str) -> str | None:
    """Return a secret value from runtime env/.env after trimming whitespace."""

    value = get_setting(name)
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def set_runtime_setting(name: str, value: str) -> None:
    """Set a process-level setting for downstream calls in the same execution."""

    os.environ[name] = value


def get_platform_graph_config(platform: str) -> dict[str, str | None]:
    """Return the shared gateway configuration for a platform in one place."""

    normalized = (platform or "").strip().lower().replace("-", "_").replace(" ", "_")
    lookup = {
        "predictfun": "PREDICTFUN_SUBGRAPH_ID",
        "predict_fun": "PREDICTFUN_SUBGRAPH_ID",
        "limitless": "LIMITLESS_SUBGRAPH_ID",
        "polymarket": "POLYMARKET_SUBGRAPH_ID",
        "kalshi": "KALSHI_SUBGRAPH_ID",
    }
    env_name = lookup.get(normalized, "")
    return {
        "graph_api_key": get_secret("GRAPH_API_KEY"),
        "subgraph_id": get_secret(env_name) if env_name else None,
        "gateway_url": get_graph_gateway_url(platform) if env_name else None,
    }


def get_graph_subgraph_id(platform: str, *, variant: str | None = None) -> str | None:
    """Resolve the configured subgraph ID for a platform from the shared env sheet.

    Supported platform aliases include predictfun/predict_fun and limitless.
    Optional variant names support extra subgraphs such as positions/yield/negrisk.
    """

    normalized = (platform or "").strip().lower().replace("-", "_").replace(" ", "_")
    if variant:
        variant_key = variant.strip().upper().replace("-", "_")
    else:
        variant_key = ""

    mapping: dict[str, str] = {
        "predictfun": "PREDICTFUN_SUBGRAPH_ID",
        "predict_fun": "PREDICTFUN_SUBGRAPH_ID",
        "limitless": "LIMITLESS_SUBGRAPH_ID",
        "polymarket": "POLYMARKET_SUBGRAPH_ID",
        "kalshi": "KALSHI_SUBGRAPH_ID",
    }
    if normalized in mapping:
        env_name = mapping[normalized]
    elif variant_key:
        env_name = f"{normalized.upper()}_{variant_key}"
    else:
        env_name = None

    if variant_key and env_name:
        return get_secret(env_name)

    if env_name is None:
        return None
    return get_secret(env_name)


def get_graph_gateway_url(platform: str, *, variant: str | None = None) -> str | None:
    """Return the The Graph gateway URL for a platform if the shared config is present.

    Current Graph Explorer usage expects the subgraph ID in the path and an
    Authorization: Bearer <api_key> header, not in the URL itself.
    """

    subgraph_id = get_graph_subgraph_id(platform, variant=variant)
    if not subgraph_id:
        return None

    return f"https://gateway.thegraph.com/api/subgraphs/id/{subgraph_id}"

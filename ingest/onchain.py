"""On-chain ingestion snapshots for Dune, scanner APIs, and RPC nodes."""

from __future__ import annotations
import re
from typing import Any

import requests
from dune_client.client import DuneClient

from ingest.base import fetch_json, get_env_int
from ingest.settings import get_secret, get_setting

DUNE_API_BASE = "https://api.dune.com/api/v1"
POLYGONSCAN_API_BASE = "https://api.polygonscan.com/api"
BSCSCAN_API_BASE = "https://api.bscscan.com/api"
BASESCAN_API_BASE = "https://api.basescan.org/api"

POLYGON_RPC_URL = "https://polygon-rpc.com"
BASE_RPC_URL = "https://mainnet.base.org"
BNB_RPC_URL = "https://bsc-dataseed.binance.org"


def _payload_to_records(payload: Any, key_hint: str | None = None) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict):
        if key_hint and isinstance(payload.get(key_hint), list):
            return [item for item in payload[key_hint] if isinstance(item, dict)]
        for key in ("result", "rows", "data", "results", "items"):
            maybe = payload.get(key)
            if isinstance(maybe, list):
                return [item for item in maybe if isinstance(item, dict)]
        return [payload]
    return []


def _parse_query_id(raw_query_id: str) -> int | None:
    """Extract the numeric Dune query id from either a URL or a raw value."""

    match = re.search(r"(\d+)(?:\D*)$", raw_query_id.strip())
    if not match:
        return None
    try:
        return int(match.group(1))
    except ValueError:
        return None


def collect_dune_snapshots(limit: int | None = None, session: requests.Session | None = None) -> dict[str, list[dict[str, Any]]]:
    """Collect results for prebuilt Dune queries configured by env vars."""

    key = get_secret("DUNE_API_KEY")
    query_id = get_secret("DUNE_QUERY_ID")
    if not key or not query_id:
        return {"dune_query_results": []}

    parsed_query_id = _parse_query_id(query_id)
    if parsed_query_id is None:
        return {"dune_query_results": []}

    resolved_limit = limit or get_env_int("DUNE_LIMIT", 200)

    try:
        dune = DuneClient(key)
        result = dune.get_latest_result(parsed_query_id, batch_size=resolved_limit)
        rows = result.get_rows()
        return {"dune_query_results": _payload_to_records(rows)}
    except (requests.RequestException, ValueError, TypeError):
        return {"dune_query_results": []}


def _scanner_txlist(
    api_base: str,
    api_key_env: str,
    wallet: str | None,
    limit: int,
    timeout: int,
    session: requests.Session | None = None,
) -> list[dict[str, Any]]:
    key = get_secret(api_key_env)
    if not wallet or not key:
        return []

    try:
        payload = fetch_json(
            api_base,
            params={
                "module": "account",
                "action": "txlist",
                "address": wallet,
                "page": 1,
                "offset": limit,
                "sort": "desc",
                "apikey": key,
            },
            timeout=timeout,
            session=session,
        )
        return _payload_to_records(payload, key_hint="result")
    except requests.RequestException:
        return []


def collect_scanner_snapshots(
    limit: int | None = None,
    session: requests.Session | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """Collect wallet-level transfers from PolygonScan/BscScan/BaseScan."""

    wallet = get_setting("ONCHAIN_WALLET_ADDRESS")
    resolved_limit = limit or get_env_int("SCANNER_LIMIT", 200)
    timeout = get_env_int("SCANNER_TIMEOUT_SECONDS", 30)

    return {
        "polygonscan_wallet_txlist": _scanner_txlist(
            POLYGONSCAN_API_BASE,
            "POLYGONSCAN_API_KEY",
            wallet,
            resolved_limit,
            timeout,
            session,
        ),
        "bscscan_wallet_txlist": _scanner_txlist(
            BSCSCAN_API_BASE,
            "BSCSCAN_API_KEY",
            wallet,
            resolved_limit,
            timeout,
            session,
        ),
        "basescan_wallet_txlist": _scanner_txlist(
            BASESCAN_API_BASE,
            "BASESCAN_API_KEY",
            wallet,
            resolved_limit,
            timeout,
            session,
        ),
    }


def _rpc_block_number(
    rpc_url: str,
    timeout: int,
    session: requests.Session | None = None,
) -> dict[str, Any] | None:
    requester = session or requests
    try:
        response = requester.post(
            rpc_url,
            json={"jsonrpc": "2.0", "id": 1, "method": "eth_blockNumber", "params": []},
            timeout=timeout,
        )
        response.raise_for_status()
        payload = response.json()
        block_hex = payload.get("result")
        if isinstance(block_hex, str):
            return {"rpc_url": rpc_url, "block_number": int(block_hex, 16), "block_hex": block_hex}
        return {"rpc_url": rpc_url, "result": str(payload.get("result", ""))}
    except (requests.RequestException, ValueError):
        return None


def collect_rpc_snapshots(
    session: requests.Session | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """Collect latest block number snapshots from public RPC nodes."""

    timeout = get_env_int("RPC_TIMEOUT_SECONDS", 20)
    nodes = {
        "polygon_rpc_block": get_setting("POLYGON_RPC_URL", POLYGON_RPC_URL),
        "base_rpc_block": get_setting("BASE_RPC_URL", BASE_RPC_URL),
        "bnb_rpc_block": get_setting("BNB_RPC_URL", BNB_RPC_URL),
    }

    snapshots: dict[str, list[dict[str, Any]]] = {}
    for dataset_name, rpc_url in nodes.items():
        row = _rpc_block_number(rpc_url, timeout, session)
        snapshots[dataset_name] = [row] if row else []
    return snapshots


def collect_onchain_snapshots(
    limit: int | None = None,
    session: requests.Session | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """Collect all configured on-chain snapshots in one call."""

    snapshots: dict[str, list[dict[str, Any]]] = {}
    snapshots.update(collect_dune_snapshots(limit=limit, session=session))
    snapshots.update(collect_scanner_snapshots(limit=limit, session=session))
    snapshots.update(collect_rpc_snapshots(session=session))
    return snapshots


def collect_wallet_onchain_snapshots(
    limit: int | None = None,
    session: requests.Session | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """Collect wallet-level snapshots from Dune and scanner APIs."""

    snapshots: dict[str, list[dict[str, Any]]] = {}
    snapshots.update(collect_dune_snapshots(limit=limit, session=session))
    snapshots.update(collect_scanner_snapshots(limit=limit, session=session))
    return snapshots

"""Minimal GraphQL client for gateway-backed subgraph queries."""

from __future__ import annotations

from typing import Any

import requests


class GraphQLError(RuntimeError):
    """Raised when a GraphQL request returns errors."""


class GraphQLClient:
    """A tiny requests-based GraphQL client for The Graph Gateway and similar endpoints."""

    def __init__(self, endpoint: str, *, api_key: str | None = None, timeout: int = 30) -> None:
        self.endpoint = endpoint
        self.api_key = api_key
        self.timeout = timeout
        self.session = requests.Session()
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "prediction-market-research/1.0",
        }
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        self.session.headers.update(headers)

    def execute(self, query: str, variables: dict[str, Any] | None = None) -> dict[str, Any]:
        """Execute a GraphQL query and return the raw data payload."""

        response = self.session.post(
            self.endpoint,
            json={"query": query, "variables": variables or {}},
            timeout=self.timeout,
        )
        response.raise_for_status()

        payload = response.json()
        if payload.get("errors"):
            raise GraphQLError(f"GraphQL errors from {self.endpoint}: {payload['errors']}")

        return payload.get("data", {})

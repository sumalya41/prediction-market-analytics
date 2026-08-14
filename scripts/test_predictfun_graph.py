"""Discover the active Predict.fun subgraph schema via The Graph Gateway introspection."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ingest.graphql import GraphQLClient
from ingest.settings import get_secret

INTROSPECTION_QUERY = """
query IntrospectionQuery {
  __schema {
    queryType {
      fields {
        name
        type {
          kind
          name
          ofType {
            kind
            name
          }
        }
      }
    }
  }
}
"""


def main() -> None:
    api_key = get_secret("GRAPH_API_KEY")
    subgraph_id = get_secret("PREDICTFUN_SUBGRAPH_ID")
    if not api_key or not subgraph_id:
        raise RuntimeError("GRAPH_API_KEY and PREDICTFUN_SUBGRAPH_ID must be configured in .env")

    endpoint = f"https://gateway.thegraph.com/api/subgraphs/id/{subgraph_id}"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }
    client = GraphQLClient(endpoint=endpoint, api_key=api_key)
    client.session.headers.update(headers)
    data = client.execute(INTROSPECTION_QUERY)

    fields = data["__schema"]["queryType"]["fields"]
    print("Predict.fun subgraph query fields:")
    for field in fields:
        print(f"- {field['name']}")

    out_dir = Path("data/outputs")
    out_dir.mkdir(parents=True, exist_ok=True)
    schema_path = out_dir / "predictfun_schema.json"
    schema_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(f"Saved introspection output to {schema_path}")


if __name__ == "__main__":
    main()

"""CLI entrypoint for initializing the local DuckDB database."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from transform.init_db import init_db


def main() -> None:
    print("Initializing DuckDB...")
    db_path = init_db()
    print(f"DuckDB initialized: {db_path}")


if __name__ == "__main__":
    main()

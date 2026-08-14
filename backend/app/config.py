from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

APP_ENV = os.getenv("APP_ENV", "development")
DATA_MODE = os.getenv("DATA_MODE", "synthetic")
MARTS_PATH = Path(os.getenv("MARTS_PATH", "data/marts")).resolve()
API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8000"))
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000",
    ).split(",")
    if origin.strip()
]


def ensure_mart_path() -> Path:
    if not MARTS_PATH.exists():
        raise FileNotFoundError(f"Marts directory not found: {MARTS_PATH}")
    return MARTS_PATH

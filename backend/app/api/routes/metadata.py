from __future__ import annotations

from fastapi import APIRouter

from backend.app.services.marts import MartRepository
from backend.app.utils.serialization import to_records

router = APIRouter()
repository = MartRepository()


@router.get("/metadata")
def get_metadata() -> dict[str, object]:
    payload = repository.get_metadata()
    return {
        "data": {
            "mode": payload["mode"],
            "evidence_level": payload["evidence_level"],
            "run_id": payload["run_id"],
            "method_versions": payload["method_versions"],
            "generated_at": payload["generated_at"],
            "platforms": payload["platforms"],
            "categories": payload["categories"],
            "countries": payload["countries"],
            "regions": payload["regions"],
        },
        "meta": {
            "mode": payload["mode"],
            "evidence_level": payload["evidence_level"],
            "run_id": payload["run_id"],
            "method_versions": payload["method_versions"],
            "generated_at": payload["generated_at"],
            "platforms": payload["platforms"],
            "categories": payload["categories"],
            "countries": payload["countries"],
            "regions": payload["regions"],
        },
    }

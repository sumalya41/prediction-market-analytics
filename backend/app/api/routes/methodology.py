from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter

router = APIRouter()


def _load_methodology_docs() -> list[dict[str, str]]:
    docs = [
        Path("docs/ASSUMPTIONS.md"),
        Path("docs/SOURCES.md"),
        Path("docs/taxonomy.md"),
        Path("docs/TODO.md"),
        Path("arch.md"),
        Path("README.md"),
        Path("analyze/README.md"),
    ]
    items: list[dict[str, str]] = []
    for doc in docs:
        if doc.exists():
            items.append({"title": doc.name, "path": str(doc), "content": doc.read_text(encoding="utf-8")})
    return items


@router.get("/methodology")
def get_methodology() -> dict[str, object]:
    documents = _load_methodology_docs()
    return {"data": documents, "meta": {"mode": "synthetic", "evidence_level": "synthetic", "count": len(documents)}}

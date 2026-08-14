from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.routes import (
    categories,
    concentration,
    events,
    geography,
    health,
    methodology,
    metadata as metadata_route,
    opportunities,
    overview,
    platforms,
    regulation,
)
from backend.app.config import API_HOST, API_PORT, CORS_ORIGINS, DATA_MODE

app = FastAPI(title="Prediction Market Geographic Demand API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, prefix="/api")
app.include_router(metadata_route.router, prefix="/api")
app.include_router(overview.router, prefix="/api")
app.include_router(geography.router, prefix="/api")
app.include_router(platforms.router, prefix="/api")
app.include_router(categories.router, prefix="/api")
app.include_router(concentration.router, prefix="/api")
app.include_router(regulation.router, prefix="/api")
app.include_router(opportunities.router, prefix="/api")
app.include_router(events.router, prefix="/api")
app.include_router(methodology.router, prefix="/api")


@app.get("/")
def root() -> dict[str, str]:
    return {"status": "ok", "mode": DATA_MODE}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=API_HOST, port=API_PORT)

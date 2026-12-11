"""FastAPI scoring service. Every scored application and score is logged to the store.

Run locally (models and data are not in the repository; train them first):
    uvicorn lfm.service:app_from_env --factory --port 8000
Environment: LFM_MODELS (comma list, default "base"), LFM_DB (default data/processed/service.duckdb)
"""

from __future__ import annotations

import os
import uuid
from typing import Any

import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from lfm.store import Store


class ScoreRequest(BaseModel):
    month: int = Field(..., ge=0, description="Business month the applications belong to")
    applications: list[dict[str, Any]] = Field(..., min_length=1)
    row_ids: list[int] | None = Field(None, description="Caller's ids; generated if absent")


class ScoreResponse(BaseModel):
    request_id: str
    model: str
    threshold: float
    scores: list[float]
    flagged: list[bool]


def create_app(bundles: dict, store: Store) -> FastAPI:
    app = FastAPI(title="Fraud scoring with label-free monitoring", version="0.1.0")
    next_id = {"n": 0}

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok", "models": sorted(bundles)}

    @app.post("/score/{model}", response_model=ScoreResponse)
    def score(model: str, req: ScoreRequest) -> ScoreResponse:
        if model not in bundles:
            raise HTTPException(404, f"Unknown model {model!r}")
        b = bundles[model]
        df = pd.DataFrame(req.applications)
        missing = [c for c in b.spec.columns if c not in df.columns]
        if missing:
            raise HTTPException(422, f"Missing features: {missing}")
        if req.row_ids is not None:
            if len(req.row_ids) != len(df):
                raise HTTPException(422, "row_ids must match applications")
            df.index = pd.Index(req.row_ids, name="row_id")
        else:
            df.index = pd.RangeIndex(next_id["n"], next_id["n"] + len(df), name="row_id")
            next_id["n"] += len(df)
        df = df[b.spec.columns]
        s = b.score(df)
        rid = uuid.uuid4().hex[:12]
        store.log_scoring(rid, model, req.month, df, s, b.threshold)
        return ScoreResponse(
            request_id=rid,
            model=model,
            threshold=b.threshold,
            scores=s.tolist(),
            flagged=(s > b.threshold).tolist(),
        )

    @app.get("/monitor/overview")
    def overview() -> list[dict]:
        return store.query("monthly_overview").to_dict(orient="records")

    @app.get("/monitor/alerts")
    def alerts() -> list[dict]:
        if not store._has("chunk_summary"):
            return []
        return store.query("alert_log").to_dict(orient="records")

    @app.get("/monitor/realised/{as_of}")
    def realised(as_of: int) -> list[dict]:
        return store.query("realised_performance", as_of=as_of).to_dict(orient="records")

    return app


def app_from_env() -> FastAPI:
    from lfm.config import resolve
    from lfm.pipeline import load_bundle

    names = os.environ.get("LFM_MODELS", "base").split(",")
    db = os.environ.get("LFM_DB", str(resolve("data/processed/service.duckdb")))
    return create_app({n: load_bundle(n) for n in names}, Store(db))

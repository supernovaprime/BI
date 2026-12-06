from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

try:
    from .model_loader import FeatureConstructionError, ModelService
    from .schemas import HealthResponse, PredictionRequest, PredictionResponse
except ImportError:
    from model_loader import FeatureConstructionError, ModelService
    from schemas import HealthResponse, PredictionRequest, PredictionResponse

service: ModelService | None = None


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    global service
    service = ModelService()
    yield


app = FastAPI(
    title="Ghana Macro-Financial Transmission API",
    version="1.0.0",
    description=(
        "Serves the verified persistence, linear-regression, and random-forest "
        "forecasts from the Phase 3 pipeline. Inputs are mapped to the saved "
        "four-feature model contract; see /metadata for the exact mapping."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


def get_service() -> ModelService:
    if service is None:
        raise HTTPException(status_code=503, detail="Model service is not ready")
    return service


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok")


@app.get("/metadata")
def metadata() -> dict[str, object]:
    return get_service().metadata


@app.post("/predict", response_model=PredictionResponse)
def predict(payload: PredictionRequest) -> PredictionResponse:
    try:
        return get_service().predict(payload)
    except FeatureConstructionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

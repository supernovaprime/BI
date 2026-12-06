from __future__ import annotations

from pydantic import BaseModel, Field


class PredictionRequest(BaseModel):
    policy_rate: float = Field(
        ...,
        description="Current-month policy rate, used as policy_rate_lag1 for next month.",
    )
    usd_ghs: float = Field(
        ...,
        gt=0,
        description="Current-month USD/GHS mid rate, used as usd_ghs_lag1 for next month.",
    )
    inflation_lag1: float = Field(
        ...,
        description="Last month's headline inflation, y/y percent.",
    )


class PredictionResponse(BaseModel):
    persistence: float
    linear_regression: float
    random_forest: float
    input_warnings: list[str]


class HealthResponse(BaseModel):
    status: str

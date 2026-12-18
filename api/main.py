"""Serve one immutable registry version for the lifetime of a worker."""

import logging
import os
import re
from contextlib import asynccontextmanager
from secrets import compare_digest
from typing import Annotated, Literal

import pandas as pd
from fastapi import Depends, FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, ConfigDict, Field

Binary = Annotated[int, Field(ge=0, le=1)]
Days = Annotated[int, Field(ge=0, le=30)]


class Indicators(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    HighBP: Binary
    HighChol: Binary
    CholCheck: Binary
    BMI: int = Field(ge=1, le=99)
    Smoker: Binary
    Stroke: Binary
    HeartDiseaseorAttack: Binary
    PhysActivity: Binary
    Fruits: Binary
    Veggies: Binary
    HvyAlcoholConsump: Binary
    AnyHealthcare: Binary
    NoDocbcCost: Binary
    GenHlth: int = Field(ge=1, le=5)
    MentHlth: Days
    PhysHlth: Days
    DiffWalk: Binary
    Sex: Binary
    Age: int = Field(ge=1, le=13)
    Education: int = Field(ge=1, le=6)
    Income: int = Field(ge=1, le=8)


class Prediction(BaseModel):
    prediction: Literal[0, 1]
    model_version: str


def load_model(uri):
    import mlflow.pyfunc

    return mlflow.pyfunc.load_model(uri)


def create_app(loader=load_model):
    header = APIKeyHeader(name="X-API-Key", auto_error=False)
    version = os.getenv("MODEL_VERSION", "")
    key = os.getenv("API_KEY", "").encode()
    model = None
    dtypes = {}

    @asynccontextmanager
    async def lifespan(app):
        nonlocal model
        if key and re.fullmatch("[1-9][0-9]*", version) and os.getenv("MLFLOW_TRACKING_URI"):
            try:
                candidate = loader(f"models:/DiabetesRisk/{version}")
                # CDC pipelines can infer either integer or double columns.
                schema = candidate.metadata.get_input_schema()
                if schema.input_names() != list(Indicators.model_fields):
                    raise ValueError("Invalid model signature")
                dtypes.update(zip(schema.input_names(), schema.pandas_types(), strict=True))
                model = candidate
            except Exception:
                logging.error("Model unavailable or incompatible")
        yield
        model = None

    app = FastAPI(title="DiabetesRisk demo", lifespan=lifespan)

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request, exc):
        # Do not echo submitted health indicators in error responses.
        return JSONResponse({"detail": "Invalid input"}, status_code=422)

    def authorize(supplied: str | None = Depends(header)):
        if not key or not supplied or not compare_digest(supplied.encode(), key):
            raise HTTPException(401, "Invalid API key")

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/ready")
    def ready():
        if model is None:
            raise HTTPException(503, "Model unavailable")
        return {"status": "ready"}

    @app.get("/model/info", dependencies=[Depends(authorize), Depends(ready)])
    def info():
        return {"model_name": "DiabetesRisk", "model_version": version}

    @app.post("/predict", dependencies=[Depends(authorize), Depends(ready)])
    def predict(inputs: Indicators) -> Prediction:
        try:
            frame = pd.DataFrame([inputs.model_dump()]).astype(dtypes)
            result = model.predict(frame)
            if len(result) != 1 or result[0] not in (0, 1):
                raise ValueError("Expected one binary prediction")
            return Prediction(prediction=int(result[0]), model_version=version)
        except Exception:
            raise HTTPException(503, "Prediction unavailable") from None

    return app


app = create_app()

"""API interna del motor (API_DESIGN §4). Arranque:

    uvicorn ecovision_ai.app:create_app --factory --port 8080

Solo la llama el worker del backend, con un token de servicio. No publica documentación ni tiene
puertos expuestos fuera de la red interna.
"""

import hmac
import os
import time
from typing import Annotated, Any
from uuid import UUID

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from ecovision_ai.fetch import FetchFailed, ImageNotAllowed, ImageTooLarge, fetch
from ecovision_ai.quality import UnreadableImage, measure

MODEL_NAME, MODEL_VERSION = "calidad-pillow", "1"


class AnalysisIn(BaseModel):
    analysis_id: UUID
    image_url: str = Field(max_length=4096)


class ModelOut(BaseModel):
    name: str
    version: str
    dataset_version: str | None


class QualityOut(BaseModel):
    blur_score: float
    brightness: float
    width: int
    height: int
    acceptable: bool
    issues: list[str]


class DetectionOut(BaseModel):
    label: str
    confidence: float
    bbox: list[float]  # x, y, ancho, alto en fracciones de la foto


class AnalysisOut(BaseModel):
    analysis_id: UUID
    model: ModelOut
    quality: QualityOut
    detections: list[DetectionOut]
    summary: dict[str, Any] | None
    timings_ms: dict[str, int]


def create_app(token: str | None = None, allowed_origin: str | None = None) -> FastAPI:
    token = token or os.environ.get("AI_ENGINE_TOKEN", "")
    allowed_origin = allowed_origin or os.environ.get("AI_ALLOWED_IMAGE_ORIGIN", "")
    if len(token) < 16 or not allowed_origin:
        raise RuntimeError("Faltan AI_ENGINE_TOKEN (16 caracteres o más) o AI_ALLOWED_IMAGE_ORIGIN")
    expected = f"Bearer {token}".encode()

    app = FastAPI(
        title="EcoVision ai-engine",
        version="0.1.0",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/v1/analyses", response_model=AnalysisOut)
    def analyze(body: AnalysisIn, authorization: Annotated[str, Header()] = "") -> AnalysisOut:
        if not hmac.compare_digest(authorization.encode(), expected):
            raise HTTPException(401, "Token de servicio no válido")
        start = time.perf_counter()
        try:
            content = fetch(body.image_url, allowed_origin)
        except ImageNotAllowed as exc:
            raise HTTPException(400, str(exc)) from exc
        except ImageTooLarge as exc:
            raise HTTPException(422, str(exc)) from exc
        except FetchFailed as exc:
            raise HTTPException(502, "No se pudo leer la imagen del almacenamiento") from exc
        fetched = time.perf_counter()
        try:
            quality = measure(content)
        except UnreadableImage as exc:
            raise HTTPException(422, str(exc)) from exc
        done = time.perf_counter()
        # shortcut: sin detector todavía (paso 2 de F5a); el adaptador de RF-DETR (ADR-0007)
        # rellenará detections y summary, y el modelo pasará a ser el suyo.
        return AnalysisOut(
            analysis_id=body.analysis_id,
            model=ModelOut(name=MODEL_NAME, version=MODEL_VERSION, dataset_version=None),
            quality=QualityOut(
                blur_score=quality.blur_score,
                brightness=quality.brightness,
                width=quality.width,
                height=quality.height,
                acceptable=quality.acceptable,
                issues=list(quality.issues),
            ),
            detections=[],
            summary=None,
            timings_ms={
                "fetch": round((fetched - start) * 1000),
                "analysis": round((done - fetched) * 1000),
            },
        )

    return app

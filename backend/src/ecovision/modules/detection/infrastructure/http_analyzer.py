"""Cliente del ai-engine (API_DESIGN §4) con la biblioteca estándar."""

import json
import urllib.error
import urllib.request
from uuid import UUID

from ecovision.modules.detection.domain.model import (
    AnalysisResult,
    Detection,
    EngineUnavailable,
    ImageRejected,
    InvalidAnalysis,
)

MAX_RESPONSE_BYTES = 1_000_000


class HttpImageAnalyzer:
    def __init__(self, base_url: str, token: str, timeout_s: float = 30.0) -> None:
        self._url = f"{base_url.rstrip('/')}/v1/analyses"
        self._token = token
        self._timeout = timeout_s

    def analyze(self, analysis_id: UUID, image_url: str) -> AnalysisResult:
        request = urllib.request.Request(  # noqa: S310 - URL fija de configuración
            self._url,
            data=json.dumps({"analysis_id": str(analysis_id), "image_url": image_url}).encode(),
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {self._token}"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self._timeout) as response:  # noqa: S310
                data = json.loads(response.read(MAX_RESPONSE_BYTES))
        except urllib.error.HTTPError as exc:
            if exc.code == 422:
                raise ImageRejected("El motor no pudo leer la foto") from exc
            raise EngineUnavailable(f"El ai-engine respondió {exc.code}") from exc
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            raise EngineUnavailable(f"El ai-engine no responde: {exc}") from exc
        try:
            detections = []
            for d in data["detections"]:
                x, y, w, h = (float(v) for v in d["bbox"])
                detections.append(Detection(str(d["label"]), float(d["confidence"]), (x, y, w, h)))
            model = data["model"]
            return AnalysisResult(
                model_name=str(model["name"]),
                model_version=str(model["version"]),
                dataset_version=model.get("dataset_version"),
                quality=dict(data["quality"]),
                detections=tuple(detections),
                summary=data.get("summary"),
            )
        except (KeyError, TypeError, ValueError, InvalidAnalysis) as exc:
            # Otra versión del contrato: se reintenta y queda en el outbox para revisarlo.
            raise EngineUnavailable("Respuesta del ai-engine con otro formato") from exc

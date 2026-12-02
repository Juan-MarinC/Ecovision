"""Motor de IA: métricas de calidad y contrato HTTP (API_DESIGN §4) contra un almacenamiento
simulado con un servidor HTTP local."""

import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageFilter

from ecovision_ai import quality
from ecovision_ai.app import create_app

TOKEN = "token-de-prueba-123456"  # noqa: S105 - token sintético de test


def jpeg(img: Image.Image) -> bytes:
    out = BytesIO()
    img.convert("RGB").save(out, "JPEG", quality=90)
    return out.getvalue()


SHARP = jpeg(Image.effect_noise((1200, 900), 60))
BLURRED = jpeg(Image.effect_noise((1200, 900), 60).filter(ImageFilter.GaussianBlur(6)))
DARK = jpeg(Image.effect_noise((1200, 900), 60).point(lambda v: v // 6))
SMALL = jpeg(Image.effect_noise((400, 300), 60))


def test_quality_flags_blurry_dark_and_small_photos() -> None:
    assert quality.measure(SHARP).issues == ()
    assert quality.measure(SHARP).acceptable
    assert quality.measure(BLURRED).issues == ("BLURRY",)
    assert "DARK" in quality.measure(DARK).issues
    assert quality.measure(SMALL).issues == ("SMALL",)
    q = quality.measure(SHARP)
    assert (q.width, q.height) == (1200, 900) and 0 < q.brightness < 1


def test_quality_rejects_non_images_and_oversized_ones(monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(quality.UnreadableImage):
        quality.measure(b"no soy una imagen")
    monkeypatch.setattr(quality, "MAX_PIXELS", 1000)
    with pytest.raises(quality.UnreadableImage):
        quality.measure(SHARP)


@pytest.fixture
def storage() -> Iterator[str]:
    """Almacenamiento simulado: /ok.jpg es una foto, /texto.jpg no lo es."""
    files = {"/ok.jpg": SHARP, "/texto.jpg": b"hola"}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802 - nombre impuesto por http.server
            body = files.get(self.path.split("?")[0])
            self.send_response(200 if body else 404)
            self.end_headers()
            self.wfile.write(body or b"")

        def log_message(self, *args: object) -> None:
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()


def call(client: TestClient, url: str, token: str = TOKEN) -> object:
    return client.post(
        "/v1/analyses",
        json={"analysis_id": str(uuid4()), "image_url": url},
        headers={"Authorization": f"Bearer {token}"},
    )


def test_analysis_follows_the_contract(storage: str) -> None:
    client = TestClient(create_app(TOKEN, storage))
    analysis_id = str(uuid4())
    r = client.post(
        "/v1/analyses",
        json={"analysis_id": analysis_id, "image_url": f"{storage}/ok.jpg?X-Amz-Signature=x"},
        headers={"Authorization": f"Bearer {TOKEN}"},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["analysis_id"] == analysis_id
    assert body["model"] == {"name": "calidad-pillow", "version": "1", "dataset_version": None}
    assert body["quality"]["acceptable"] is True and body["quality"]["issues"] == []
    assert body["detections"] == [] and body["summary"] is None
    assert set(body["timings_ms"]) == {"fetch", "analysis"}


def test_analysis_refuses_bad_tokens_other_hosts_and_bad_images(storage: str) -> None:
    client = TestClient(create_app(TOKEN, storage))
    assert call(client, f"{storage}/ok.jpg", "otro-token-cualquiera").status_code == 401  # type: ignore[attr-defined]
    # Solo el almacenamiento propio: ni otro host ni el truco de usuario@host.
    for url in ("http://example.org/ok.jpg", f"{storage}@example.org/ok.jpg", "file:///etc/passwd"):
        assert call(client, url).status_code == 400, url  # type: ignore[attr-defined]
    assert call(client, f"{storage}/texto.jpg").status_code == 422  # type: ignore[attr-defined]
    assert call(client, f"{storage}/no-existe.jpg").status_code == 502  # type: ignore[attr-defined]
    assert client.get("/health").json() == {"status": "ok"}


def test_engine_will_not_start_without_configuration() -> None:
    with pytest.raises(RuntimeError):
        create_app("corto", "http://storage:8333")

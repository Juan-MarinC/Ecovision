"""Errores HTTP en formato RFC 9457 (application/problem+json), con textos comprensibles para el
ciudadano (API_DESIGN §1)."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from ecovision.shared.kernel import DomainError

PROBLEM_JSON = "application/problem+json"

# code -> (status HTTP, título visible)
_KNOWN: dict[str, tuple[int, str]] = {
    "OUTSIDE_TERRITORY": (404, "La ubicación está fuera de las zonas registradas"),
    "NOT_FOUND": (404, "No encontramos lo que buscas"),
    "INVALID_COORDINATES": (422, "La ubicación no es válida"),
}


def _problem(status: int, code: str, title: str, detail: str, **extra: object) -> JSONResponse:
    body = {
        "type": "about:blank",
        "title": title,
        "status": status,
        "code": code,
        "detail": detail,
        **extra,
    }
    return JSONResponse(body, status_code=status, media_type=PROBLEM_JSON)


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(DomainError)
    async def domain_error(_: Request, exc: DomainError) -> JSONResponse:
        status, title = _KNOWN.get(exc.code, (422, "No pudimos procesar la solicitud"))
        return _problem(status, exc.code, title, str(exc))

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        errors = [
            {"field": ".".join(str(p) for p in e["loc"][1:]), "code": e["type"]}
            for e in exc.errors()
        ]
        return _problem(
            422,
            "VALIDATION_ERROR",
            "Revisa los datos enviados",
            "Algunos campos no son válidos",
            errors=errors,
        )

"""Errores HTTP en formato RFC 9457 (application/problem+json), con textos comprensibles para el
ciudadano (API_DESIGN §1)."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from ecovision.shared.anti_abuse import RateLimited
from ecovision.shared.kernel import DomainError

PROBLEM_JSON = "application/problem+json"

# code -> (status HTTP, título visible)
_KNOWN: dict[str, tuple[int, str]] = {
    "OUTSIDE_TERRITORY": (404, "La ubicación está fuera de las zonas registradas"),
    "NOT_FOUND": (404, "No encontramos lo que buscas"),
    "INVALID_COORDINATES": (422, "La ubicación no es válida"),
    "INVALID_CREDENTIALS": (
        401,
        "Correo o contraseña incorrectos, o la cuenta está bloqueada temporalmente",
    ),
    "NOT_AUTHENTICATED": (401, "Inicia sesión para continuar"),
    "CSRF_FAILED": (403, "No pudimos verificar la solicitud. Recarga la página"),
    "FORBIDDEN": (403, "No tienes permiso para esta acción"),
    "INVALID_EMAIL": (422, "El correo electrónico no es válido"),
    "WEAK_PASSWORD": (422, "La contraseña no cumple los requisitos"),
    "EMAIL_ALREADY_REGISTERED": (409, "Ya existe un usuario con ese correo"),
    "INVALID_ROLE_ASSIGNMENT": (422, "La asignación de rol no es válida"),
    "MFA_REQUIRED": (401, "Falta el código del segundo factor"),
    "MFA_INVALID": (401, "El código del segundo factor no es válido"),
    "MFA_ENROLLMENT_REQUIRED": (403, "Configura el segundo factor para continuar"),
    "MFA_ENROLLMENT_ERROR": (422, "No pudimos configurar el segundo factor"),
    "RATE_LIMITED": (429, "Demasiadas solicitudes seguidas"),
    "UNSUPPORTED_MEDIA_TYPE": (415, "Solo se aceptan fotos JPEG, PNG o WebP"),
    "FILE_TOO_LARGE": (413, "La foto es demasiado grande"),
    "INVALID_IMAGE": (422, "No pudimos leer la foto"),
    "OUT_OF_COVERAGE": (422, "Por ahora no recibimos reportes en esta zona"),
    "CATEGORY_INACTIVE": (422, "Elige una de las opciones disponibles"),
    "INVALID_REPORT": (422, "Revisa los datos del reporte"),
    "INVALID_REPORTER_TOKEN": (403, "No pudimos confirmar que este reporte es tuyo"),
    "REPORT_CLOSED": (409, "Este reporte ya fue revisado"),
    "IDEMPOTENCY_CONFLICT": (409, "Este envío ya se hizo con otros datos"),
    "INVALID_TRANSITION": (409, "Esta acción no aplica al estado actual"),
    "VERSION_CONFLICT": (412, "Alguien más cambió este elemento. Recarga y vuelve a intentar"),
    "PRECONDITION_REQUIRED": (428, "Falta la versión del elemento (If-Match)"),
    "INVALID_CURSOR": (422, "La paginación no es válida"),
    "INVALID_INTERVENTION": (422, "Revisa los datos de la intervención"),
    "MISSING_AFTER_PHOTO": (422, "Falta la foto de después"),
    "INVALID_VERIFICATION": (422, "La verificación no cumple los requisitos"),
    "INVALID_MAP_QUERY": (422, "Revisa los filtros del mapa"),
    "TARGET_NOT_VALIDATABLE": (409, "Este lugar ya no necesita confirmaciones"),
    "ALREADY_VALIDATED_RECENTLY": (429, "Ya confirmaste esto hace poco"),
    "INVALID_VALIDATION": (422, "Revisa tu confirmación"),
    "INVALID_BLUR_REGION": (422, "Revisa las zonas a desenfocar"),
    "PASSWORD_CHANGE_REQUIRED": (403, "Cambia la contraseña temporal para continuar"),
    "INVALID_CURRENT_PASSWORD": (422, "La contraseña actual no es correcta"),
    "STAFF_CHANGE_NOT_ALLOWED": (409, "Ese cambio no está permitido"),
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
        response = _problem(status, exc.code, title, str(exc))
        if isinstance(exc, RateLimited):
            response.headers["Retry-After"] = str(exc.retry_after_s)
        return response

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

class DomainError(Exception):
    """Violación de una regla de negocio. `code` es estable para que la API lo traduzca."""

    code = "DOMAIN_ERROR"


class NotFoundError(DomainError):
    code = "NOT_FOUND"


class InvalidStatusTransition(DomainError):
    code = "INVALID_TRANSITION"


class VersionConflict(DomainError):
    """Otro usuario modificó el recurso desde que se leyó (concurrencia optimista, If-Match)."""

    code = "VERSION_CONFLICT"

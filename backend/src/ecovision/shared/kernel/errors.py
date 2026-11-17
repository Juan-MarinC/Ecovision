class DomainError(Exception):
    """Violación de una regla de negocio. `code` es estable para que la API lo traduzca."""

    code = "DOMAIN_ERROR"


class NotFoundError(DomainError):
    code = "NOT_FOUND"

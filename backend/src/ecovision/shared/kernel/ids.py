import uuid


def new_id() -> uuid.UUID:
    """UUIDv7 (ordenable por tiempo), generado en el dominio y no en la base de datos."""
    return uuid.uuid7()

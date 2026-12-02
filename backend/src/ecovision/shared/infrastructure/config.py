from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración por variables de entorno. En local se lee de .env (raíz o backend/)."""

    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore")

    database_url: SecretStr
    migrator_database_url: SecretStr | None = None
    # [H] Distancia máxima para asignar un punto que cae en un hueco entre polígonos.
    territory_gap_tolerance_m: float = 25.0
    # Sal para seudonimizar IPs y dispositivos (HMAC). Secreta y distinta por entorno.
    # shortcut: sal fija, sin rotación; rotarla periódicamente antes del piloto (G4).
    hash_salt: SecretStr
    # Clave del cifrado del secreto TOTP en reposo (AES-256-GCM). Cambiarla invalida los TOTP.
    mfa_encryption_key: SecretStr
    # Solo se desactiva en desarrollo local sobre http (la cookie Secure exige https).
    session_cookie_secure: bool = True
    # Almacenamiento de objetos S3-compatible (ADR-0006).
    s3_endpoint_url: str = "http://127.0.0.1:8333"
    s3_access_key: SecretStr
    s3_secret_key: SecretStr
    media_private_bucket: str = "media-private"
    # Lectura pública anónima (infra/seaweedfs/entrypoint.sh): teselas del mapa base y versiones
    # públicas de fotos aprobadas. El proxy los sirve en /<bucket>/… (solo GET y HEAD).
    tiles_bucket: str = "tiles"
    media_public_bucket: str = "media-public"
    # [H] Tamaño de la celda para la ubicación pública aproximada (Q-15 pendiente).
    public_location_cell_m: float = 50.0
    # Motor de IA (ADR-0003); solo lo usa el worker. Sin URL no se analizan fotos: los eventos
    # esperan en el outbox y se procesan cuando se configure.
    ai_engine_url: str | None = None
    ai_engine_token: SecretStr | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]  # valores obligatorios vienen del entorno

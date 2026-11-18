"""Cableado del módulo identity: una transacción por operación."""

from dataclasses import dataclass

from sqlalchemy import Engine

from ecovision.modules.identity.application.use_cases import (
    Authenticate,
    AuthenticatedSession,
    Login,
    LoginResult,
    Logout,
)
from ecovision.modules.identity.domain.model import InvalidCredentials
from ecovision.modules.identity.infrastructure.argon2_hasher import Argon2Hasher
from ecovision.modules.identity.infrastructure.postgres_repositories import (
    PostgresSessionRepository,
    PostgresStaffUserRepository,
)
from ecovision.shared.anti_abuse import LOGIN_PER_IP, enforce
from ecovision.shared.infrastructure.audit_sql import SqlAuditLog
from ecovision.shared.infrastructure.pseudonymize import pseudonymize
from ecovision.shared.infrastructure.rate_counter_sql import SqlRateCounter
from ecovision.shared.kernel import Clock, SystemClock


@dataclass
class SqlIdentityGateway:
    engine: Engine
    salt: bytes
    hasher: Argon2Hasher
    clock: Clock = SystemClock()

    def login(
        self, email: str, password: str, ip: str | None, user_agent: str | None
    ) -> LoginResult:
        ip_hash = pseudonymize(ip, self.salt)
        # Sin IP conocida no se usa un contador compartido (un atacante bloquearía a todos):
        # se limita por cuenta. Detrás de un proxy la IP real la fija uvicorn (--proxy-headers).
        subject = ip_hash or pseudonymize(f"email:{email.strip().lower()}", self.salt)
        assert subject is not None
        # Transacción propia: el intento cuenta aunque el login falle (API_DESIGN §5).
        with self.engine.begin() as conn:
            enforce(SqlRateCounter(conn), LOGIN_PER_IP, subject.hex(), self.clock.now())
        with self.engine.connect() as conn:
            use_case = Login(
                PostgresStaffUserRepository(conn),
                PostgresSessionRepository(conn),
                self.hasher,
                SqlAuditLog(conn),
                self.clock,
            )
            try:
                result = use_case.execute(email, password, ip_hash, user_agent)
            except InvalidCredentials:
                # El contador de fallos (bloqueo) y la auditoría deben persistir aunque falle.
                conn.commit()
                raise
            conn.commit()
            return result

    def authenticate(
        self, session_token: str | None, csrf_token: str | None, mutating: bool
    ) -> AuthenticatedSession:
        with self.engine.begin() as conn:
            return Authenticate(
                PostgresSessionRepository(conn), PostgresStaffUserRepository(conn), self.clock
            ).execute(session_token, csrf_token, mutating)

    def logout(self, session: AuthenticatedSession) -> None:
        with self.engine.begin() as conn:
            Logout(PostgresSessionRepository(conn), SqlAuditLog(conn), self.clock).execute(session)

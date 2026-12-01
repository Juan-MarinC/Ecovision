"""Cableado del módulo identity: una transacción por operación."""

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import Connection, Engine

from ecovision.modules.geospatial.infrastructure.postgis_repository import (
    PostgisTerritoryRepository,
)
from ecovision.modules.identity.api.staff_router import TerritoryOption
from ecovision.modules.identity.application.ports import StaffMember
from ecovision.modules.identity.application.staff import ChangeOwnPassword, ManageStaff
from ecovision.modules.identity.application.use_cases import (
    Authenticate,
    AuthenticatedSession,
    ConfirmMfaEnrollment,
    Login,
    LoginResult,
    Logout,
    MfaSetup,
    StartMfaEnrollment,
)
from ecovision.modules.identity.domain.model import (
    InvalidCredentials,
    InvalidCurrentPassword,
    Permission,
    RoleAssignment,
)
from ecovision.modules.identity.infrastructure.aes_cipher import AesGcmCipher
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
    cipher: AesGcmCipher
    clock: Clock = SystemClock()

    def login(
        self,
        email: str,
        password: str,
        ip: str | None,
        user_agent: str | None,
        totp_code: str | None = None,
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
                self.cipher,
            )
            try:
                result = use_case.execute(email, password, ip_hash, user_agent, totp_code)
            except InvalidCredentials:
                # El contador de fallos (bloqueo) y la auditoría deben persistir aunque falle.
                conn.commit()
                raise
            conn.commit()
            return result

    def authenticate(
        self,
        session_token: str | None,
        csrf_token: str | None,
        mutating: bool,
        allow_account_setup: bool = False,
    ) -> AuthenticatedSession:
        with self.engine.begin() as conn:
            return Authenticate(
                PostgresSessionRepository(conn), PostgresStaffUserRepository(conn), self.clock
            ).execute(session_token, csrf_token, mutating, allow_account_setup)

    def start_mfa(self, session: AuthenticatedSession) -> MfaSetup:
        with self.engine.begin() as conn:
            return StartMfaEnrollment(PostgresStaffUserRepository(conn), self.cipher).execute(
                session
            )

    def confirm_mfa(self, session: AuthenticatedSession, code: str) -> None:
        with self.engine.begin() as conn:
            ConfirmMfaEnrollment(
                PostgresStaffUserRepository(conn),
                PostgresSessionRepository(conn),
                self.cipher,
                SqlAuditLog(conn),
                self.clock,
            ).execute(session, code)

    def logout(self, session: AuthenticatedSession) -> None:
        with self.engine.begin() as conn:
            Logout(PostgresSessionRepository(conn), SqlAuditLog(conn), self.clock).execute(session)

    def change_password(self, session: AuthenticatedSession, current: str, new: str) -> None:
        with self.engine.connect() as conn:
            use_case = ChangeOwnPassword(
                PostgresStaffUserRepository(conn),
                PostgresSessionRepository(conn),
                self.hasher,
                SqlAuditLog(conn),
                self.clock,
            )
            try:
                use_case.execute(session, current, new)
            except InvalidCurrentPassword:
                conn.commit()  # el fallo cuenta para el bloqueo aunque la petición falle
                raise
            conn.commit()


@dataclass
class SqlStaffGateway:
    """Gestión del personal (solo ADMIN): una transacción por operación."""

    engine: Engine
    hasher: Argon2Hasher
    clock: Clock = SystemClock()

    def _manage(self, conn: Connection) -> ManageStaff:
        return ManageStaff(
            PostgresStaffUserRepository(conn),
            PostgresSessionRepository(conn),
            self.hasher,
            SqlAuditLog(conn),
            self.clock,
        )

    def members(self, session: AuthenticatedSession) -> list[StaffMember]:
        with self.engine.connect() as conn:
            return self._manage(conn).members(session.principal)

    def territories(self, session: AuthenticatedSession) -> list[TerritoryOption]:
        session.principal.require(Permission.USER_MANAGE)
        with self.engine.connect() as conn:
            return [
                TerritoryOption(id=t.id, level=t.level, name=t.name, parent_id=t.parent_id)
                for t in PostgisTerritoryRepository(conn).scope_options()
            ]

    def create(
        self,
        session: AuthenticatedSession,
        email: str,
        display_name: str | None,
        assignment: RoleAssignment,
    ) -> tuple[UUID, str]:
        with self.engine.begin() as conn:
            new = self._manage(conn).create(session.principal, email, display_name, assignment)
            return new.user_id, new.temporary_password

    def set_active(self, session: AuthenticatedSession, user_id: UUID, active: bool) -> None:
        with self.engine.begin() as conn:
            self._manage(conn).set_active(session.principal, user_id, active)

    def grant(
        self, session: AuthenticatedSession, user_id: UUID, assignment: RoleAssignment
    ) -> UUID:
        with self.engine.begin() as conn:
            return self._manage(conn).grant(session.principal, user_id, assignment)

    def revoke(self, session: AuthenticatedSession, user_id: UUID, assignment_id: UUID) -> None:
        with self.engine.begin() as conn:
            self._manage(conn).revoke(session.principal, user_id, assignment_id)

    def reset_password(self, session: AuthenticatedSession, user_id: UUID) -> str:
        with self.engine.begin() as conn:
            return self._manage(conn).reset_password(session.principal, user_id)

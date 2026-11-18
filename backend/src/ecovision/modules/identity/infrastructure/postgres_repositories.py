from datetime import datetime
from uuid import UUID

from sqlalchemy import Connection, text

from ecovision.modules.identity.application.ports import SessionRecord, StaffUserRecord
from ecovision.modules.identity.domain.model import Email, Role, RoleAssignment
from ecovision.shared.kernel import new_id

_USER_BY_EMAIL = """SELECT id, email::text AS email, password_hash, status = 'ACTIVE' AS active,
                           failed_logins, locked_until, mfa_secret_enc, mfa_last_step
                    FROM identity.users WHERE email = :email"""
_USER_BY_EMAIL_LOCKED = _USER_BY_EMAIL + " FOR UPDATE"  # noqa: S608 - solo literales constantes


def _as_bytes(value: object) -> bytes | None:
    return bytes(value) if isinstance(value, bytes | memoryview) else None  # psycopg: memoryview


class PostgresStaffUserRepository:
    def __init__(self, connection: Connection) -> None:
        self._conn = connection

    def by_email(self, email: Email, *, for_update: bool = False) -> StaffUserRecord | None:
        query = _USER_BY_EMAIL_LOCKED if for_update else _USER_BY_EMAIL
        row = self._conn.execute(text(query), {"email": email.value}).one_or_none()
        if row is None:
            return None
        values = dict(row._mapping)
        values["mfa_secret_enc"] = _as_bytes(values["mfa_secret_enc"])
        return StaffUserRecord(**values)

    def add(
        self,
        user_id: UUID,
        email: Email,
        password_hash: str,
        display_name: str | None,
        now: datetime,
    ) -> None:
        self._conn.execute(
            text("""INSERT INTO identity.users (id, email, password_hash, display_name, created_at)
                    VALUES (:id, :email, :hash, :name, :now)"""),
            {
                "id": user_id,
                "email": email.value,
                "hash": password_hash,
                "name": display_name,
                "now": now,
            },
        )

    def record_login_failure(
        self, user_id: UUID, failures: int, locked_until: datetime | None
    ) -> None:
        self._conn.execute(
            text("""UPDATE identity.users SET failed_logins = :f, locked_until = :until
                    WHERE id = :id"""),
            {"f": failures, "until": locked_until, "id": user_id},
        )

    def mfa_state(self, user_id: UUID) -> tuple[bytes | None, bytes | None, int | None]:
        row = self._conn.execute(
            text("""SELECT mfa_secret_enc, mfa_pending_enc, mfa_last_step FROM identity.users
                    WHERE id = :id FOR UPDATE"""),
            {"id": user_id},
        ).one()
        return _as_bytes(row.mfa_secret_enc), _as_bytes(row.mfa_pending_enc), row.mfa_last_step

    def set_mfa_pending(self, user_id: UUID, encrypted: bytes) -> None:
        self._conn.execute(
            text("UPDATE identity.users SET mfa_pending_enc = :e WHERE id = :id"),
            {"e": encrypted, "id": user_id},
        )

    def enable_mfa(self, user_id: UUID, encrypted: bytes, step: int) -> None:
        self._conn.execute(
            text("""UPDATE identity.users
                    SET mfa_secret_enc = :e, mfa_pending_enc = NULL, mfa_last_step = :s
                    WHERE id = :id"""),
            {"e": encrypted, "s": step, "id": user_id},
        )

    def record_mfa_step(self, user_id: UUID, step: int) -> None:
        self._conn.execute(
            text("UPDATE identity.users SET mfa_last_step = :s WHERE id = :id"),
            {"s": step, "id": user_id},
        )

    def reset_mfa(self, email: Email) -> UUID | None:
        return self._conn.execute(
            text("""UPDATE identity.users
                    SET mfa_secret_enc = NULL, mfa_pending_enc = NULL, mfa_last_step = NULL
                    WHERE email = :e RETURNING id"""),
            {"e": email.value},
        ).scalar_one_or_none()

    def record_login_success(self, user_id: UUID, now: datetime, new_hash: str | None) -> None:
        self._conn.execute(
            text("""UPDATE identity.users
                    SET failed_logins = 0, locked_until = NULL, last_login_at = :now,
                        password_hash = COALESCE(:hash, password_hash)
                    WHERE id = :id"""),
            {"now": now, "hash": new_hash, "id": user_id},
        )

    def active_assignments(self, user_id: UUID) -> tuple[RoleAssignment, ...]:
        rows = self._conn.execute(
            text("""SELECT role_code, territory_id, organization_id FROM identity.user_roles
                    WHERE user_id = :id AND revoked_at IS NULL"""),
            {"id": user_id},
        ).all()
        return tuple(
            RoleAssignment(Role(r.role_code), r.territory_id, r.organization_id) for r in rows
        )

    def add_assignment(
        self, user_id: UUID, assignment: RoleAssignment, granted_by: UUID | None, now: datetime
    ) -> None:
        self._conn.execute(
            text("""INSERT INTO identity.user_roles
                      (id, user_id, role_code, territory_id, organization_id,
                       granted_by, granted_at)
                    VALUES (:id, :user, :role, :territory, :org, :by, :now)"""),
            {
                "id": new_id(),
                "user": user_id,
                "role": assignment.role.value,
                "territory": assignment.territory_id,
                "org": assignment.organization_id,
                "by": granted_by,
                "now": now,
            },
        )


class PostgresSessionRepository:
    def __init__(self, connection: Connection) -> None:
        self._conn = connection

    def add(
        self,
        *,
        session_id: UUID,
        user_id: UUID,
        token_hash: bytes,
        csrf_token_hash: bytes,
        now: datetime,
        expires_at: datetime,
        ip_hash: bytes | None,
        user_agent: str | None,
        mfa_verified: bool = False,
    ) -> None:
        self._conn.execute(
            text("""INSERT INTO identity.sessions
                      (id, user_id, token_hash, csrf_token_hash, created_at, last_seen_at,
                       expires_at, ip_hash, user_agent, mfa_verified)
                    VALUES (:id, :user, :token, :csrf, :now, :now, :expires, :ip, :ua, :mfa)"""),
            {
                "id": session_id,
                "user": user_id,
                "token": token_hash,
                "csrf": csrf_token_hash,
                "now": now,
                "expires": expires_at,
                "ip": ip_hash,
                "ua": user_agent[:300] if user_agent else None,
                "mfa": mfa_verified,
            },
        )

    def by_token_hash(self, token_hash: bytes) -> SessionRecord | None:
        row = self._conn.execute(
            text("""SELECT s.id, s.user_id, u.email::text AS email,
                           u.status = 'ACTIVE' AS user_active, s.csrf_token_hash,
                           s.last_seen_at, s.expires_at, s.revoked_at IS NOT NULL AS revoked,
                           s.mfa_verified
                    FROM identity.sessions s JOIN identity.users u ON u.id = s.user_id
                    WHERE s.token_hash = :token"""),
            {"token": token_hash},
        ).one_or_none()
        if row is None:
            return None
        values = dict(row._mapping)
        values["csrf_token_hash"] = bytes(values["csrf_token_hash"])
        return SessionRecord(**values)

    def touch(self, session_id: UUID, now: datetime) -> None:
        self._conn.execute(
            text("UPDATE identity.sessions SET last_seen_at = :now WHERE id = :id"),
            {"now": now, "id": session_id},
        )

    def mark_mfa_verified(self, session_id: UUID) -> None:
        self._conn.execute(
            text("UPDATE identity.sessions SET mfa_verified = true WHERE id = :id"),
            {"id": session_id},
        )

    def revoke_all_except(self, user_id: UUID, keep: UUID | None, now: datetime) -> None:
        self._conn.execute(
            text("""UPDATE identity.sessions SET revoked_at = :now
                    WHERE user_id = :u AND revoked_at IS NULL
                      AND (CAST(:keep AS uuid) IS NULL OR id <> CAST(:keep AS uuid))"""),
            {"now": now, "u": user_id, "keep": keep},
        )

    def revoke(self, session_id: UUID, now: datetime) -> None:
        self._conn.execute(
            text("""UPDATE identity.sessions SET revoked_at = :now
                    WHERE id = :id AND revoked_at IS NULL"""),
            {"now": now, "id": session_id},
        )

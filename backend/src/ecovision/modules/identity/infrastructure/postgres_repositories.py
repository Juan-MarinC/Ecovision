from datetime import datetime
from uuid import UUID

from sqlalchemy import Connection, text

from ecovision.modules.identity.application.ports import (
    AssignmentView,
    SessionRecord,
    StaffMember,
    StaffUserRecord,
)
from ecovision.modules.identity.domain.model import Email, Role, RoleAssignment
from ecovision.shared.kernel import new_id

_USER = """SELECT id, email::text AS email, password_hash, status = 'ACTIVE' AS active,
                  failed_logins, locked_until, mfa_secret_enc, mfa_last_step,
                  password_change_required
           FROM identity.users"""
# Solo literales constantes: ningún dato del usuario entra en el texto SQL.
_USER_BY_EMAIL = _USER + " WHERE email = :email"
_USER_BY_EMAIL_LOCKED = _USER_BY_EMAIL + " FOR UPDATE"
_USER_BY_ID = _USER + " WHERE id = :id"
_USER_BY_ID_LOCKED = _USER_BY_ID + " FOR UPDATE"


def _as_bytes(value: object) -> bytes | None:
    return bytes(value) if isinstance(value, bytes | memoryview) else None  # psycopg: memoryview


class PostgresStaffUserRepository:
    def __init__(self, connection: Connection) -> None:
        self._conn = connection

    def by_email(self, email: Email, *, for_update: bool = False) -> StaffUserRecord | None:
        query = _USER_BY_EMAIL_LOCKED if for_update else _USER_BY_EMAIL
        return self._record(query, {"email": email.value})

    def by_id(self, user_id: UUID, *, for_update: bool = False) -> StaffUserRecord | None:
        return self._record(_USER_BY_ID_LOCKED if for_update else _USER_BY_ID, {"id": user_id})

    def _record(self, query: str, params: dict[str, object]) -> StaffUserRecord | None:
        row = self._conn.execute(text(query), params).one_or_none()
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
        password_change_required: bool = False,
    ) -> None:
        self._conn.execute(
            text("""INSERT INTO identity.users
                      (id, email, password_hash, display_name, created_at, password_change_required)
                    VALUES (:id, :email, :hash, :name, :now, :change)"""),
            {
                "id": user_id,
                "email": email.value,
                "hash": password_hash,
                "name": display_name,
                "now": now,
                "change": password_change_required,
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
    ) -> UUID:
        assignment_id = new_id()
        self._conn.execute(
            text("""INSERT INTO identity.user_roles
                      (id, user_id, role_code, territory_id, organization_id,
                       granted_by, granted_at)
                    VALUES (:id, :user, :role, :territory, :org, :by, :now)"""),
            {
                "id": assignment_id,
                "user": user_id,
                "role": assignment.role.value,
                "territory": assignment.territory_id,
                "org": assignment.organization_id,
                "by": granted_by,
                "now": now,
            },
        )
        return assignment_id

    # --- Gestión del personal ----------------------------------------------------------------

    def list_staff(self) -> list[StaffMember]:
        users = self._conn.execute(
            text("""SELECT id, email::text AS email, display_name, status = 'ACTIVE' AS active,
                           mfa_secret_enc IS NOT NULL AS mfa_enabled, password_change_required,
                           created_at, last_login_at
                    FROM identity.users ORDER BY status, email""")
        ).all()
        roles = self._conn.execute(
            text("""SELECT ur.id, ur.user_id, ur.role_code, ur.territory_id, ur.organization_id,
                           t.name AS territory_name, o.name AS organization_name
                    FROM identity.user_roles ur
                    LEFT JOIN geo.territories t ON t.id = ur.territory_id
                    LEFT JOIN identity.organizations o ON o.id = ur.organization_id
                    WHERE ur.revoked_at IS NULL ORDER BY ur.granted_at""")
        ).all()
        by_user: dict[UUID, list[AssignmentView]] = {}
        for r in roles:
            assignment = RoleAssignment(Role(r.role_code), r.territory_id, r.organization_id)
            by_user.setdefault(r.user_id, []).append(
                AssignmentView(r.id, assignment, r.territory_name, r.organization_name)
            )
        return [
            StaffMember(**dict(u._mapping), assignments=tuple(by_user.get(u.id, ()))) for u in users
        ]

    def active_assignment(self, user_id: UUID, assignment_id: UUID) -> RoleAssignment | None:
        row = self._conn.execute(
            text("""SELECT role_code, territory_id, organization_id FROM identity.user_roles
                    WHERE id = :a AND user_id = :u AND revoked_at IS NULL FOR UPDATE"""),
            {"a": assignment_id, "u": user_id},
        ).one_or_none()
        if row is None:
            return None
        return RoleAssignment(Role(row.role_code), row.territory_id, row.organization_id)

    def revoke_assignment(self, assignment_id: UUID, now: datetime) -> None:
        self._conn.execute(
            text("UPDATE identity.user_roles SET revoked_at = :now WHERE id = :id"),
            {"now": now, "id": assignment_id},
        )

    def active_admin_ids(self) -> set[UUID]:
        # FOR UPDATE: dos ADMIN quitándose el rol a la vez no pueden dejar el panel sin ninguno.
        rows = self._conn.execute(
            text("""SELECT u.id FROM identity.users u
                    JOIN identity.user_roles ur ON ur.user_id = u.id
                    WHERE u.status = 'ACTIVE' AND ur.role_code = 'ADMIN' AND ur.revoked_at IS NULL
                    FOR UPDATE OF u""")
        ).all()
        return {r.id for r in rows}

    def set_active(self, user_id: UUID, active: bool) -> None:
        self._conn.execute(
            text("UPDATE identity.users SET status = :s WHERE id = :id"),
            {"s": "ACTIVE" if active else "DISABLED", "id": user_id},
        )

    def set_password(self, user_id: UUID, password_hash: str, change_required: bool) -> None:
        self._conn.execute(
            text("""UPDATE identity.users
                    SET password_hash = :h, password_change_required = :c,
                        failed_logins = 0, locked_until = NULL
                    WHERE id = :id"""),
            {"h": password_hash, "c": change_required, "id": user_id},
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
                           s.mfa_verified, u.password_change_required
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

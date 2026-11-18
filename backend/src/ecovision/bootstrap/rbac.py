"""RBAC territorial compartido por los gateways del panel (ARCHITECTURE §9)."""

from uuid import UUID

from sqlalchemy import Connection

from ecovision.modules.geospatial.infrastructure.postgis_repository import (
    PostgisTerritoryRepository,
)
from ecovision.modules.identity.application.use_cases import AuthenticatedSession
from ecovision.modules.identity.domain.model import ROLE_PERMISSIONS, Forbidden, Permission


def territory_scope(
    conn: Connection, session: AuthenticatedSession, permission: Permission
) -> list[UUID] | None:
    """Territorios que el usuario puede ver con ese permiso; None = todos (alcance global)."""
    roots: list[UUID] = []
    for a in session.principal.assignments:
        if permission not in ROLE_PERMISSIONS[a.role] or a.organization_id is not None:
            continue
        if a.territory_id is None:
            return None
        roots.append(a.territory_id)
    if not roots:
        raise Forbidden("No tienes permiso para ver estos elementos")
    return PostgisTerritoryRepository(conn).descendant_ids(roots)


def require_in_territory(
    conn: Connection,
    session: AuthenticatedSession,
    permission: Permission,
    territory_id: UUID,
    organization_id: UUID | None = None,
) -> None:
    path = PostgisTerritoryRepository(conn).ancestor_ids(territory_id)
    session.principal.require(permission, path, organization_id)

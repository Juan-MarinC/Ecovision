"""Gestión del personal (API_DESIGN §3.6): solo ADMIN (`user:manage`)."""

from collections.abc import Callable
from datetime import datetime
from typing import Annotated, Any, Literal, Protocol
from uuid import UUID

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field

from ecovision.modules.identity.application.ports import StaffMember
from ecovision.modules.identity.application.use_cases import AuthenticatedSession
from ecovision.modules.identity.domain.model import Role, RoleAssignment


class TerritoryOption(BaseModel):
    id: UUID
    level: str
    name: str
    parent_id: UUID | None


class StaffGateway(Protocol):
    def members(self, session: AuthenticatedSession) -> list[StaffMember]: ...

    def territories(self, session: AuthenticatedSession) -> list[TerritoryOption]: ...

    def create(
        self,
        session: AuthenticatedSession,
        email: str,
        display_name: str | None,
        assignment: RoleAssignment,
    ) -> tuple[UUID, str]: ...

    def set_active(self, session: AuthenticatedSession, user_id: UUID, active: bool) -> None: ...

    def grant(
        self, session: AuthenticatedSession, user_id: UUID, assignment: RoleAssignment
    ) -> UUID: ...

    def revoke(self, session: AuthenticatedSession, user_id: UUID, assignment_id: UUID) -> None: ...

    def reset_password(self, session: AuthenticatedSession, user_id: UUID) -> str: ...


class AssignmentIn(BaseModel):
    role: Role
    territory_id: UUID | None = None
    organization_id: UUID | None = None

    def domain(self) -> RoleAssignment:
        return RoleAssignment(self.role, self.territory_id, self.organization_id)


class CreateIn(AssignmentIn):
    email: str = Field(max_length=254)
    display_name: str | None = Field(default=None, max_length=120)


class StatusIn(BaseModel):
    status: Literal["ACTIVE", "DISABLED"]


class AssignmentOut(BaseModel):
    id: UUID
    role: str
    territory_id: UUID | None
    territory_name: str | None
    organization_id: UUID | None
    organization_name: str | None


class StaffOut(BaseModel):
    id: UUID
    email: str
    display_name: str | None
    status: str
    mfa_enabled: bool
    password_change_required: bool
    created_at: datetime
    last_login_at: datetime | None
    roles: list[AssignmentOut]

    @classmethod
    def of(cls, m: StaffMember) -> StaffOut:
        return cls(
            id=m.id,
            email=m.email,
            display_name=m.display_name,
            status="ACTIVE" if m.active else "DISABLED",
            mfa_enabled=m.mfa_enabled,
            password_change_required=m.password_change_required,
            created_at=m.created_at,
            last_login_at=m.last_login_at,
            roles=[
                AssignmentOut(
                    id=v.id,
                    role=v.assignment.role.value,
                    territory_id=v.assignment.territory_id,
                    territory_name=v.territory_name,
                    organization_id=v.assignment.organization_id,
                    organization_name=v.organization_name,
                )
                for v in m.assignments
            ],
        )


class TemporaryPasswordOut(BaseModel):
    """Se muestra una sola vez: el servidor no la guarda en claro."""

    id: UUID
    temporary_password: str


class GrantOut(BaseModel):
    id: UUID


def build_router(gateway: StaffGateway, auth: Callable[..., Any]) -> APIRouter:
    router = APIRouter(prefix="/api/v1/admin", tags=["admin-staff"])
    Session = Annotated[AuthenticatedSession, Depends(auth)]

    @router.get("/users", response_model=list[StaffOut])
    def list_staff(session: Session) -> list[StaffOut]:
        return [StaffOut.of(m) for m in gateway.members(session)]

    @router.get("/territories", response_model=list[TerritoryOption])
    def territories(session: Session) -> list[TerritoryOption]:
        """Comunas y barrios vigentes, para elegir el alcance de un rol."""
        return gateway.territories(session)

    @router.post("/users", response_model=TemporaryPasswordOut, status_code=201)
    def create(session: Session, body: CreateIn, response: Response) -> TemporaryPasswordOut:
        user_id, password = gateway.create(session, body.email, body.display_name, body.domain())
        response.headers["Cache-Control"] = "no-store"
        return TemporaryPasswordOut(id=user_id, temporary_password=password)

    @router.patch("/users/{user_id}", status_code=204)
    def set_status(session: Session, user_id: UUID, body: StatusIn) -> None:
        """Desactivar cierra sus sesiones en el acto."""
        gateway.set_active(session, user_id, body.status == "ACTIVE")

    @router.post("/users/{user_id}/roles", response_model=GrantOut, status_code=201)
    def grant(session: Session, user_id: UUID, body: AssignmentIn) -> GrantOut:
        return GrantOut(id=gateway.grant(session, user_id, body.domain()))

    @router.delete("/users/{user_id}/roles/{assignment_id}", status_code=204)
    def revoke(session: Session, user_id: UUID, assignment_id: UUID) -> None:
        gateway.revoke(session, user_id, assignment_id)

    @router.post("/users/{user_id}/password-reset", response_model=TemporaryPasswordOut)
    def reset_password(session: Session, user_id: UUID, response: Response) -> TemporaryPasswordOut:
        password = gateway.reset_password(session, user_id)
        response.headers["Cache-Control"] = "no-store"
        return TemporaryPasswordOut(id=user_id, temporary_password=password)

    return router

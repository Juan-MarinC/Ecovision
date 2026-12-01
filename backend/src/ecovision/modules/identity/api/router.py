from collections.abc import Callable
from typing import Annotated, Protocol
from uuid import UUID

from fastapi import APIRouter, Cookie, Depends, Header, Request, Response
from pydantic import BaseModel, Field

from ecovision.modules.identity.application.use_cases import (
    AuthenticatedSession,
    LoginResult,
    MfaSetup,
)
from ecovision.modules.identity.domain.totp import mfa_required

SESSION_COOKIE = "ev_session"
COOKIE_PATH = "/api/v1/admin"
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


class IdentityGateway(Protocol):
    def login(
        self,
        email: str,
        password: str,
        ip: str | None,
        user_agent: str | None,
        totp_code: str | None = None,
    ) -> LoginResult: ...

    def authenticate(
        self,
        session_token: str | None,
        csrf_token: str | None,
        mutating: bool,
        allow_account_setup: bool = False,
    ) -> AuthenticatedSession: ...

    def start_mfa(self, session: AuthenticatedSession) -> MfaSetup: ...

    def confirm_mfa(self, session: AuthenticatedSession, code: str) -> None: ...

    def logout(self, session: AuthenticatedSession) -> None: ...

    def change_password(self, session: AuthenticatedSession, current: str, new: str) -> None: ...


class LoginIn(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(max_length=128)
    totp_code: str | None = Field(default=None, max_length=12)


class MfaSetupOut(BaseModel):
    manual_key: str
    otpauth_uri: str


class MfaConfirmIn(BaseModel):
    code: str = Field(min_length=6, max_length=12)


class PasswordChangeIn(BaseModel):
    current_password: str = Field(max_length=128)
    new_password: str = Field(max_length=128)


class AssignmentOut(BaseModel):
    role: str
    territory_id: UUID | None
    organization_id: UUID | None


class MeOut(BaseModel):
    id: UUID
    email: str
    roles: list[AssignmentOut]
    mfa_enabled: bool
    mfa_required: bool  # ADR-0008: obligatorio para ADMIN
    password_change_required: bool  # entró con una contraseña temporal


class LoginOut(BaseModel):
    csrf_token: str
    user: MeOut


def _me(session: AuthenticatedSession) -> MeOut:
    p = session.principal
    return MeOut(
        id=p.user_id,
        email=p.email,
        roles=[
            AssignmentOut(
                role=a.role.value, territory_id=a.territory_id, organization_id=a.organization_id
            )
            for a in p.assignments
        ],
        mfa_enabled=session.mfa_enabled,
        mfa_required=mfa_required(p.assignments),
        password_change_required=session.password_change_required,
    )


def session_dependency(
    gateway: IdentityGateway, allow_account_setup: bool = False
) -> Callable[..., AuthenticatedSession]:
    """Dependencia reutilizable por los routers del panel: exige sesión y CSRF en mutaciones.
    Con la cuenta sin configurar (contraseña temporal, ADMIN sin TOTP) solo se pasa donde
    `allow_account_setup`: /me, salir, cambiar la contraseña y el alta del segundo factor."""

    def current_session(
        request: Request,
        ev_session: Annotated[str | None, Cookie()] = None,
        x_csrf_token: Annotated[str | None, Header()] = None,
    ) -> AuthenticatedSession:
        mutating = request.method not in SAFE_METHODS
        return gateway.authenticate(ev_session, x_csrf_token, mutating, allow_account_setup)

    return current_session


def build_router(gateway: IdentityGateway, cookie_secure: bool) -> APIRouter:
    router = APIRouter(prefix="/api/v1/admin/auth", tags=["admin-auth"])
    # Este router solo ofrece lo necesario para entrar y dejar la cuenta configurada.
    current_session = session_dependency(gateway, allow_account_setup=True)
    Session = Annotated[AuthenticatedSession, Depends(current_session)]

    @router.post("/login", response_model=LoginOut)
    def login(body: LoginIn, request: Request, response: Response) -> LoginOut:
        result = gateway.login(
            body.email,
            body.password,
            request.client.host if request.client else None,
            request.headers.get("user-agent"),
            body.totp_code,
        )
        response.set_cookie(
            SESSION_COOKIE,
            result.session_token,
            httponly=True,
            secure=cookie_secure,
            samesite="strict",
            path=COOKIE_PATH,
        )
        return LoginOut(csrf_token=result.csrf_token, user=_me(result.session))

    @router.post("/logout", status_code=204)
    def logout(session: Session, response: Response) -> None:
        gateway.logout(session)
        response.delete_cookie(
            SESSION_COOKIE, path=COOKIE_PATH, secure=cookie_secure, httponly=True, samesite="strict"
        )

    @router.get("/me", response_model=MeOut)
    def me(session: Session) -> MeOut:
        return _me(session)

    @router.post("/mfa/setup", response_model=MfaSetupOut)
    def mfa_setup(session: Session, response: Response) -> MfaSetupOut:
        """Genera un secreto pendiente. No se guarda en el navegador ni en registros."""
        setup = gateway.start_mfa(session)
        response.headers["Cache-Control"] = "no-store"
        return MfaSetupOut(manual_key=setup.manual_key, otpauth_uri=setup.uri)

    @router.post("/mfa/confirm", status_code=204)
    def mfa_confirm(session: Session, body: MfaConfirmIn) -> None:
        gateway.confirm_mfa(session, body.code)

    @router.post("/password", status_code=204)
    def change_password(session: Session, body: PasswordChangeIn) -> None:
        """Mínimo 12 caracteres y fuera de la lista de comunes. Cierra las demás sesiones."""
        gateway.change_password(session, body.current_password, body.new_password)

    return router

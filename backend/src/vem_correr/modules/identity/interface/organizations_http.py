"""Rotas HTTP de organizações (RF-06; CA-07).

Toda rota exige sessão válida, resolvida a cada requisição (ADR-0003).
"""

from contextlib import AbstractContextManager
from typing import Protocol
from uuid import UUID

from fastapi import APIRouter, Cookie, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from vem_correr.modules.identity.application.organizations import (
    CreateOrganization,
    ListMyOrganizations,
    OrganizationMembership,
)
from vem_correr.modules.identity.application.sessions import Authenticate
from vem_correr.modules.identity.domain.errors import IdentityError, NotAuthenticatedError
from vem_correr.modules.identity.interface.http import client_ip, error_response


class OrganizationUseCases(Protocol):
    def authenticate(self) -> AbstractContextManager[Authenticate]: ...
    def create_organization(self) -> AbstractContextManager[CreateOrganization]: ...
    def list_my_organizations(self) -> AbstractContextManager[ListMyOrganizations]: ...


class OrganizationCreation(BaseModel):
    name: str = Field(max_length=1000)


class OrganizationResponse(BaseModel):
    id: str
    name: str
    role: str

    @classmethod
    def from_membership(cls, item: OrganizationMembership) -> "OrganizationResponse":
        org = item.organization
        return cls(id=str(org.id), name=org.name.value, role=item.role.value)


class OrganizationListResponse(BaseModel):
    organizations: list[OrganizationResponse]


def build_organizations_router(use_cases: OrganizationUseCases) -> APIRouter:
    router = APIRouter(prefix="/v1/identity/organizations", tags=["organizations"])

    def current_user_id(raw_session: str | None) -> UUID:
        if not raw_session:
            raise NotAuthenticatedError()
        with use_cases.authenticate() as authenticate:
            return authenticate.execute(raw_session).id

    @router.post("", status_code=status.HTTP_201_CREATED, response_model=OrganizationResponse)
    def create(
        body: OrganizationCreation,
        request: Request,
        vc_session: str | None = Cookie(default=None, max_length=512),
    ) -> OrganizationResponse | JSONResponse:
        try:
            user_id = current_user_id(vc_session)
            with use_cases.create_organization() as create_organization:
                created = create_organization.execute(
                    actor_id=user_id, name=body.name, ip=client_ip(request)
                )
        except IdentityError as error:
            return error_response(error)
        return OrganizationResponse.from_membership(created)

    @router.get("", response_model=OrganizationListResponse)
    def list_mine(
        vc_session: str | None = Cookie(default=None, max_length=512),
    ) -> OrganizationListResponse | JSONResponse:
        try:
            user_id = current_user_id(vc_session)
            with use_cases.list_my_organizations() as list_organizations:
                items = list_organizations.execute(user_id)
        except IdentityError as error:
            return error_response(error)
        return OrganizationListResponse(
            organizations=[OrganizationResponse.from_membership(i) for i in items]
        )

    return router

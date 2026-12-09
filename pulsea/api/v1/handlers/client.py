from fastapi import APIRouter, status
from wireup import Injected
from wireup.integration.fastapi import WireupRoute

from pulsea.api.v1.mappers import client as mapper
from pulsea.api.v1.parameters import ClientId
from pulsea.api.v1.schemas.client import ClientDetailsResponse, ClientPhone, ClientResponse, RegisterClientRequest
from pulsea.application.usecases.client import GetClient, GetClientByPhone, RegisterClient

router = APIRouter(prefix="/clients", tags=["clients"], route_class=WireupRoute)


@router.post("", status_code=status.HTTP_201_CREATED)
async def register_client(payload: RegisterClientRequest, register: Injected[RegisterClient]) -> ClientResponse:
  return mapper.domain_to_response(await register.execute(mapper.request_to_command(payload)))


@router.get("")
async def get_client_by_phone(phone: ClientPhone, get: Injected[GetClientByPhone]) -> ClientDetailsResponse:
  return mapper.details_to_response(await get.execute(phone))


@router.get("/{id}")
async def get_client(id: ClientId, get: Injected[GetClient]) -> ClientDetailsResponse:
  return mapper.details_to_response(await get.execute(id))

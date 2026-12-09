from pulsea.api.v1.mappers.membership import domain_to_response as membership_to_response
from pulsea.api.v1.schemas.client import ClientDetailsResponse, ClientResponse, RegisterClientRequest
from pulsea.application.commands.client import RegisterClientCommand
from pulsea.application.usecases.client import ClientDetails
from pulsea.domain.entities.client import Client


def request_to_command(request: RegisterClientRequest) -> RegisterClientCommand:
  return RegisterClientCommand(name=request.name, phone=request.phone)


def domain_to_response(client: Client) -> ClientResponse:
  assert client.id is not None
  return ClientResponse(id=client.id, name=client.name.value, phone=client.phone.value)


def details_to_response(details: ClientDetails) -> ClientDetailsResponse:
  client = domain_to_response(details.client)
  active_membership = details.active_membership
  return ClientDetailsResponse(
    id=client.id,
    name=client.name,
    phone=client.phone,
    active_membership=membership_to_response(active_membership) if active_membership is not None else None,
  )

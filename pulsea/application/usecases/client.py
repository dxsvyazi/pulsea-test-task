from dataclasses import dataclass

from pulsea.application.commands.client import RegisterClientCommand
from pulsea.application.ports.clock import IClock
from pulsea.application.ports.uow import IUnitOfWork
from pulsea.domain.entities.client import Client
from pulsea.domain.entities.membership import Membership
from pulsea.domain.services.client import ClientService
from pulsea.domain.services.membership import MembershipService
from pulsea.domain.value_objects.client import ClientName, PhoneNumber


@dataclass(frozen=True, slots=True)
class ClientDetails:
  client: Client
  active_membership: Membership | None


@dataclass(frozen=True, slots=True)
class RegisterClient:
  uow: IUnitOfWork
  clients: ClientService

  async def execute(self, command: RegisterClientCommand) -> Client:
    client = Client(name=ClientName(value=command.name), phone=PhoneNumber(value=command.phone))

    async with self.uow.begin(write=True):
      return await self.clients.register(client)


@dataclass(frozen=True, slots=True)
class GetClient:
  uow: IUnitOfWork
  clients: ClientService
  memberships: MembershipService
  clock: IClock

  async def execute(self, client_id: int) -> ClientDetails:
    async with self.uow.begin():
      client = await self.clients.get(client_id)
      active_membership = await self.memberships.get_active(client_id, on=self.clock().date())

      return ClientDetails(client=client, active_membership=active_membership)


@dataclass(frozen=True, slots=True)
class GetClientByPhone:
  uow: IUnitOfWork
  clients: ClientService
  memberships: MembershipService
  clock: IClock

  async def execute(self, phone: str) -> ClientDetails:
    phone_number = PhoneNumber(value=phone)

    async with self.uow.begin():
      client = await self.clients.get_by_phone(phone_number)
      assert client.id is not None
      active_membership = await self.memberships.get_active(client.id, on=self.clock().date())

      return ClientDetails(client=client, active_membership=active_membership)

from dataclasses import dataclass

from pulsea.domain.entities.client import Client
from pulsea.domain.errors import DuplicatePhoneNumber
from pulsea.domain.ports.repositories.client import IClientRepository


@dataclass(frozen=True, slots=True)
class ClientService:
  repository: IClientRepository

  async def register(self, client: Client) -> Client:
    registered = await self.repository.add(client)

    if registered is None:
      raise DuplicatePhoneNumber

    return registered

  async def get(self, client_id: int) -> Client | None:
    return await self.repository.get(client_id)

from abc import ABC, abstractmethod

from pulsea.domain.entities.client import Client
from pulsea.domain.value_objects.client import PhoneNumber


class IClientRepository(ABC):
  @abstractmethod
  async def add(self, client: Client) -> Client | None:
    """Insert a client and return it with its generated ID, or None on a phone conflict."""
    ...

  @abstractmethod
  async def get(self, client_id: int) -> Client | None: ...

  @abstractmethod
  async def get_by_phone(self, phone: PhoneNumber) -> Client | None: ...

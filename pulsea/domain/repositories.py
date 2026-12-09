from abc import ABC, abstractmethod
from collections.abc import Sequence
from datetime import date

from pulsea.domain.entities.client import Client
from pulsea.domain.entities.membership import Membership
from pulsea.domain.entities.plan import Plan
from pulsea.domain.entities.visit import Visit
from pulsea.domain.value_objects.client import PhoneNumber


class IClientRepository(ABC):
  @abstractmethod
  async def add(self, client: Client) -> Client:
    """Register a client and return it with its generated ID, or raise DuplicatePhoneNumber."""
    ...

  @abstractmethod
  async def get(self, client_id: int) -> Client | None: ...

  @abstractmethod
  async def get_by_phone(self, phone: PhoneNumber) -> Client | None: ...


class IPlanRepository(ABC):
  @abstractmethod
  async def get(self, plan_id: int) -> Plan | None: ...

  @abstractmethod
  async def list_all(self) -> list[Plan]: ...

  @abstractmethod
  async def seed(self, plans: Sequence[Plan]) -> None:
    """Insert plans whose fixed IDs are missing."""
    ...


class IMembershipRepository(ABC):
  @abstractmethod
  async def add(self, membership: Membership) -> Membership:
    """Insert a new purchase and return it with its generated ID."""
    ...

  @abstractmethod
  async def get_active(self, client_id: int, *, on: date) -> Membership | None: ...

  @abstractmethod
  async def update_remaining_sessions(self, membership: Membership) -> None: ...


class IVisitRepository(ABC):
  @abstractmethod
  async def add(self, visit: Visit) -> Visit:
    """Record a visit with a timezone-aware timestamp and return it with its generated ID."""
    ...

  @abstractmethod
  async def list_for_client(self, client_id: int) -> list[Visit]: ...

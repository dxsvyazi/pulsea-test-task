from abc import ABC, abstractmethod
from collections.abc import Sequence
from datetime import date, datetime

from pulsea.domain.entities.client import Client
from pulsea.domain.entities.membership import Membership
from pulsea.domain.entities.plan import Plan
from pulsea.domain.entities.visit import Visit
from pulsea.domain.value_objects.client import ClientName, PhoneNumber


class IClientRepository(ABC):
  @abstractmethod
  async def add(self, *, name: ClientName, phone: PhoneNumber) -> Client:
    """Register a client or raise DuplicatePhoneNumber."""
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
  async def add(self, *, membership_id: int, checked_in_at: datetime) -> Visit:
    """Record a visit using a timezone-aware check-in timestamp."""
    ...

  @abstractmethod
  async def list_for_client(self, client_id: int) -> list[Visit]: ...

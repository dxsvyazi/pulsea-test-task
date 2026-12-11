from abc import ABC, abstractmethod
from datetime import date, datetime

from pulsea.domain.entities.visit import Visit


class IVisitRepository(ABC):
  @abstractmethod
  async def add(self, visit: Visit) -> Visit:
    """Record a visit with a timezone-aware timestamp and return it with its generated ID."""
    ...

  @abstractmethod
  async def add_for_active_membership(self, client_id: int, *, on: date, checked_in_at: datetime) -> int | None:
    """Insert the visit conditionally and return the eligible membership's ID, or None."""
    ...

  @abstractmethod
  async def list_for_client(self, client_id: int) -> list[Visit]: ...

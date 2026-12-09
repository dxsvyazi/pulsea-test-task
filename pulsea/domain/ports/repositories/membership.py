from abc import ABC, abstractmethod
from datetime import date

from pulsea.domain.entities.membership import Membership


class IMembershipRepository(ABC):
  @abstractmethod
  async def add(self, membership: Membership) -> Membership:
    """Insert a new purchase and return it with its generated ID."""
    ...

  @abstractmethod
  async def get_active(self, client_id: int, *, on: date) -> Membership | None: ...

  @abstractmethod
  async def update_remaining_sessions(self, membership: Membership) -> None: ...

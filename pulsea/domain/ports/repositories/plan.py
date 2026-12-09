from abc import ABC, abstractmethod
from collections.abc import Sequence

from pulsea.domain.entities.plan import Plan


class IPlanRepository(ABC):
  @abstractmethod
  async def get(self, plan_id: int) -> Plan | None: ...

  @abstractmethod
  async def list_all(self) -> list[Plan]: ...

  @abstractmethod
  async def seed(self, plans: Sequence[Plan]) -> None:
    """Insert plans whose fixed IDs are missing."""
    ...

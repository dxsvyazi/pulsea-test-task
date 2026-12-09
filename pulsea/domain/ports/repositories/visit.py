from abc import ABC, abstractmethod

from pulsea.domain.entities.visit import Visit


class IVisitRepository(ABC):
  @abstractmethod
  async def add(self, visit: Visit) -> Visit:
    """Record a visit with a timezone-aware timestamp and return it with its generated ID."""
    ...

  @abstractmethod
  async def list_for_client(self, client_id: int) -> list[Visit]: ...

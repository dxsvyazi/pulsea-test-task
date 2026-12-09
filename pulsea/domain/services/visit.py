from dataclasses import dataclass

from pulsea.domain.entities.visit import Visit
from pulsea.domain.ports.repositories.visit import IVisitRepository


@dataclass(frozen=True, slots=True)
class VisitService:
  repository: IVisitRepository

  async def record(self, visit: Visit) -> Visit:
    return await self.repository.add(visit)

  async def list_for_client(self, client_id: int) -> list[Visit]:
    return await self.repository.list_for_client(client_id)

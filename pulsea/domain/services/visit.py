from dataclasses import dataclass
from datetime import date, datetime

from pulsea.domain.entities.visit import Visit
from pulsea.domain.ports.repositories.visit import IVisitRepository


@dataclass(frozen=True, slots=True)
class VisitService:
  repository: IVisitRepository

  async def record(self, visit: Visit) -> Visit:
    return await self.repository.add(visit)

  async def record_for_active_membership(self, client_id: int, *, on: date, checked_in_at: datetime) -> int | None:
    return await self.repository.add_for_active_membership(client_id, on=on, checked_in_at=checked_in_at)

  async def list_for_client(self, client_id: int) -> list[Visit]:
    return await self.repository.list_for_client(client_id)

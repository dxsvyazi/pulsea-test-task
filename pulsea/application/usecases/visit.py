from dataclasses import dataclass

from pulsea.application.ports.clock import IClock
from pulsea.application.ports.uow import IUnitOfWork
from pulsea.domain.entities.visit import Visit
from pulsea.domain.exceptions.membership import NoActiveMembership
from pulsea.domain.services.membership import MembershipService
from pulsea.domain.services.visit import VisitService


@dataclass(frozen=True, slots=True)
class RecordVisit:
  uow: IUnitOfWork
  memberships: MembershipService
  visits: VisitService
  clock: IClock

  async def execute(self, client_id: int) -> int | None:
    async with self.uow.begin(write=True):
      checked_in_at = self.clock()
      on = checked_in_at.date()
      membership = await self.memberships.get_active(client_id, on=on)

      if membership is None or membership.id is None:
        raise NoActiveMembership

      await self.memberships.consume_session(membership, on=on)
      await self.visits.record(Visit(membership_id=membership.id, checked_in_at=checked_in_at))

      return membership.remaining_sessions.value


@dataclass(frozen=True, slots=True)
class ListVisits:
  uow: IUnitOfWork
  visits: VisitService

  async def execute(self, client_id: int) -> list[Visit]:
    async with self.uow.begin():
      return await self.visits.list_for_client(client_id)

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
    async with self.uow.begin():
      checked_in_at = self.clock()
      on = checked_in_at.date()

      # Start with a write so SQLite does not have to upgrade a read transaction.
      membership_id = await self.visits.record_for_active_membership(client_id, on=on, checked_in_at=checked_in_at)

      if membership_id is None:
        raise NoActiveMembership

      membership = await self.memberships.get(membership_id)

      if membership is None:
        raise NoActiveMembership

      await self.memberships.consume_session(membership, on=on)

      return membership.remaining_sessions.value


@dataclass(frozen=True, slots=True)
class ListVisits:
  uow: IUnitOfWork
  visits: VisitService

  async def execute(self, client_id: int) -> list[Visit]:
    async with self.uow.begin():
      return await self.visits.list_for_client(client_id)

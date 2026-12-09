from datetime import date

from sqlalchemy import select

from pulsea.domain.entities.membership import Membership
from pulsea.domain.errors import NoActiveMembership
from pulsea.domain.repositories import IMembershipRepository
from pulsea.domain.value_objects.membership import RemainingSessions
from pulsea.infrastructure.models.membership import MembershipORM
from pulsea.infrastructure.repositories.base import SessionRepository


def _to_domain(row: MembershipORM) -> Membership:
  return Membership(
    id=row.id,
    client_id=row.client_id,
    plan_id=row.plan_id,
    purchase_date=row.purchase_date,
    last_valid_date=row.last_valid_date,
    remaining_sessions=RemainingSessions(value=row.remaining_sessions),
  )


class MembershipRepository(SessionRepository, IMembershipRepository):
  async def add(self, membership: Membership) -> Membership:
    row = MembershipORM(
      client_id=membership.client_id,
      plan_id=membership.plan_id,
      purchase_date=membership.purchase_date,
      last_valid_date=membership.last_valid_date,
      remaining_sessions=membership.remaining_sessions.value,
    )
    session = self.session
    session.add(row)
    await session.flush()
    return _to_domain(row)

  async def get_active(self, client_id: int, *, on: date) -> Membership | None:
    statement = (
      select(MembershipORM)
      .where(MembershipORM.client_id == client_id)
      .order_by(MembershipORM.purchase_date.desc(), MembershipORM.id.desc())
    )
    for row in await self.session.scalars(statement):
      membership = _to_domain(row)
      if membership.is_active(on=on):
        return membership
    return None

  async def update_remaining_sessions(self, membership: Membership) -> None:
    if (row := await self.session.get(MembershipORM, membership.id)) is None:
      raise NoActiveMembership
    row.remaining_sessions = membership.remaining_sessions.value

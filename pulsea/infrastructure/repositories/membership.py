from datetime import date

from sqlalchemy import select

from pulsea.domain.entities.membership import Membership
from pulsea.domain.errors import NoActiveMembership
from pulsea.domain.repositories import IMembershipRepository
from pulsea.infrastructure.mappers.membership import domain_to_orm, orm_to_domain
from pulsea.infrastructure.models.membership import MembershipORM
from pulsea.infrastructure.repositories.base import SessionRepository


class MembershipRepository(SessionRepository, IMembershipRepository):
  async def add(self, membership: Membership) -> Membership:
    row = domain_to_orm(membership, generate_id=True)
    session = self.session
    session.add(row)
    await session.flush()
    return orm_to_domain(row)

  async def get_active(self, client_id: int, *, on: date) -> Membership | None:
    statement = (
      select(MembershipORM)
      .where(
        MembershipORM.client_id == client_id,
        MembershipORM.purchase_date <= on,
        MembershipORM.last_valid_date >= on,
      )
      .order_by(MembershipORM.purchase_date.desc(), MembershipORM.id.desc())
    )
    for row in await self.session.scalars(statement):
      membership = orm_to_domain(row)
      if membership.is_active(on=on):
        return membership
    return None

  async def update_remaining_sessions(self, membership: Membership) -> None:
    if membership.id is None or (row := await self.session.get(MembershipORM, membership.id)) is None:
      raise NoActiveMembership
    row.remaining_sessions = membership.remaining_sessions.value

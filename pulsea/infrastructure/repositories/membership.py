from datetime import date

from sqlalchemy import ColumnElement, Select, and_, literal, or_, select
from sqlalchemy.dialects.sqlite import insert

from pulsea.domain.entities.membership import Membership
from pulsea.domain.exceptions.membership import NoActiveMembership
from pulsea.domain.ports.repositories.membership import IMembershipRepository
from pulsea.infrastructure.mappers.membership import domain_to_orm, orm_to_domain
from pulsea.infrastructure.models.membership import MembershipORM
from pulsea.infrastructure.repositories.base import SessionRepository


def _active_during(client_id: int, starts_on: date, ends_on: date) -> ColumnElement[bool]:
  return and_(
    MembershipORM.client_id == client_id,
    MembershipORM.purchase_date <= ends_on,
    MembershipORM.last_valid_date >= starts_on,
    or_(MembershipORM.remaining_sessions.is_(None), MembershipORM.remaining_sessions > 0),
  )


def select_active_membership(client_id: int, *, on: date) -> Select[tuple[MembershipORM]]:
  return (
    select(MembershipORM)
    .where(_active_during(client_id, on, on))
    .order_by(MembershipORM.purchase_date.desc(), MembershipORM.id.desc())
    .limit(1)
  )


class MembershipRepository(SessionRepository, IMembershipRepository):
  async def add(self, membership: Membership) -> Membership:
    row = domain_to_orm(membership, generate_id=True)

    self.session.add(row)
    await self.session.flush()

    return orm_to_domain(row)

  async def add_if_no_active(self, membership: Membership) -> Membership | None:
    values = domain_to_orm(membership, generate_id=True).dump()
    del values["id"]

    active = (
      select(MembershipORM.id)
      .where(_active_during(membership.client_id, membership.purchase_date, membership.last_valid_date))
      .exists()
    )
    candidate = select(*(literal(value) for value in values.values())).where(~active)
    stmt = insert(MembershipORM).from_select(list(values), candidate).returning(MembershipORM)

    row = await self.session.scalar(stmt)
    return row and orm_to_domain(row)

  async def get(self, membership_id: int) -> Membership | None:
    row = await self.session.get(MembershipORM, membership_id)
    return orm_to_domain(row) if row is not None else None

  async def get_active(self, client_id: int, *, on: date) -> Membership | None:
    stmt = select_active_membership(client_id, on=on)
    if (row := await self.session.scalar(stmt)) is None:
      return None

    membership = orm_to_domain(row)

    return membership if membership.is_active(on=on) else None

  async def update_remaining_sessions(self, membership: Membership) -> None:
    if membership.id is None or (row := await self.session.get(MembershipORM, membership.id)) is None:
      raise NoActiveMembership

    row.remaining_sessions = membership.remaining_sessions.value

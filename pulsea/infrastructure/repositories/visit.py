from datetime import date, datetime

from sqlalchemy import literal, select
from sqlalchemy.dialects.sqlite import insert

from pulsea.domain.entities.visit import Visit
from pulsea.domain.ports.repositories.visit import IVisitRepository
from pulsea.infrastructure.mappers.visit import domain_to_orm, orm_to_domain, to_storage_timestamp
from pulsea.infrastructure.models.membership import MembershipORM
from pulsea.infrastructure.models.visit import VisitORM
from pulsea.infrastructure.repositories.base import SessionRepository
from pulsea.infrastructure.repositories.membership import select_active_membership


class VisitRepository(SessionRepository, IVisitRepository):
  async def add(self, visit: Visit) -> Visit:
    row = domain_to_orm(visit, no_id=True)

    self.session.add(row)
    await self.session.flush()

    return orm_to_domain(row)

  async def add_for_active_membership(self, client_id: int, *, on: date, checked_in_at: datetime) -> int | None:
    active_membership = select_active_membership(client_id, on=on).with_only_columns(
      MembershipORM.id, literal(to_storage_timestamp(checked_in_at))
    )
    stmt = (
      insert(VisitORM)
      .from_select([VisitORM.membership_id, VisitORM.checked_in_at], active_membership)
      .returning(VisitORM.membership_id)
    )

    return await self.session.scalar(stmt)

  async def list_for_client(self, client_id: int) -> list[Visit]:
    stmt = (
      select(VisitORM)
      .join(MembershipORM, VisitORM.membership_id == MembershipORM.id)
      .where(MembershipORM.client_id == client_id)
      .order_by(VisitORM.checked_in_at.desc(), VisitORM.id.desc())
    )

    rows = await self.session.scalars(stmt)

    return [orm_to_domain(row) for row in rows]

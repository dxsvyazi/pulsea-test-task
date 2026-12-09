from datetime import datetime

from sqlalchemy import select

from pulsea.domain.entities.visit import Visit
from pulsea.domain.repositories import IVisitRepository
from pulsea.infrastructure.mappers.visit import domain_to_orm, orm_to_domain
from pulsea.infrastructure.models.membership import MembershipORM
from pulsea.infrastructure.models.visit import VisitORM
from pulsea.infrastructure.repositories.base import SessionRepository


class VisitRepository(SessionRepository, IVisitRepository):
  async def add(self, *, membership_id: int, checked_in_at: datetime) -> Visit:
    visit = Visit(id=0, membership_id=membership_id, checked_in_at=checked_in_at)
    row = domain_to_orm(visit, generate_id=True)
    session = self.session
    session.add(row)
    await session.flush()
    return orm_to_domain(row)

  async def list_for_client(self, client_id: int) -> list[Visit]:
    statement = (
      select(VisitORM)
      .join(MembershipORM, VisitORM.membership_id == MembershipORM.id)
      .where(MembershipORM.client_id == client_id)
      .order_by(VisitORM.checked_in_at.desc(), VisitORM.id.desc())
    )
    rows = await self.session.scalars(statement)
    return [orm_to_domain(row) for row in rows]

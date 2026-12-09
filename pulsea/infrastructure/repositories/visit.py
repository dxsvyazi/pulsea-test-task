from datetime import datetime, timezone

from sqlalchemy import select

from pulsea.domain.entities.visit import Visit
from pulsea.domain.repositories import IVisitRepository
from pulsea.infrastructure.models.membership import MembershipORM
from pulsea.infrastructure.models.visit import VisitORM
from pulsea.infrastructure.repositories.base import SessionRepository
from pulsea.shared.utils.timestamps import as_utc


def _to_domain(row: VisitORM) -> Visit:
  return Visit(id=row.id, membership_id=row.membership_id, checked_in_at=row.checked_in_at.replace(tzinfo=timezone.utc))


class VisitRepository(SessionRepository, IVisitRepository):
  async def add(self, *, membership_id: int, checked_in_at: datetime) -> Visit:
    # Store UTC without an offset so SQLite can sort timestamps chronologically.
    row = VisitORM(membership_id=membership_id, checked_in_at=as_utc(checked_in_at).replace(tzinfo=None))
    session = self.session
    session.add(row)
    await session.flush()
    return _to_domain(row)

  async def list_for_client(self, client_id: int) -> list[Visit]:
    statement = (
      select(VisitORM)
      .join(MembershipORM, VisitORM.membership_id == MembershipORM.id)
      .where(MembershipORM.client_id == client_id)
      .order_by(VisitORM.checked_in_at.desc(), VisitORM.id.desc())
    )
    rows = await self.session.scalars(statement)
    return [_to_domain(row) for row in rows]

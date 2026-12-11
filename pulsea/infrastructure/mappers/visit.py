from datetime import datetime, timezone

from pulsea.domain.entities.visit import Visit
from pulsea.infrastructure.models.visit import VisitORM
from pulsea.shared.utils.timestamps import as_utc


def orm_to_domain(row: VisitORM) -> Visit:
  return Visit(id=row.id, membership_id=row.membership_id, checked_in_at=row.checked_in_at.replace(tzinfo=timezone.utc))


def to_storage_timestamp(checked_in_at: datetime) -> datetime:
  # Store UTC without an offset so SQLite can sort timestamps chronologically.
  return as_utc(checked_in_at).replace(tzinfo=None)


def domain_to_orm(visit: Visit, *, no_id: bool = False) -> VisitORM:
  return VisitORM(
    id=None if no_id else visit.id,
    membership_id=visit.membership_id,
    checked_in_at=to_storage_timestamp(visit.checked_in_at),
  )

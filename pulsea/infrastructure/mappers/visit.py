from datetime import timezone

from pulsea.domain.entities.visit import Visit
from pulsea.infrastructure.models.visit import VisitORM
from pulsea.shared.utils.timestamps import as_utc


def orm_to_domain(row: VisitORM) -> Visit:
  return Visit(id=row.id, membership_id=row.membership_id, checked_in_at=row.checked_in_at.replace(tzinfo=timezone.utc))


def domain_to_orm(visit: Visit, *, generate_id: bool = False) -> VisitORM:
  # Store UTC without an offset so SQLite can sort timestamps chronologically.
  return VisitORM(
    id=None if generate_id else visit.id,
    membership_id=visit.membership_id,
    checked_in_at=as_utc(visit.checked_in_at).replace(tzinfo=None),
  )

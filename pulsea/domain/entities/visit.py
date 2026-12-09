from dataclasses import dataclass
from datetime import datetime

from pulsea.domain.entities.base import BaseEntity


@dataclass(frozen=True, kw_only=True)
class Visit(BaseEntity[int | None]):
  id: int | None = None
  membership_id: int
  checked_in_at: datetime

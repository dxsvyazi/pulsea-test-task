from dataclasses import dataclass
from datetime import datetime

from pulsea.domain.entities.base import BaseEntity
from pulsea.shared.utils.timestamps import as_utc


@dataclass(frozen=True, kw_only=True)
class Visit(BaseEntity[int | None]):
  id: int | None = None
  membership_id: int
  checked_in_at: datetime

  def __post_init__(self) -> None:
    super().__post_init__()
    self._set("checked_in_at", as_utc(self.checked_in_at))

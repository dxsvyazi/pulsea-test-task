from dataclasses import dataclass
from datetime import datetime

from pulsea.domain.entities.base import BaseEntity
from pulsea.domain.validation import validate
from pulsea.shared.utils.timestamps import as_utc


@dataclass(frozen=True, kw_only=True)
class Visit(BaseEntity[int | None]):
  id: int | None = None
  membership_id: int
  checked_in_at: datetime

  def __post_init__(self) -> None:
    super().__post_init__()

  @validate("checked_in_at")
  @classmethod
  def validate_checked_in(cls, checked_in_at: datetime) -> datetime:
    return as_utc(checked_in_at)

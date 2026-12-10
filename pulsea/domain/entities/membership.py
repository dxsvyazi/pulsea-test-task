from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any, Self, cast

from pulsea.domain.entities.base import BaseEntity
from pulsea.domain.entities.plan import Plan
from pulsea.domain.exceptions.membership import NoActiveMembership
from pulsea.domain.validation import validate
from pulsea.domain.value_objects.membership import RemainingSessions
from pulsea.shared.exceptions import ValidationException


def _require_calendar_date(value: object, *, field: str) -> date:
  if not isinstance(value, date) or isinstance(value, datetime):
    raise ValidationException(f"{field} must be a calendar date")

  return value


@dataclass(frozen=True, kw_only=True)
class Membership[T: int | None = int](BaseEntity[T]):
  __hash__: Any = None

  id: T = cast(T, None)
  client_id: int
  plan_id: int
  purchase_date: date
  last_valid_date: date
  remaining_sessions: RemainingSessions

  def __post_init__(self) -> None:
    super().__post_init__()

    if self.last_valid_date < self.purchase_date:
      raise ValidationException("Last valid date cannot precede purchase date")

  @validate("purchase_date")
  @classmethod
  def validate_purchase_date(cls, value: object) -> date:
    return _require_calendar_date(value, field="Purchase date")

  @validate("last_valid_date")
  @classmethod
  def validate_last_valid_date(cls, value: object) -> date:
    return _require_calendar_date(value, field="Last valid date")

  @classmethod
  def purchase(cls, *, client_id: int, plan: Plan, purchase_date: date, id: T = cast(Any, None)) -> Self:
    purchase_date = cls.validate_purchase_date(purchase_date)

    return cls(
      id=id,
      client_id=client_id,
      plan_id=plan.id,
      purchase_date=purchase_date,
      last_valid_date=purchase_date + timedelta(days=plan.duration_days.value),
      remaining_sessions=RemainingSessions(value=plan.session_allowance.value),
    )

  def is_active(self, *, on: date) -> bool:
    _require_calendar_date(on, field="Eligibility date")

    return self.purchase_date <= on <= self.last_valid_date and self.remaining_sessions > 0

  def consume_session(self, *, on: date) -> Self:
    if not self.is_active(on=on):
      raise NoActiveMembership

    self._set("remaining_sessions", self.remaining_sessions - 1)

    return self

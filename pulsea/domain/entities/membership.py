from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any, Self

from pulsea.domain.entities.base import BaseEntity
from pulsea.domain.entities.plan import Plan
from pulsea.domain.errors import NoActiveMembership
from pulsea.domain.value_objects.membership import RemainingSessions
from pulsea.shared.exceptions import ValidationException


@dataclass(frozen=True, kw_only=True)
class Membership(BaseEntity[int | None]):
  __hash__: Any = None

  id: int | None = None
  client_id: int
  plan_id: int
  purchase_date: date
  last_valid_date: date
  remaining_sessions: RemainingSessions

  def __post_init__(self) -> None:
    super().__post_init__()

    if self.last_valid_date < self.purchase_date:
      raise ValidationException("Last valid date cannot precede purchase date")

  @classmethod
  def purchase(cls, *, client_id: int, plan: Plan, purchase_date: date, id: int | None = None) -> Self:
    return cls(
      id=id,
      client_id=client_id,
      plan_id=plan.id,
      purchase_date=purchase_date,
      last_valid_date=purchase_date + timedelta(days=plan.duration_days.value),
      remaining_sessions=RemainingSessions(value=plan.session_allowance.value),
    )

  def is_active(self, *, on: date) -> bool:
    return self.purchase_date <= on <= self.last_valid_date and self.remaining_sessions > 0

  def consume_session(self, *, on: date) -> Self:
    if not self.is_active(on=on):
      raise NoActiveMembership

    self._set("remaining_sessions", self.remaining_sessions - 1)

    return self

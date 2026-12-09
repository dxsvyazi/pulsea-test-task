from dataclasses import dataclass
from typing import ClassVar

from pulsea.domain.validation import validate_int, validate_text
from pulsea.domain.value_objects.base import IValueObject
from pulsea.shared.constraints import (
  MAX_NAME_LEN,
  MAX_PLAN_DURATION_DAYS,
  MAX_PLAN_PRICE_RUBLES,
  MAX_SESSION_ALLOWANCE,
  MIN_PLAN_DURATION_DAYS,
  MIN_PLAN_PRICE_RUBLES,
  MIN_SESSION_ALLOWANCE,
)


@dataclass(frozen=True, kw_only=True)
class PlanName(IValueObject[str]):
  @classmethod
  def validate(cls, value: str) -> None:
    validate_text(value, maximum=MAX_NAME_LEN)


@dataclass(frozen=True, kw_only=True)
class PlanPrice(IValueObject[int]):
  @classmethod
  def validate(cls, value: int) -> None:
    validate_int(value, minimum=MIN_PLAN_PRICE_RUBLES, maximum=MAX_PLAN_PRICE_RUBLES, field="Plan price in rubles")


@dataclass(frozen=True, kw_only=True)
class PlanDuration(IValueObject[int]):
  @classmethod
  def validate(cls, value: int) -> None:
    validate_int(value, minimum=MIN_PLAN_DURATION_DAYS, maximum=MAX_PLAN_DURATION_DAYS, field="Plan duration in days")


@dataclass(frozen=True, kw_only=True)
class SessionAllowance(IValueObject[int | None]):
  field_name: ClassVar[str] = "Session allowance"

  @classmethod
  def validate(cls, value: int | None) -> None:
    if value is not None:
      validate_int(value, minimum=MIN_SESSION_ALLOWANCE, maximum=MAX_SESSION_ALLOWANCE, field=cls.field_name)

from dataclasses import dataclass
from functools import total_ordering
from types import NotImplementedType
from typing import ClassVar, Self

from pulsea.domain.validation import validate_int
from pulsea.domain.value_objects.base import IValueObject
from pulsea.shared.constraints import MAX_SESSION_ALLOWANCE, MIN_REMAINING_SESSIONS
from pulsea.shared.exceptions import ValidationException


@total_ordering
@dataclass(frozen=True, kw_only=True, eq=False)
class RemainingSessions(IValueObject[int | None]):
  field_name: ClassVar[str] = "Remaining sessions"

  @classmethod
  def validate(cls, value: int | None) -> None:
    if value is not None:
      validate_int(value, minimum=MIN_REMAINING_SESSIONS, maximum=MAX_SESSION_ALLOWANCE, field=cls.field_name)

  @staticmethod
  def _comparison_value(other: object) -> int | None | NotImplementedType:
    if isinstance(other, RemainingSessions):
      return other.value

    if type(other) is int:
      return other

    return NotImplemented

  def __eq__(self, other: object) -> bool:
    value = self._comparison_value(other)

    if value is NotImplemented:
      return NotImplemented

    return self.value == value

  def __lt__(self, other: object) -> bool:
    value = self._comparison_value(other)

    if value is NotImplemented:
      return NotImplemented

    return self.value is not None and (value is None or self.value < value)

  def __hash__(self) -> int:
    return hash(self.value)

  def __sub__(self, amount: int) -> Self:
    if type(amount) is not int:
      return NotImplemented

    if amount < 0:
      raise ValidationException("Sessions to subtract must be nonnegative")

    if self.value is None:
      return self

    return type(self)(value=self.value - amount)

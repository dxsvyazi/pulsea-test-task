import re
from dataclasses import dataclass

from pulsea.domain.validation import validate_text
from pulsea.domain.value_objects.base import IValueObject
from pulsea.shared.constraints import MAX_NAME_LEN, MAX_PHONE_DIGITS, MIN_PHONE_DIGITS
from pulsea.shared.exceptions import ValidationException

_INTERNATIONAL_PHONE = re.compile(rf"\+[1-9][0-9]{{{MIN_PHONE_DIGITS - 1},{MAX_PHONE_DIGITS - 1}}}")


@dataclass(frozen=True, kw_only=True)
class ClientName(IValueObject[str]):
  @classmethod
  def validate(cls, value: str) -> None:
    validate_text(value, maximum=MAX_NAME_LEN)


@dataclass(frozen=True, kw_only=True)
class PhoneNumber(IValueObject[str]):
  @classmethod
  def validate(cls, value: str) -> None:
    if not isinstance(value, str) or not _INTERNATIONAL_PHONE.fullmatch(value):
      raise ValidationException(
        f"Phone number must start with + followed by {MIN_PHONE_DIGITS} to {MAX_PHONE_DIGITS} digits, "
        "with a nonzero first digit"
      )

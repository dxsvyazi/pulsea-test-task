from collections.abc import Callable

from pulsea.shared.exceptions import ValidationException


def validate[**P, R](field: str) -> Callable[[Callable[P, R]], Callable[P, R]]:
  """Mark a class method whose return value replaces a field during entity initialization."""

  def decorate(method: Callable[P, R]) -> Callable[P, R]:
    setattr(method, "_entity_validation_field", field)

    return method

  return decorate


def validate_int(value: int, *, minimum: int, maximum: int, field: str) -> None:
  if type(value) is not int or not minimum <= value <= maximum:
    raise ValidationException(f"{field} must be an integer between {minimum} and {maximum}")


def validate_text(value: str, *, minimum: int = 1, maximum: int | None = None) -> None:
  if not isinstance(value, str) or len(value.strip()) < minimum or (maximum is not None and len(value) > maximum):
    raise ValidationException("Invalid text length")

  if value != value.strip():
    raise ValidationException("Text must not have surrounding whitespace")


def require_type[T](value: object, expected: type[T]) -> None:
  """Enforce typed domain boundaries without coercing primitives or other concepts."""
  if not isinstance(value, expected):
    raise ValidationException(f"Expected {expected.__name__}")

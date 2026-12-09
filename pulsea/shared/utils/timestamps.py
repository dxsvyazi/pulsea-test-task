from datetime import datetime, timezone

from pulsea.shared.exceptions import ValidationException


def as_utc(value: datetime) -> datetime:
  """Normalize an aware timestamp without guessing a timezone for naive data."""
  if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
    raise ValidationException("Timestamp must be timezone-aware")

  return value.astimezone(timezone.utc)


def utc_now() -> datetime:
  return datetime.now(timezone.utc)

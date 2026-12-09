from typing import ClassVar


class PulseaError(Exception):
  """Base class for StockLock failures."""


class StaticException(PulseaError):
  """A failure with a fixed, class-level message."""

  message: ClassVar[str]

  def __init__(self) -> None:
    super().__init__(self.message)


class DynamicException(PulseaError):
  """A failure whose message describes the particular violation."""

  def __init__(self, message: str) -> None:
    super().__init__(message)


class ValidationException(DynamicException, ValueError):
  """Invalid input; ValueError compatibility lets Pydantic collect violations."""

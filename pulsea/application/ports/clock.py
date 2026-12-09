from datetime import datetime
from typing import Protocol


class Clock(Protocol):
  def __call__(self) -> datetime:
    """Return the current timezone-aware time in the club's timezone."""
    ...

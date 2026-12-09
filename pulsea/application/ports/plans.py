from collections.abc import Sequence
from typing import Protocol, TypedDict


class RawPlan(TypedDict):
  id: int
  name: str
  session_allowance: int | None
  duration_days: int
  price_rubles: int


class IPlansProvider(Protocol):
  def __call__(self) -> Sequence[RawPlan]: ...

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True, kw_only=True)
class IValueObject[T](ABC):
  value: T

  def __post_init__(self) -> None:
    self.validate(self.value)

  @classmethod
  @abstractmethod
  def validate(cls, value: T) -> None: ...

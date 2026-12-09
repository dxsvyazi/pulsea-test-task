from dataclasses import dataclass
from typing import Any, get_type_hints

from typing_extensions import Sentinel

from pulsea.domain.validation import require_type
from pulsea.domain.value_objects.base import IValueObject
from pulsea.shared.descriptors import cached_classproperty

_unset: Any = Sentinel("_unset")


@dataclass(frozen=True, kw_only=True)
class BaseEntity[T]:
  id: T

  def __post_init__(self) -> None:
    self.validate_types()

  def validate_types(self) -> None:
    for key, expected in self.value_objects.items():
      if (value := getattr(self, key, _unset)) is not _unset:
        require_type(value, expected)

  @cached_classproperty
  def value_objects(cls) -> dict[str, type[IValueObject[Any]]]:
    return {
      key: annotation
      for key, annotation in get_type_hints(cls).items()
      if isinstance(annotation, type) and issubclass(annotation, IValueObject)
    }

  def _set(self, key: str, value: Any) -> None:
    if (expected := self.value_objects.get(key)) is not None:
      if not isinstance(value, IValueObject):
        value = expected(value=value)

      require_type(value, expected)

    object.__setattr__(self, key, value)

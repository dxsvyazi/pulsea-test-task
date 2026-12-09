from abc import ABC
from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from typing import Any, Generic, Protocol, TypeGuard, get_type_hints

from typing_extensions import Sentinel

from pulsea.domain.validation import require_type
from pulsea.domain.value_objects.base import IValueObject
from pulsea.shared.descriptors import cached_classproperty

_unset: Any = Sentinel("_unset")
_skip_bases: tuple[Any, ...] = (object, Generic, ABC, Protocol)


def is_value_object(object: Any) -> TypeGuard[type[IValueObject[Any]]]:
  return isinstance(object, type) and issubclass(object, IValueObject)


def is_validate_decorator(callable: Callable) -> bool:
  return isinstance(callable, classmethod) and get_validate_field(callable) is not None


def get_validate_field(callable: Any) -> str | None:
  return getattr(callable, "_entity_validation_field", None)


def get_validate_entry(method: Callable, cls: Any) -> tuple[str, Callable]:
  if (field := get_validate_field(method)) is None:
    raise ValueError("Invalid method for a validate entry")

  return field, getattr(cls, method.__name__)


@dataclass(frozen=True, kw_only=True)
class BaseEntity[T]:
  id: T

  def __post_init__(self) -> None:
    self.validate_types()
    self.validate()

  def validate(self) -> None:
    for field, validator in self._field_validators.items():
      self._set(field, validator(getattr(self, field)))

  def validate_types(self) -> None:
    for key, expected in self.value_objects.items():
      if (value := getattr(self, key, _unset)) is not _unset:
        require_type(value, expected)

  @cached_classproperty
  def value_objects(cls) -> dict[str, type[IValueObject[Any]]]:
    return {key: annotation for key, annotation in get_type_hints(cls).items() if is_value_object(annotation)}

  @cached_classproperty
  def _field_validators(cls) -> dict[str, Callable[[Any], Any]]:
    attributes: dict[str, Any] = {}
    mro: tuple[Any, ...] = getattr(cls, "__mro__", ())

    for base in reversed(mro):
      if base in _skip_bases:
        continue

      attributes.update(vars(base))

    return dict(map(partial(get_validate_entry, cls=cls), filter(is_validate_decorator, attributes.values())))

  def _set(self, key: str, value: Any) -> None:
    if (expected := self.value_objects.get(key)) is not None:
      if not isinstance(value, IValueObject):
        value = expected(value=value)

      require_type(value, expected)

    if (validator := self._field_validators.get(key)) is not None:
      value = validator(value)

    object.__setattr__(self, key, value)

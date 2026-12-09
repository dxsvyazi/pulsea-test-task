from dataclasses import dataclass
from typing import cast

from pulsea.domain.entities.base import BaseEntity
from pulsea.domain.value_objects.client import ClientName, PhoneNumber


@dataclass(frozen=True, kw_only=True)
class Client[T: int | None = int](BaseEntity[T]):
  id: T = cast(T, None)
  name: ClientName
  phone: PhoneNumber

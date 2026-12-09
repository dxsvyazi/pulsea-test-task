from dataclasses import dataclass

from pulsea.domain.entities.base import BaseEntity
from pulsea.domain.value_objects.client import ClientName, PhoneNumber


@dataclass(frozen=True, kw_only=True)
class Client(BaseEntity[int | None]):
  id: int | None = None
  name: ClientName
  phone: PhoneNumber

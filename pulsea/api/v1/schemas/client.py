from typing import Annotated

from pydantic import AfterValidator, BaseModel, Field, field_validator

from pulsea.api.v1.schemas.membership import MembershipResponse
from pulsea.domain.value_objects.client import ClientName, PhoneNumber
from pulsea.shared.constraints import MAX_NAME_LEN


def _validate_phone(value: str) -> str:
  PhoneNumber.validate(value)
  return value


ClientPhone = Annotated[str, AfterValidator(_validate_phone)]


class RegisterClientRequest(BaseModel):
  name: str = Field(min_length=1, max_length=MAX_NAME_LEN)
  phone: ClientPhone

  @field_validator("name")
  @classmethod
  def validate_name(cls, value: str) -> str:
    if "\x00" in value:
      raise ValueError("Name must not contain NUL characters")

    ClientName.validate(value)
    return value


class ClientResponse(BaseModel):
  id: int
  name: str
  phone: str


class ClientDetailsResponse(ClientResponse):
  active_membership: MembershipResponse | None

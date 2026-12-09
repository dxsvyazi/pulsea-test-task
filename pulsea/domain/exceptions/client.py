from pulsea.domain.exceptions.base import NotFound
from pulsea.shared.exceptions import StaticException


class ClientNotFound(StaticException, NotFound):
  message = "Client not found"


class DuplicatePhoneNumber(StaticException):
  message = "A client with this phone number already exists."

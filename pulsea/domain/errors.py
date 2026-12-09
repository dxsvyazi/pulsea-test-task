from pulsea.shared.exceptions import StaticException


class DuplicatePhoneNumber(StaticException):
  message = "A client with this phone number already exists."


class NoActiveMembership(StaticException):
  message = "The membership cannot be used on the requested date."

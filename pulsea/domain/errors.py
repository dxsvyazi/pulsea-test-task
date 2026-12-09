from pulsea.shared.exceptions import StaticException


class NoActiveMembership(StaticException):
  message = "The membership cannot be used on the requested date."

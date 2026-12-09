from pulsea.shared.exceptions import DynamicException


class NotFound(DynamicException):
  """The requested domain entity does not exist."""

from pulsea.shared.exceptions import StaticException


class ClientNotFound(StaticException):
  message = "The client does not exist."


class PlanNotFound(StaticException):
  message = "The plan does not exist."

from pulsea.shared.exceptions import StaticException


class ActiveMembershipExists(StaticException):
  message = "The client already has an active membership."


class NoActiveMembership(StaticException):
  message = "The membership cannot be used on the requested date."

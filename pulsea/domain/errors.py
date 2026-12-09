from pulsea.shared.exceptions import StaticException


class DuplicatePhoneNumber(StaticException):
  message = "A client with this phone number already exists."


class ActiveMembershipExists(StaticException):
  message = "The client already has an active membership."


class NoActiveMembership(StaticException):
  message = "The membership cannot be used on the requested date."

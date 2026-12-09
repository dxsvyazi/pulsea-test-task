from pulsea.shared.exceptions import StaticException


class NoActiveSession(StaticException):
  message = "No active session"


class SessionTaskMismatch(StaticException):
  message = "The active session belongs to another task"


class TransactionAlreadyActive(StaticException):
  message = "A transaction is already active"


class TransactionTaskRequired(StaticException):
  message = "A transaction requires an asyncio task"

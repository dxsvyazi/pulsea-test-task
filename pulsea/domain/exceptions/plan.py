from pulsea.domain.exceptions.base import NotFound
from pulsea.shared.exceptions import StaticException


class PlanNotFound(StaticException, NotFound):
  message = "The plan does not exist."

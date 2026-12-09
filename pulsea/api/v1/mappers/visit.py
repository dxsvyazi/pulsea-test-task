from pulsea.api.v1.schemas.visit import VisitResponse
from pulsea.domain.entities.visit import Visit


def domain_to_response(visit: Visit) -> VisitResponse:
  assert visit.id is not None
  return VisitResponse(id=visit.id, membership_id=visit.membership_id, checked_in_at=visit.checked_in_at)

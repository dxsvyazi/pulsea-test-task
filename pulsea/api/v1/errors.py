from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from pulsea.domain.exceptions.base import NotFound
from pulsea.domain.exceptions.client import DuplicatePhoneNumber
from pulsea.domain.exceptions.membership import ActiveMembershipExists, NoActiveMembership

_REGISTERED_ERRORS = (NotFound, ActiveMembershipExists, DuplicatePhoneNumber, NoActiveMembership)


async def handle_error(_request: Request, error: Exception) -> JSONResponse:
  if isinstance(error, NotFound):
    status_code = status.HTTP_404_NOT_FOUND
  elif isinstance(error, NoActiveMembership):
    return JSONResponse(status_code=status.HTTP_400_BAD_REQUEST, content={"detail": "Нет активного абонемента"})
  else:
    status_code = status.HTTP_409_CONFLICT

  return JSONResponse(status_code=status_code, content={"detail": str(error)})


def register_error_handlers(app: FastAPI) -> None:
  for error_type in _REGISTERED_ERRORS:
    app.add_exception_handler(error_type, handle_error)

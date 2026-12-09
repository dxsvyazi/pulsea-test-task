from typing import Annotated

from fastapi import Path

from pulsea.shared.constraints import MAX_ENTITY_ID

type ClientId = Annotated[int, Path(gt=0, le=MAX_ENTITY_ID)]

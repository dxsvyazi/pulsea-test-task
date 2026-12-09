from fastapi import APIRouter

from pulsea.api.v1.handlers import client, membership, plan, visit

router = APIRouter()
router.include_router(plan.router)
router.include_router(client.router)
router.include_router(membership.router)
router.include_router(visit.router)

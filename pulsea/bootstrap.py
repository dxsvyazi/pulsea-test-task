from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncEngine
from wireup import AsyncContainer
from wireup.integration.fastapi import get_app_container, setup

from pulsea.api.v1.errors import register_error_handlers
from pulsea.api.v1.router import router
from pulsea.application.usecases.plan import SeedPlans
from pulsea.infrastructure.models.base import BaseORM
from pulsea.project.container import create_container


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
  container = get_app_container(app)

  try:
    engine = await container.get(AsyncEngine)

    async with engine.begin() as connection:
      await connection.exec_driver_sql("BEGIN IMMEDIATE")
      await connection.run_sync(BaseORM.metadata.create_all)

    seed_plans = await container.get(SeedPlans)

    await seed_plans.execute()

    yield
  except BaseException:
    await container.close()
    raise


def create_app(*, container: AsyncContainer | None = None) -> FastAPI:
  app = FastAPI(title="Pulsea", docs_url="/api/docs", lifespan=lifespan)

  app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
  )
  app.include_router(router)

  register_error_handlers(app)

  if container is None:
    container = create_container()

  setup(container, app)

  return app

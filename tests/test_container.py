from pathlib import Path

import pytest
from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncEngine

from pulsea.application.commands.client import RegisterClientCommand
from pulsea.application.commands.membership import PurchaseMembershipCommand
from pulsea.application.usecases.client import GetClient, RegisterClient
from pulsea.application.usecases.membership import PurchaseMembership
from pulsea.application.usecases.plan import ListPlans, SeedPlans
from pulsea.application.usecases.visit import ListVisits, RecordVisit
from pulsea.infrastructure.models.base import BaseORM
from pulsea.project.configs.database import DatabaseSettings
from pulsea.project.container import create_container


@pytest.mark.asyncio
async def test_container_wires_membership_workflow(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
  monkeypatch.chdir(tmp_path)
  monkeypatch.delenv("SERVICE_PLANS_CONFIG_JSON", raising=False)
  database_url = SecretStr(f"sqlite+aiosqlite:///{tmp_path / 'pulsea.sqlite'}")
  container = create_container(DatabaseSettings(pulsea_database_url=database_url))
  try:
    seed_plans = await container.get(SeedPlans)
    engine = await container.get(AsyncEngine)
    async with engine.begin() as connection:
      await connection.run_sync(BaseORM.metadata.create_all)

    await seed_plans.execute()
    plans = await (await container.get(ListPlans)).execute()
    assert [plan.id for plan in plans] == [1, 2, 3]

    register = await container.get(RegisterClient)
    client = await register.execute(RegisterClientCommand(name="Anna", phone="+79991234567"))
    assert client.id is not None
    purchase = await container.get(PurchaseMembership)
    membership = await purchase.execute(PurchaseMembershipCommand(client_id=client.id, plan_id=1))
    get_client = await container.get(GetClient)
    assert (await get_client.execute(client.id)).active_membership == membership

    assert await (await container.get(RecordVisit)).execute(client.id) == 0
    visits = await (await container.get(ListVisits)).execute(client.id)
    assert [visit.membership_id for visit in visits] == [membership.id]
  finally:
    await container.close()

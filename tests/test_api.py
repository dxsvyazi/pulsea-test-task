import json
from asyncio import gather
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import pytest
import pytest_asyncio
from fastapi import FastAPI
from pydantic import SecretStr
from starlette.types import Message

from pulsea.bootstrap import create_app
from pulsea.project.configs.database import DatabaseSettings
from pulsea.project.container import create_container


@pytest.fixture
def database_settings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> DatabaseSettings:
  monkeypatch.chdir(tmp_path)
  monkeypatch.delenv("SERVICE_PLANS_CONFIG_JSON", raising=False)
  return DatabaseSettings(pulsea_database_url=SecretStr(f"sqlite+aiosqlite:///{tmp_path / 'pulsea.sqlite'}"))


@pytest_asyncio.fixture(loop_scope="function")
async def app(database_settings: DatabaseSettings) -> AsyncIterator[FastAPI]:
  app = create_app(container=create_container(database_settings))
  async with app.router.lifespan_context(app):
    yield app


async def request(app: FastAPI, method: str, path: str, *, data: dict[str, object] | None = None) -> tuple[int, Any]:
  messages: list[Message] = []
  path, _, query = path.partition("?")

  async def receive() -> Message:
    return {"type": "http.request", "body": json.dumps(data).encode() if data is not None else b""}

  async def send(message: Message) -> None:
    messages.append(message)

  scope = {
    "type": "http",
    "method": method,
    "path": path,
    "headers": [(b"content-type", b"application/json")],
    "query_string": query.encode("ascii"),
  }
  await app(scope, receive, send)
  return messages[0]["status"], json.loads(messages[1]["body"])


async def register_client(app: FastAPI) -> dict[str, Any]:
  data = {"name": "Anna", "phone": "+79991234567"}
  status, client = await request(app, "POST", "/clients", data=data)
  assert status == 201
  assert client == {"id": client["id"], **data}
  return client


@pytest.mark.asyncio
async def test_register_duplicate_phone(app: FastAPI) -> None:
  client = await register_client(app)
  status, _ = await request(app, "POST", "/clients", data={"name": "Maria", "phone": client["phone"]})
  assert status == 409


@pytest.mark.asyncio
async def test_competing_purchases_persist_one_membership_in_memory(database_settings: DatabaseSettings) -> None:
  settings = database_settings.model_copy(update={"pulsea_database_url": SecretStr("sqlite+aiosqlite:///:memory:")})
  app = create_app(container=create_container(settings))

  async with app.router.lifespan_context(app):
    client = await register_client(app)
    path = f"/clients/{client['id']}"
    results = await gather(*(request(app, "POST", f"{path}/memberships", data={"plan_id": 1}) for _ in range(2)))

    assert sorted(status for status, _ in results) == [201, 409]
    (membership,) = (body for status, body in results if status == 201)
    assert await request(app, "GET", path) == (200, {**client, "active_membership": membership})


@pytest.mark.asyncio
async def test_get_client_by_phone_includes_active_membership(app: FastAPI) -> None:
  client = await register_client(app)
  lookup = "/clients?phone=%2B79991234567"
  assert await request(app, "GET", lookup) == (200, {**client, "active_membership": None})

  status, membership = await request(app, "POST", f"/clients/{client['id']}/memberships", data={"plan_id": 2})
  assert status == 201
  assert await request(app, "GET", lookup) == (200, {**client, "active_membership": membership})


@pytest.mark.asyncio
async def test_get_client_by_phone_requires_an_exact_match(app: FastAPI) -> None:
  await register_client(app)
  assert await request(app, "GET", "/clients?phone=%2B7999123456") == (404, {"detail": "Client not found"})


@pytest.mark.asyncio
@pytest.mark.parametrize("path", ["/clients", "/clients?phone=79991234567", "/clients?phone=%2B7%209991234567"])
async def test_get_client_by_phone_rejects_missing_or_malformed_phone(app: FastAPI, path: str) -> None:
  status, body = await request(app, "GET", path)
  assert status == 422
  assert body["detail"][0]["loc"] == ["query", "phone"]


@pytest.mark.asyncio
async def test_apps_use_separate_databases(app: FastAPI, tmp_path: Path) -> None:
  client = await register_client(app)
  path = f"/clients/{client['id']}"
  other_url = SecretStr(f"sqlite+aiosqlite:///{tmp_path / 'other.sqlite'}")
  other_settings = DatabaseSettings(pulsea_database_url=other_url)
  other_app = create_app(container=create_container(other_settings))

  async with other_app.router.lifespan_context(other_app):
    assert (await request(other_app, "GET", path))[0] == 404
    assert await request(app, "GET", path) == (200, {**client, "active_membership": None})


@pytest.mark.asyncio
async def test_list_plans_and_purchase_membership(app: FastAPI) -> None:
  status, plans = await request(app, "GET", "/plans")
  assert status == 200
  assert [
    (plan["id"], plan["name"], plan["session_allowance"], plan["duration_days"], plan["price_rubles"]) for plan in plans
  ] == [(1, "Разовое", 1, 7, 1000), (2, "8 занятий", 8, 30, 6000), (3, "Безлимит", None, 30, 9000)]

  client = await register_client(app)
  path = f"/clients/{client['id']}"
  purchases = f"{path}/memberships"
  assert await request(app, "GET", path) == (200, {**client, "active_membership": None})
  assert (await request(app, "GET", "/clients/999"))[0] == 404
  assert (await request(app, "POST", "/clients/999/memberships", data={"plan_id": 1}))[0] == 404
  assert (await request(app, "POST", purchases, data={"plan_id": 999}))[0] == 404

  status, membership = await request(app, "POST", purchases, data={"plan_id": 2})
  assert status == 201
  assert membership["client_id"] == client["id"]
  assert membership["plan_id"] == 2
  assert membership["remaining_sessions"] == 8
  assert await request(app, "GET", path) == (200, {**client, "active_membership": membership})
  assert (await request(app, "POST", purchases, data={"plan_id": 3}))[0] == 409


@pytest.mark.asyncio
async def test_visit_exhaustion_and_unlimited_history(app: FastAPI, database_settings: DatabaseSettings) -> None:
  client = await register_client(app)
  path = f"/clients/{client['id']}"
  purchases = f"{path}/memberships"
  visits = f"{path}/visits"
  status, limited = await request(app, "POST", purchases, data={"plan_id": 1})
  assert status == 201
  assert await request(app, "POST", visits) == (201, {"remaining_sessions": 0})
  assert await request(app, "POST", visits) == (400, {"detail": "No active membership"})
  assert (await request(app, "GET", path))[1]["active_membership"] is None

  status, unlimited = await request(app, "POST", purchases, data={"plan_id": 3})
  assert status == 201
  for _ in range(2):
    assert await request(app, "POST", visits) == (201, {"remaining_sessions": None})
  assert (await request(app, "GET", path))[1]["active_membership"]["remaining_sessions"] is None

  restarted = create_app(container=create_container(database_settings))
  async with restarted.router.lifespan_context(restarted):
    status, history = await request(restarted, "GET", visits)
    assert status == 200
    assert [visit["membership_id"] for visit in history] == [unlimited["id"], unlimited["id"], limited["id"]]
    assert [visit["id"] for visit in history] == sorted((visit["id"] for visit in history), reverse=True)
    assert all(visit["checked_in_at"] for visit in history)
    assert len((await request(restarted, "GET", "/plans"))[1]) == 3


@pytest.mark.asyncio
@pytest.mark.parametrize(
  ("method", "path", "data", "location"),
  [
    ("POST", "/clients", {"name": "", "phone": "+79991234567"}, ["body", "name"]),
    ("POST", "/clients", {"name": " ", "phone": "+79991234567"}, ["body", "name"]),
    ("POST", "/clients", {"name": "\x00Anna", "phone": "+79991234567"}, ["body", "name"]),
    ("POST", "/clients", {"name": "Anna", "phone": "+7 9991234567"}, ["body", "phone"]),
    ("POST", "/clients/1/memberships", {"plan_id": True}, ["body", "plan_id"]),
    ("POST", "/clients/1/memberships", {"plan_id": 2**63}, ["body", "plan_id"]),
    ("GET", "/clients/invalid/visits", None, ["path", "id"]),
    ("GET", f"/clients/{2**63}/visits", None, ["path", "id"]),
  ],
)
async def test_request_validation(
  app: FastAPI, method: str, path: str, data: dict[str, object] | None, location: list[str]
) -> None:
  status, body = await request(app, method, path, data=data)
  assert status == 422
  assert body["detail"][0]["loc"] == location

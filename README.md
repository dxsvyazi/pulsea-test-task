# Pulsea

Pulsea is a fitness membership API for a single club. Reception staff can
register clients, sell memberships from a catalog of plans, record check-ins,
and view each client's visit history across memberships.

The API uses Python 3.13, FastAPI, Pydantic, async SQLAlchemy with SQLite
(`aiosqlite`), and Wireup. Business rules live in the domain, and application
use cases own transaction boundaries.

## Contents

- [Development instructions](#development-instructions)
- [Try the API](#try-the-api)
- [API reference](#api-reference)
- [Plans and membership rules](#plans-and-membership-rules)
- [Configuration](#configuration)
- [Architecture and contributing](#architecture-and-contributing)
- [Troubleshooting](#troubleshooting)

## Development instructions

Install Python 3.13, uv, and Make. Run the following from the repository root.
Use curl for the walkthrough or open Swagger UI once the server starts.

```sh
make sync
PULSEA_DATABASE_URL='sqlite+aiosqlite:///./pulsea.sqlite' make run
```

`make sync` installs the locked dependencies from [uv.lock](uv.lock).
`make run` starts `main.py`, which loads the FastAPI app factory. On startup,
the app creates the SQLite schema and seeds the plans. With the file-backed
URL above, clients, memberships, and visits persist across restarts in
`pulsea.sqlite`.

The default listener is `http://127.0.0.1:8000`. Open the
[Swagger UI](http://127.0.0.1:8000/api/docs) or view the
[OpenAPI schema](http://127.0.0.1:8000/openapi.json).

### Make targets

| Target | Equivalent command | Purpose |
| --- | --- | --- |
| `make sync` | `uv sync --locked` | Install locked dependencies, including development tools |
| `make run` | `uv run python main.py` | Start the local API |
| `make env` | `test -e .env \|\| cp .env.example .env` | Create `.env` if it is missing |
| `make lint` | `uv run ruff check .` | Check the project's Ruff rules |
| `make test` | `uv run pytest -q` | Run the test suite |
| `make format` | `uv run ruff check --fix --select I .` followed by `uv run ruff format .` | Sort imports and format Python files in place |

Run `make lint` and `make test` before submitting changes. The test suite
uses isolated SQLite databases, so it can run with the local API stopped and
without configuring a separate database server.

## Try the API

In a second terminal, list the plans and register a client. Use a fresh phone
number each time you repeat the walkthrough.

```sh
BASE_URL=http://127.0.0.1:8000

curl --fail-with-body "$BASE_URL/plans"

curl --fail-with-body -X POST "$BASE_URL/clients" \
  -H 'Content-Type: application/json' \
  -d '{"name":"Anna","phone":"+79991234567"}'

curl --fail-with-body --get "$BASE_URL/clients" \
  --data-urlencode 'phone=+79991234567'
```

Set `CLIENT_ID` to the `id` returned by registration. Buy the one-session
plan and record a visit. The visit returns `201` with
`{"remaining_sessions":0}`.

```sh
CLIENT_ID=1

curl --fail-with-body -X POST "$BASE_URL/clients/$CLIENT_ID/memberships" \
  -H 'Content-Type: application/json' \
  -d '{"plan_id":1}'

curl --fail-with-body -X POST "$BASE_URL/clients/$CLIENT_ID/visits"
```

Repeat the check-in to see the `400` response with
`{"detail":"No active membership"}`.

```sh
curl -i -X POST "$BASE_URL/clients/$CLIENT_ID/visits"
```

The client can now buy the unlimited plan. A check-in returns
`{"remaining_sessions":null}`. Client details show the unlimited membership
as active, and visit history shows the two successful check-ins, newest first.

```sh
curl --fail-with-body -X POST "$BASE_URL/clients/$CLIENT_ID/memberships" \
  -H 'Content-Type: application/json' \
  -d '{"plan_id":3}'

curl --fail-with-body -X POST "$BASE_URL/clients/$CLIENT_ID/visits"
curl --fail-with-body "$BASE_URL/clients/$CLIENT_ID"
curl --fail-with-body "$BASE_URL/clients/$CLIENT_ID/visits"
```

## API reference

Routes are served at the root. Send JSON bodies with
`Content-Type: application/json`. Lists return JSON arrays.

| Method and path | Request body | Success | Business errors |
| --- | --- | --- | --- |
| `GET /plans` | None | `200` with plans ordered by ID | |
| `POST /clients` | `name`, `phone` | `201` with the registered client | `409` for a duplicate phone |
| `GET /clients?phone=...` | None | `200` with client details and `active_membership` for an exact phone match | `404` for an unknown phone |
| `GET /clients/{id}` | None | `200` with client details and `active_membership` | `404` for an unknown client |
| `POST /clients/{id}/memberships` | `plan_id` | `201` with the purchased membership | `404` for an unknown client or plan, `409` for an existing active membership |
| `POST /clients/{id}/visits` | None | `201` with the resulting `remaining_sessions` | `400` with `No active membership` when no membership is eligible, including for an unknown client ID |
| `GET /clients/{id}/visits` | None | `200` with visit history, newest first, or `[]` when there are no visits or the client ID is unknown | |

### Request validation

- `name` is a string of 1–250 characters, with no surrounding whitespace or
  NUL characters.
- `phone` uses international format, such as `+79991234567`. Use a leading
  `+` followed by 2–15 ASCII digits. The first digit must be between
  `1` and `9`. Enter the number without spaces, separators, or an extension.
  Phone lookup requires the `phone` query parameter. Encode the leading `+`
  as `%2B` in the URL or let curl encode it with `--data-urlencode`.
- Client path IDs and `plan_id` are positive integers up to
  `9223372036854775807`. In the request body, send `plan_id` as a JSON
  integer, such as `{"plan_id":2}`.

Business errors return a JSON object with a string `detail`. Invalid inputs
return FastAPI's standard `422` response with a structured `detail` array.

### Response fields

| Response | Fields |
| --- | --- |
| Plan | `id`, `name`, `session_allowance`, `duration_days`, `price_rubles` |
| Client | `id`, `name`, `phone` |
| Client details | Client fields plus `active_membership`, a membership object or `null` |
| Membership | `id`, `client_id`, `plan_id`, `purchase_date`, `last_valid_date`, `remaining_sessions` |
| Check-in | `remaining_sessions` after recording the visit |
| Visit | `id`, `membership_id`, `checked_in_at` |

Membership dates use `YYYY-MM-DD` on the club's calendar
(`Europe/Moscow`). `checked_in_at` is a UTC timestamp. When multiple visits
have the same timestamp, the higher visit ID comes first. Unlimited plans and
memberships use `null` for `session_allowance` and `remaining_sessions`,
respectively. An exhausted limited membership has `0` remaining sessions.

## Plans and membership rules

| ID | Name | Sessions | Duration (days) | Price (RUB) |
| --- | --- | ---: | ---: | ---: |
| 1 | Разовое | 1 | 7 | 1,000 |
| 2 | 8 занятий | 8 | 30 | 6,000 |
| 3 | Безлимит | Unlimited | 30 | 9,000 |

- The purchase day and the last valid day both count. The last valid day is
  `purchase_date + duration_days`. A 7-day plan bought on December 9 is valid
  through December 16 and expires at the start of December 17 in Moscow.
- A membership is active while its term is valid and it has a positive
  balance or unlimited sessions. A client can hold one active membership and
  buy a new one as soon as the previous one expires or runs out of sessions.
- Each successful check-in records one visit against the membership used.
  Limited memberships spend one session per visit. Unlimited memberships
  keep their unlimited balance and still expire at the end of their term.
- SQLite enforces phone uniqueness. A conditional insert rejects purchases
  whose terms overlap a membership with sessions left or unlimited sessions.
  Check-ins start with a conditional insert that checks membership eligibility
  when SQLite acquires its write lock. The visit insert and any session
  decrement commit together or roll back together.

## Configuration

Process environment variables take precedence over values in the repository
root's `.env`. Use `make env` to create a starting file, then choose a
database URL. The example file selects an in-memory database and binds to
`0.0.0.0`. [.env.example](.env.example)

| Variable | Default | Purpose |
| --- | --- | --- |
| `PULSEA_DATABASE_URL` | Required | Async SQLite URL. Use `sqlite+aiosqlite:///./pulsea.sqlite` for a persistent local file or `sqlite+aiosqlite:///:memory:` for disposable data in a single process. |
| `SERVICE_HOST` | `127.0.0.1` | API bind address |
| `SERVICE_PORT` | `8000` | API port |
| `SERVICE_RELOAD` | `false` | Restart the local server when source files change |
| `SERVICE_WORKERS` | `1` | Uvicorn worker count |
| `SERVICE_PLANS_CONFIG_JSON` | Repository `plans.json` | Path to the startup plan catalog |

Startup inserts missing plan IDs and preserves existing plan rows. To try
different seed terms, point the app at a fresh SQLite file and a different
catalog. [plans.json](plans.json)

## Architecture and contributing

Pulsea uses hexagonal architecture. HTTP handlers validate requests and call
application use cases. The use cases coordinate domain services and
repositories through ports. The domain owns membership eligibility and
session consumption. Infrastructure handles database queries, mapping, and
transactions, and Wireup connects the adapters at startup.

| Location | Responsibility |
| --- | --- |
| `main.py`, `pulsea/bootstrap.py`, `pulsea/project/` | Server entry point, FastAPI factory and lifespan, settings, and dependency wiring |
| `pulsea/api/v1/` | HTTP handlers, request and response schemas, mappers, and error translation |
| `pulsea/application/` | Commands, use cases, transaction boundaries, and clock and unit-of-work ports |
| `pulsea/domain/` | Entities, value objects, business rules and errors, and repository ports |
| `pulsea/infrastructure/` | SQLAlchemy models, repositories, ORM mappers, SQLite unit of work, and JSON plan loading |
| `pulsea/shared/` | Shared constraints and primitives |
| `tests/` | Domain, API, persistence, transaction, and dependency wiring tests |

The tests cover duplicate phone registration, conflicting purchases,
exhausted and unlimited memberships, expiry boundaries, concurrent use of
the final session, and rollback when a check-in fails. Follow the repository
guide and Ruff configuration when contributing. [AGENTS.md](AGENTS.md),
[ruff.toml](ruff.toml)

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Startup reports a missing database URL | Set `PULSEA_DATABASE_URL` in the shell or in `.env`. Run from the repository root so the app can read `.env`. |
| Startup cannot open the SQLite database | For a file-backed URL, ensure the parent directory exists and the process can write to it. Relative paths resolve from the working directory. |
| Data disappears after a restart | Check for `:memory:` in the configured URL. Use a file-backed URL for persistent data. |
| The example request cannot connect | Check that startup completed and that the request uses the configured host and port. |
| Registration in the walkthrough returns `409` | Use a fresh phone number when repeating the example against the same database. |

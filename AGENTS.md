# Pulsea agent guide

## Project scope

Pulsea is a single-club fitness membership API. Reception staff register
clients, sell memberships, and record visits. This guide defines the project
architecture, required API behavior, and acceptance checks.

Use the local Python 3.13 baseline and the dependencies in `pyproject.toml` and
`uv.lock`: FastAPI, Pydantic, async SQLAlchemy with `aiosqlite`, Wireup, and
pytest. SQLite startup should create the schema and idempotently seed plans.
The assignment excludes Docker, migrations, deployment, authorization, a
frontend, and payment processing. The existing Docker files and related Make
targets are outside the required launch workflow.

## Architecture

Use a hexagonal architecture. Model membership eligibility and session
consumption in the domain, orchestrate workflows in application use cases, and
connect HTTP and SQLite through adapters. Add modules within these boundaries.

| Location | Responsibility |
| --- | --- |
| `main.py`, `pulsea/bootstrap.py`, `pulsea/project/` | Process entry point, FastAPI app factory and lifespan, settings, and Wireup composition. |
| `pulsea/api/` | Thin HTTP handlers, Pydantic request and response schemas, mapping to commands and responses, and domain/application error translation. |
| `pulsea/application/` | Typed commands, use cases with `execute(...)`, and ports for cross-cutting dependencies such as a unit of work or clock. Use cases coordinate repositories and own transaction boundaries. |
| `pulsea/domain/` | Framework-independent entities, business errors, guarded state changes, and repository ports. Use value objects or domain services where they capture a real invariant. |
| `pulsea/infrastructure/` | SQLite and SQLAlchemy models, explicit ORM/domain mapping, async repository implementations, and the concrete unit of work. |
| `pulsea/shared/` | Small, genuinely shared primitives. |

Keep the dependency direction inward. HTTP handlers invoke use cases. Use cases
depend on domain types and ports, and infrastructure implements those ports.
Keep FastAPI, Pydantic transport schemas, SQLAlchemy, and Wireup out of the
domain. Let repositories participate in the use case's unit of work and leave
commit and rollback to that boundary. Inject dependencies at composition time.
Use SQLite-compatible transaction and constraint mechanisms for invariants.

For example, the visit handler validates the client ID and calls the visit use
case. Within one unit of work, the use case loads the membership through a
repository port, checks eligibility through the domain model, and persists the
visit and any session decrement. The HTTP adapter maps the result to the
remaining session count or translates the business error into the required 400.

## Domain entities

Define the entities in `pulsea/domain/entities/` using the existing
`BaseEntity[T]` for identity. Expose read-only fields and put membership state
changes behind methods that enforce the business rules.

| Entity | Data and responsibility |
| --- | --- |
| `Client` | Client ID, name, and phone. A client can have multiple historical memberships and at most one active membership. Phone uniqueness applies across all clients. |
| `Plan` | Fixed plan ID, name, session allowance, validity in days, and price in rubles. Provides the terms for a new membership. |
| `Membership` | Membership ID, client ID, plan ID, purchase date, last valid date, and remaining sessions. Determines eligibility for a given date and guards consumption of a session. Use `None` for an unlimited allowance and `0` for an exhausted limited membership. Derive active status from the dates and balance. |
| `Visit` | Visit ID, membership ID, and check-in timestamp. Records one successful check-in against the membership used. The membership identifies the client for visit history. |

## Business rules

Seed these fixed plans on app startup. Repeated startup must preserve plan IDs
and existing membership and visit data.

| ID | Name | Sessions | Duration (days) | Price (RUB) |
| --- | --- | ---: | ---: | ---: |
| 1 | Разовое | 1 | 7 | 1,000 |
| 2 | 8 занятий | 8 | 30 | 6,000 |
| 3 | Безлимит | Unlimited | 30 | 9,000 |

- A membership is valid from the purchase day through the additional days
  specified by its plan. Centralize the end-date calculation and active check.
  Test the last valid day and the first expired day with a controlled clock.
- A membership is active while its term is valid and it has sessions remaining
  or is unlimited. At most one membership per client may be active. A client can
  buy a new membership after the previous one expires or runs out of sessions.
- A successful visit records a history entry and consumes one session from a
  limited membership. Unlimited memberships record visits without consuming
  sessions. Return the resulting balance using a consistent representation for
  unlimited memberships.
- Protect duplicate phone registration with a database uniqueness constraint.
  Keep the active-membership check and purchase in one write transaction. Keep
  visit eligibility, any decrement, and visit insertion in one write
  transaction. Ensure competing requests cannot create two active memberships
  or consume the same final session. Roll back the entire operation on failure.

## HTTP contract

Serve the assignment paths at the root. Preserve FastAPI's standard 422
validation responses for invalid inputs, including an empty name or malformed
values.

| Method | Path | Expected behavior |
| --- | --- | --- |
| GET | `/plans` | 200 with the available plans. |
| POST | `/clients` | Accept `name` and `phone`. Return 201 for creation or 409 for a duplicate phone. |
| GET | `/clients/{id}` | Return 200 with the client and their active membership or `null`. Return 404 for an unknown client. |
| POST | `/clients/{id}/memberships` | Accept `plan_id`. Return 201 for purchase, 404 for an unknown client or plan, or 409 if the client already has an active membership. |
| POST | `/clients/{id}/visits` | Return 201 with the remaining session count after recording a visit, or 400 with `Нет активного абонемента` when there is no active membership. |
| GET | `/clients/{id}/visits` | Return 200 with the client's visit history, newest first. |

`GET /clients?phone=...` is optional. Document the response fields and accepted
phone format in `README.md`.

## Development and verification

- Use `make sync` to install locked dependencies. The configured run entry
  point is `make run` (`uv run python main.py`), which targets
  `pulsea.bootstrap:create_app` when the factory is implemented.
- Follow `ruff.toml` for two-space indentation, double quotes, and a
  120-character line length. Run `make lint` and `make test` for code changes.
- Use pytest with an isolated SQLite database. Cover business rules with
  framework-independent tests and verify HTTP status codes and persistence
  through the API. The assignment requires at least these four cases:
  - Duplicate phone registration returns 409.
  - A visit decrements the session count, and a subsequent visit after
    exhaustion returns 400.
  - Visits on an unlimited membership leave its session allowance unchanged.
  - Buying a second active membership returns 409.
- Type-annotate every test function's parameters, including fixtures and
  parametrized inputs, and declare its return type as `-> None`.
- Add tests that protect project behavior or catch a plausible regression.
  Avoid tests that only confirm behavior Python already guarantees, such as
  a frozen dataclass rejecting direct field assignment.
- For the completed application, document local startup, test commands, and a
  couple of request examples in `README.md`. The assignment's GitHub and chat
  submission steps require a separate user request before publishing or sending.

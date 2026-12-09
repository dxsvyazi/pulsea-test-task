# Pulsea

Run the API locally with Python 3.13 and `uv`.

```sh
make sync
PULSEA_DATABASE_URL=sqlite+aiosqlite:///./pulsea.sqlite make run
```

Startup creates the SQLite schema and seeds the three plans. The API listens
on `http://127.0.0.1:8000` by default, with interactive documentation at `/api/docs`.
Run `make lint` and `make test` to verify the project.

## Requests

Store client phone numbers in international format, for example `+79991234567`.
Use a leading `+` followed by 2 to 15 ASCII digits. The first digit must be
nonzero, and the number must have no spaces, punctuation, or extension.

Register a client, then use the returned `id` to buy a membership. This example
uses client `1` and plan `2`.

```sh
curl -X POST http://127.0.0.1:8000/clients \
  -H 'Content-Type: application/json' \
  -d '{"name":"Anna","phone":"+79991234567"}'

curl -X POST http://127.0.0.1:8000/clients/1/memberships \
  -H 'Content-Type: application/json' \
  -d '{"plan_id":2}'

curl -X POST http://127.0.0.1:8000/clients/1/visits
```

## Responses

| Request | Successful response fields |
| --- | --- |
| `GET /plans` | List of plans with `id`, `name`, `session_allowance`, `duration_days`, and `price_rubles`. |
| `POST /clients` | `id`, `name`, and `phone`. |
| `GET /clients/{id}` | Client fields and `active_membership`, which is a membership object or `null`. |
| `POST /clients/{id}/memberships` | `id`, `client_id`, `plan_id`, `purchase_date`, `last_valid_date`, and `remaining_sessions`. Dates use `YYYY-MM-DD`. |
| `POST /clients/{id}/visits` | `remaining_sessions` after recording the visit. |
| `GET /clients/{id}/visits` | List of visits with `id`, `membership_id`, and `checked_in_at` in UTC, newest first. |

An unlimited plan uses `null` for `session_allowance` and `remaining_sessions`.
An exhausted limited membership has `0` remaining sessions.

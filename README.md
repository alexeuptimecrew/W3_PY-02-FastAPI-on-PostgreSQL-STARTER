# W3_PY-02 FastAPI on PostgreSQL — STARTER

Local practice project for the orders service: a FastAPI API, async SQLAlchemy, Alembic migrations and tests.
Nothing calls a real service. The payment provider and the pricing service are fakes, the database is a SQLite file
created when you run a script, and requests go straight into the app, with no server. Only the PostgreSQL integration
test needs Docker.

## Set up

```bash
uv sync
```

uv installs Python 3.14 and every package into `.venv`. Run everything from this folder with `uv run`.

## Features in this project

| Feature | Run | File | Starts as | Look for |
|---|---|---|---|---|
| Response models + status codes | `uv run python order_models/orders_api.py` | `order_models/orders_api.py` | three `200`s: `risk_score` in the reply, a zero-quantity order stored, `{}` for an unknown id | `201` with no `risk_score` → `422 [('body.lines.0.quantity', ...)]` → `404 {'detail': 'Order not found'}` |
| Dependency injection + test overrides | `uv run python dependency_injection/checkout.py` | `dependency_injection/checkout.py` | `!! charged a REAL card` → `ch_live_7731` → `[]` | no REAL card line → `ch_fake_1` → one charge recorded by the fake |
| async def vs def | `uv run python async_routes/prices.py` | `async_routes/prices.py` | `two requests took 2.0s` | `two requests took 1.0s` (about) |
| Async sessions + eager loading | `uv run python orders_database/orders_db.py` | `orders_database/orders_db.py` | a crash: `'Order.lines' is not available due to lazy='raise'` | `200` with the lines → `404` → `connections still checked out: 0` |
| Reviewing a migration | see *Migrations* below | `schema_migrations/migrations/versions/3f1c9a_add_shipping_method.py` | the draft fails: `Cannot add a NOT NULL column with default value NULL` | `1 ana@example.com 19.00 standard` → `No new upgrade operations detected.` |
| API tests without a server | `uv run pytest tests/api` | `tests/api/test_orders_api.py` | `5 passed` | `5 passed` |
| Contract tests (Schemathesis + drift) | `uv run pytest tests/contract` | `tests/contract/ + orders/main.py` | `3 failed` until `orders/main.py` declares the 404 + the price format | `3 passed` |
| Integration tests on PostgreSQL 18 | `uv run pytest tests/integration` | `tests/integration/` | `1 passed` (needs Docker) | `1 passed` (needs Docker) |
| ASGI by hand | `uv run python asgi_by_hand/raw_asgi.py` | `asgi_by_hand/raw_asgi.py` | `scope: GET /orders/42` → `200 text/plain order 42` | `scope: GET /orders/42` → `200 text/plain order 42` |
| Route order | `uv run python route_order/routes.py` | `route_order/routes.py` | second line `422 [['path', 'order_id']]` | second line `200 {'recent': 5}` |
| One guard for a whole router | `uv run python api_router/router.py` | `api_router/router.py` | `401`, `401`, `200`, `200` | `401`, `401`, `200`, `200` |
| Settings, pool + drivers | `ORDERS_POOL_SIZE=8 uv run python app_settings/settings_demo.py` | `app_settings/settings_demo.py` | `reading settings` once → `Pool size: 8` → `psycopg` | `reading settings` once → `Pool size: 8` → `psycopg` |

## How to use (starter)

The first four features and the migration each have one file with `TODO` comments. Open it, write or paste the
snippet from the lesson in place of the TODO, and run the same command: the output changes from *Starts as* to
*Look for*. Everything around the TODO already lines up, so nothing else needs editing.

The contract tests start red on purpose: they find two gaps in `orders/main.py` (the price format and the missing
404). Route order starts with its routes in the wrong order. Both are fixed live in class.

## Migrations

```bash
cd schema_migrations
uv run alembic upgrade a81b02        # the table as production has it today
uv run python seed.py                # one real order: total 19.00
uv run alembic upgrade head          # the revision under review
uv run python show.py                # expect: 1 ana@example.com 19.00 standard
uv run alembic downgrade base && uv run alembic upgrade head && uv run alembic check
rm shop.db                           # start again from scratch
```

Preview the SQL without running it: `uv run alembic upgrade a81b02:head --sql`.

## Serve something for real

```bash
cd asgi_by_hand && uv run uvicorn raw_asgi:app --reload
curl -i localhost:8000/orders/42
```

## Tests

```bash
uv run pytest                        # API + contract tests, no Docker
uv run pytest tests/integration      # starts PostgreSQL 18 in Docker, applies the migrations in ./migrations
```

## Layout

```
order_models/          dependency_injection/    async_routes/       orders_database/
schema_migrations/     the Alembic project for reviewing a migration (SQLite file: shop.db)
orders/                the API the tests exercise (main.py) + its SQLAlchemy models (models.py)
migrations/            orders/models.py's migrations, used by the integration tests
tests/api/  tests/contract/  tests/integration/
asgi_by_hand/          route_order/             api_router/         app_settings/
```

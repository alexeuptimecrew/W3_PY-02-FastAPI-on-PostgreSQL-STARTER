# W3_PY-02 — FastAPI on PostgreSQL · STARTER

A small orders service built as an API: FastAPI request and response models, `Depends`, async routes, async
SQLAlchemy 2.1, a migration to review with Alembic, and API, contract and integration tests. It walks all twelve lesson
topics. Every outside service is faked in the repo, so it runs **offline with nothing but uv**. The one exception is
the PostgreSQL integration test, which needs Docker.

## Run it

```bash
uv sync                                          # installs Python 3.14 + every package into .venv
uv run python order_models/orders_api.py         # each topic's script prints its payoff
uv run pytest                                    # API + contract tests (no Docker)
uv run pytest tests/integration                  # PostgreSQL 18 in Docker
```

The scripts for topics 1–4 and 9–12 are listed in the map below: run each with `uv run python <file>`.
Topic 12 reads `ORDERS_POOL_SIZE` from the environment: `ORDERS_POOL_SIZE=8 uv run python app_settings/settings_demo.py`.

Topic 5 runs from its own folder:

```bash
cd schema_migrations
uv run alembic upgrade a81b02        # the table as production has it today
uv run python seed.py                # one real order: total 19.00
uv run alembic upgrade head          # the revision under review
uv run python show.py                # expect: 1 ana@example.com 19.00 standard
uv run alembic downgrade base && uv run alembic upgrade head && uv run alembic check
rm shop.db                           # start again from scratch
```

To serve topic 9 for real: `cd asgi_by_hand && uv run uvicorn raw_asgi:app --reload`, then `curl -i localhost:8000/orders/42`.

## What's faked, and why

There is **no real backend or network**. The lesson's outside dependencies are replaced by small, deterministic
stand-ins in the repo, so everything runs offline:

| Real thing (lesson) | Faked by | So that… |
| --- | --- | --- |
| PostgreSQL 18 (topics 4 + 5) | a SQLite file through `aiosqlite` (`orders.db`, `schema_migrations/shop.db`) | the same async SQLAlchemy + Alembic code runs with nothing installed; swap in the PostgreSQL URL in the comment |
| uvicorn + a network | `httpx.ASGITransport` in each script's `main()` and in the tests | requests go straight into the app, with no server or port |
| The card payment provider | `CardPaymentClient` (prints instead of charging) + `FakePaymentClient` in `dependency_injection/checkout.py` | you can *see* when a test would have charged a real card |
| The pricing service | `fetch_price_blocking` (`time.sleep`) in `async_routes/prices.py`; `httpx.MockTransport` in `prices_advanced.py` | the blocking vs non-blocking timings are exact and offline |
| The order service behind the API | `FakeService` in `tests/api` + `tests/contract`, swapped in with `app.dependency_overrides` | API + contract tests run without a database |

The pieces that run for real: **FastAPI**, **Pydantic**, **SQLAlchemy 2.1** (async), **Alembic**, **httpx**,
**pytest**, **Schemathesis**, and **Testcontainers** (with Docker, against a real `postgres:18`).

## Topic → file map

| # | Topic | File | Starts as | Payoff to look for |
| --- | --- | --- | --- | --- |
| 1 | Request & response models | `order_models/orders_api.py` | three `200`s: `risk_score` leaks, a zero-quantity order is stored, `{}` for an unknown id | `201` with no `risk_score` → `422 [('body.lines.0.quantity', ...)]` → `404 {'detail': 'Order not found'}` |
| 2 | Depends — ask for what you need | `dependency_injection/checkout.py` | `!! charged a REAL card` → `ch_live_7731` → `[]` | no REAL card line → `ch_fake_1` → one charge recorded by the fake |
| 3 | async def vs def + the lifespan | `async_routes/prices.py` | `two requests took 2.0s` | `two requests took 1.0s` (about); advanced also prints `pricing client closed` |
| 4 | Async SQLAlchemy 2.1 — sessions + eager loading | `orders_database/orders_db.py` | crash: `'Order.lines' is not available due to lazy='raise'` | `200` with the lines → `404` → `connections still checked out: 0` |
| 5 | Alembic — migrations you review | `schema_migrations/migrations/versions/3f1c9a_add_shipping_method.py` | the draft fails: `Cannot add a NOT NULL column with default value NULL` | `1 ana@example.com 19.00 standard` → `No new upgrade operations detected.` |
| 6 | Testing the API in process | `tests/api/test_orders_api.py`, `orders/main.py` | `5 passed` | `5 passed` |
| 7 | The OpenAPI contract | `tests/contract/` (`test_contract.py`, `test_drift.py`, `orders-api.yaml`), `orders/main.py` | `3 failed` until `orders/main.py` declares the 404 + the price format | `3 passed` |
| 8 | Integration tests on PostgreSQL (Testcontainers) | `tests/integration/`, `orders/models.py`, `migrations/` | `1 passed` (needs Docker) | `1 passed` (needs Docker) |
| 9 | Under the hood — ASGI, uvicorn + FastAPI | `asgi_by_hand/raw_asgi.py` | `scope: GET /orders/42` → `200 text/plain order 42` | `scope: GET /orders/42` → `200 text/plain order 42` |
| 10 | Routing — path, query, body + route order | `route_order/routes.py` | second line `422 [['path', 'order_id']]` | second line `200 {'recent': 5}` |
| 11 | APIRouter — one guard for a group | `api_router/router.py` | `401`, `401`, `200`, `200` | `401`, `401`, `200`, `200` |
| 12 | Settings, pools + drivers | `app_settings/settings_demo.py` | `reading settings` once → `Pool size: 8` → `psycopg` | `reading settings` once → `Pool size: 8` → `psycopg` |

### The `TODO` files

Topics 1–5 each have one file with `TODO` comments. Write or paste the snippet from the lesson in place of the TODO,
then run the same command: the output changes from *Starts as* to *Payoff to look for*. Everything around the TODO
already lines up, so nothing else needs editing. Until then, `ruff check` flags a few unused imports in those files:
they're the tools the TODO needs.

Topics 7 and 10 start in their "before" state on purpose: the contract tests find two gaps in `orders/main.py`, and
the routes in `route_order/routes.py` are in the wrong order. Both are fixed live in class.

## A few honest adaptations

- Topics 4 and 5 run on SQLite so nobody needs Docker in class. The code is the lesson's async SQLAlchemy + Alembic
  code. Only the URL changes for PostgreSQL, where the draft migration fails with
  `column "total_amount" of relation "orders" contains null values` instead of SQLite's message.
- The scripts call the app in process instead of through uvicorn. The test transport skips the lifespan, so the
  scripts that need it (topic 3's advanced version, topic 4) start it themselves with `async with lifespan(app)`.
- `uv run pytest` leaves out `tests/integration`, because that one needs Docker; it pulls `postgres:18` on its first run.
- `orders/models.py` + `migrations/` (used by topic 8) are separate from `schema_migrations/` (topic 5), so each
  topic's database shape stays exactly as the lesson shows it.

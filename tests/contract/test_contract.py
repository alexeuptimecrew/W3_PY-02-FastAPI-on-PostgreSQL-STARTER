from collections.abc import Iterator
from typing import Any

import pytest
import schemathesis

from orders.main import OrderCreate, app, get_order_service

ORDER = {"id": 1, "customer_email": "ana@example.com", "status": "new", "total": "19.00", "lines": []}


class FakeService:
    async def get(self, order_id: int) -> dict[str, Any] | None:
        return ORDER if order_id == 1 else None

    async def place(self, data: OrderCreate) -> dict[str, Any]:
        return ORDER


@pytest.fixture(autouse=True)
def fake_service() -> Iterator[None]:
    app.dependency_overrides[get_order_service] = lambda: FakeService()
    yield
    app.dependency_overrides = {}


schema = schemathesis.openapi.from_asgi("/openapi.json", app)


@schema.parametrize()
def test_responses_match_schema(case: schemathesis.Case) -> None:
    case.call_and_validate()

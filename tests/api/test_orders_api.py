from collections.abc import AsyncIterator, Iterator
from typing import Any

import httpx
import pytest
import pytest_asyncio

from orders.main import OrderCreate, app, get_order_service

ORDER = {"id": 1, "customer_email": "ana@example.com", "status": "new", "total": "19.00", "lines": []}


class FakeService:
    def __init__(self) -> None:
        self.placed: list[OrderCreate] = []

    async def get(self, order_id: int) -> dict[str, Any] | None:
        return ORDER if order_id == 1 else None

    async def place(self, data: OrderCreate) -> dict[str, Any]:
        self.placed.append(data)
        return ORDER


@pytest.fixture
def fake() -> Iterator[FakeService]:
    service = FakeService()
    app.dependency_overrides[get_order_service] = lambda: service      # swap the real service
    yield service
    app.dependency_overrides = {}                                        # reset for the next test


@pytest_asyncio.fixture
async def client(fake: FakeService) -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=app)            # straight into the app: no server, no port
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


LINE: dict[str, Any] = {"sku": "A-100", "quantity": 2, "unit_price": "9.50"}
VALID = {"customer_email": "ana@example.com", "lines": [LINE]}


@pytest.mark.asyncio
async def test_create_order_returns_201(client: httpx.AsyncClient, fake: FakeService) -> None:
    r = await client.post("/orders", json=VALID)
    assert r.status_code == 201
    assert r.json()["id"] == 1
    assert len(fake.placed) == 1


@pytest.mark.asyncio
async def test_missing_order_is_404(client: httpx.AsyncClient) -> None:
    r = await client.get("/orders/999")
    assert r.status_code == 404
    assert r.json() == {"detail": "Order not found"}


@pytest.mark.asyncio
@pytest.mark.parametrize("bad_line", [{"quantity": 0}, {"unit_price": "9.505"}, {"sku": "A"}])
async def test_bad_input_is_422_and_never_stored(
    client: httpx.AsyncClient, fake: FakeService, bad_line: dict[str, Any]
) -> None:
    body = VALID | {"lines": [LINE | bad_line]}
    r = await client.post("/orders", json=body)
    assert r.status_code == 422
    assert fake.placed == []                            # the service was never called

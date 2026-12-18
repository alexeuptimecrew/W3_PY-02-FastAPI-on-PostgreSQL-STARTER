import asyncio
from decimal import Decimal
from typing import Any

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, field_validator

app = FastAPI()
ORDERS: dict[int, dict[str, Any]] = {}


class OrderLineCreate(BaseModel):
    sku: str
    quantity: int                      # TODO: must be above 0
    unit_price: Decimal


class OrderCreate(BaseModel):
    customer_email: str
    lines: list[OrderLineCreate]


# TODO: OrderLineRead + OrderRead -> id, customer_email, status, total, lines (and nothing else)


@app.post("/orders")                   # TODO: 201 Created + only the OrderRead fields go out
async def create_order(data: OrderCreate) -> Any:
    order_id = len(ORDERS) + 1
    ORDERS[order_id] = {
        "id": order_id,
        "customer_email": data.customer_email,
        "status": "new",
        "total": sum((line.quantity * line.unit_price for line in data.lines), Decimal("0")),
        "risk_score": 87,              # internal only: must never reach the client
        "lines": [line.model_dump() for line in data.lines],
    }
    return ORDERS[order_id]


@app.get("/orders/{order_id}")         # TODO: same response model
async def get_order(order_id: int) -> Any:
    return ORDERS.get(order_id, {})    # TODO: unknown id -> 404 "Order not found"


def show(r: httpx.Response) -> None:
    body = r.json()
    if r.status_code == 422:           # just the field path + message of each error
        body = [(".".join(map(str, e["loc"])), e["msg"]) for e in body["detail"]]
    print(r.status_code, body)


async def main() -> None:
    transport = httpx.ASGITransport(app=app)          # calls the app directly, no server
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        line = {"sku": "A-100", "quantity": 2, "unit_price": "9.50"}
        show(await client.post("/orders", json={"customer_email": "Ana@Example.com", "lines": [line]}))
        show(await client.post("/orders", json={"customer_email": "ana", "lines": [line | {"quantity": 0}]}))
        show(await client.get("/orders/99"))


asyncio.run(main())

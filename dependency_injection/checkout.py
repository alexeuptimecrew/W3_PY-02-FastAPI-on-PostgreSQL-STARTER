import asyncio
from collections.abc import AsyncIterator
from decimal import Decimal
from typing import Annotated, Protocol

import httpx
from fastapi import Depends, FastAPI
from pydantic import BaseModel


class PaymentClient(Protocol):
    async def charge(self, email: str, amount: Decimal) -> str: ...


class CardPaymentClient:
    async def charge(self, email: str, amount: Decimal) -> str:
        print(f"!! charged a REAL card: {email} {amount}")
        return "ch_live_7731"


class FakePaymentClient:
    def __init__(self) -> None:
        self.charges: list[tuple[str, Decimal]] = []

    async def charge(self, email: str, amount: Decimal) -> str:
        self.charges.append((email, amount))
        return "ch_fake_1"


class OrderService:
    def __init__(self, payments: PaymentClient) -> None:
        self.payments = payments

    async def place(self, email: str, amount: Decimal) -> dict[str, str]:
        charge_id = await self.payments.charge(email, amount)
        return {"status": "placed", "charge": charge_id}


class OrderIn(BaseModel):
    customer_email: str
    amount: Decimal


app = FastAPI()

# TODO: get_payments() -> gives back the real CardPaymentClient
# TODO: get_order_service(...) -> builds an OrderService from whatever get_payments gives it


@app.post("/orders", status_code=201)
async def create_order(data: OrderIn) -> dict[str, str]:
    print("handler runs")
    service = OrderService(payments=CardPaymentClient())     # TODO: ask FastAPI for the service instead
    return await service.place(data.customer_email, data.amount)


async def main() -> None:                                    # plays the part of a test
    fake = FakePaymentClient()
    # TODO: make get_payments give back `fake` for this run, then undo it afterwards
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.post("/orders", json={"customer_email": "ana@example.com", "amount": "19.00"})
    print(r.status_code, r.json(), fake.charges)


asyncio.run(main())

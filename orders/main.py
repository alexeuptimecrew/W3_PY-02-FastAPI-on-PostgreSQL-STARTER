from decimal import Decimal
from typing import Annotated, Any, Protocol

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field


class OrderLineCreate(BaseModel):
    sku: str = Field(min_length=3, max_length=32)
    quantity: int = Field(gt=0, le=1000)
    unit_price: Decimal = Field(gt=0, max_digits=10, decimal_places=2)


class OrderCreate(BaseModel):
    customer_email: str = Field(min_length=3, max_length=254)
    lines: list[OrderLineCreate] = Field(min_length=1)


class OrderLineRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    sku: str
    quantity: int
    unit_price: Decimal


class OrderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    customer_email: str
    status: str
    total: Decimal
    lines: list[OrderLineRead]


class OrderService(Protocol):
    async def get(self, order_id: int) -> Any: ...
    async def place(self, data: OrderCreate) -> Any: ...


def get_order_service() -> OrderService:
    raise NotImplementedError("wired to PostgreSQL in the real app")


app = FastAPI()


@app.post(
    "/orders",
    response_model=OrderRead,
    status_code=201,
    responses={400: {"description": "Body is not JSON"}},      # a body that isn't JSON at all
)
async def create_order(
    data: OrderCreate, service: Annotated[OrderService, Depends(get_order_service)]
) -> Any:
    return await service.place(data)


@app.get("/orders/{order_id}", response_model=OrderRead)
async def get_order(order_id: int, service: Annotated[OrderService, Depends(get_order_service)]) -> Any:
    order = await service.get(order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")
    return order

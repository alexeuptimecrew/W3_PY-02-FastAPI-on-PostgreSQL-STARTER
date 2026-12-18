import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from decimal import Decimal
from pathlib import Path
from typing import Annotated, Any

import httpx
from fastapi import Depends, FastAPI, HTTPException, Request
from pydantic import BaseModel, ConfigDict
from sqlalchemy import ForeignKey, Numeric, String, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, selectinload

DATABASE_URL = "sqlite+aiosqlite:///orders.db"     # PostgreSQL: postgresql+asyncpg://orders:secret@localhost/orders


class Base(DeclarativeBase):
    pass


class Order(Base):
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(primary_key=True)
    customer_email: Mapped[str] = mapped_column(String(254))
    status: Mapped[str] = mapped_column(String(20), default="new")
    total: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    lines: Mapped[list["OrderLine"]] = relationship(back_populates="order", lazy="raise")


class OrderLine(Base):
    __tablename__ = "order_lines"
    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"))
    sku: Mapped[str] = mapped_column(String(32))
    quantity: Mapped[int]
    unit_price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    order: Mapped[Order] = relationship(back_populates="lines")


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


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    engine = create_async_engine(DATABASE_URL)                       # once, at startup
    app.state.engine = engine
    app.state.session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with engine.begin() as conn:                               # demo only: Alembic owns this next
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


app = FastAPI(lifespan=lifespan)


async def get_session(request: Request) -> AsyncSession:
    # TODO: one session per request, closed when the request is done
    return request.app.state.session_factory()


class SqlOrderRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, order_id: int) -> Order | None:
        stmt = select(Order).where(Order.id == order_id)          # TODO: the lines must come back too
        return (await self.session.execute(stmt)).scalar_one_or_none()


def get_repo(session: Annotated[AsyncSession, Depends(get_session)]) -> SqlOrderRepository:
    return SqlOrderRepository(session)


@app.get("/orders/{order_id}", response_model=OrderRead)
async def get_order(order_id: int, repo: Annotated[SqlOrderRepository, Depends(get_repo)]) -> Any:
    order = await repo.get(order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


# TODO (Advanced): POST /orders -> saves an order with its lines, answers 201 with OrderRead


async def main() -> None:
    Path("orders.db").unlink(missing_ok=True)
    async with lifespan(app):                     # the test transport skips lifespan -> run it ourselves
        async with app.state.session_factory() as session:          # one order with one line
            session.add(Order(customer_email="ana@example.com", total=Decimal("19.00"),
                              lines=[OrderLine(sku="A-100", quantity=2, unit_price=Decimal("9.50"))]))
            await session.commit()
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            for r in [await client.get("/orders/1"), await client.get("/orders/2")]:
                print(r.status_code, r.json())
        print("connections still checked out:", app.state.engine.pool.checkedout())     # expect: 0


asyncio.run(main())

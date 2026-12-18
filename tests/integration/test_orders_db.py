from decimal import Decimal

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from orders.models import Order, OrderLine, get_order_with_lines


@pytest.mark.asyncio
async def test_lines_are_loaded(session: AsyncSession) -> None:
    order = Order(customer_email="ana@example.com", total=Decimal("19.00"),
                  lines=[OrderLine(sku="A-100", quantity=2, unit_price=Decimal("9.50"))])
    session.add(order)
    await session.commit()
    session.expunge_all()                       # forget the in-memory copy -> the next load hits the database

    loaded = await get_order_with_lines(session, order.id)
    assert loaded is not None
    assert [line.sku for line in loaded.lines] == ["A-100"]

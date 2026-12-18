from decimal import Decimal

from sqlalchemy import Numeric, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Order(Base):                           # the model AFTER the change: total renamed, shipping_method added
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(primary_key=True)
    customer_email: Mapped[str] = mapped_column(String(254))
    status: Mapped[str] = mapped_column(String(20), default="new")
    total_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    shipping_method: Mapped[str] = mapped_column(String(20))

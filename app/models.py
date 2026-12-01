"""Tables: clients, catalog, deals, sales."""

from __future__ import annotations

import enum
from datetime import date, datetime

from sqlalchemy import Date, DateTime, Enum, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class Temperature(str, enum.Enum):
    hot = "hot"
    warm = "warm"
    cold = "cold"


class ClientType(str, enum.Enum):
    boutique = "boutique"
    retailer = "retailer"
    daycare = "daycare"
    online = "online"
    department = "department"


class Category(str, enum.Enum):
    plush = "plush"
    wooden = "wooden"
    stem = "stem"
    outdoor = "outdoor"
    dolls = "dolls"
    vehicles = "vehicles"
    games = "games"


class Stage(str, enum.Enum):
    lead = "lead"
    qualified = "qualified"
    proposal = "proposal"
    negotiation = "negotiation"
    won = "won"
    lost = "lost"


class SaleStatus(str, enum.Enum):
    pending = "pending"
    packed = "packed"
    shipped = "shipped"
    delivered = "delivered"
    cancelled = "cancelled"


def _enum(kind: type[enum.Enum], length: int = 20):
    return Enum(kind, native_enum=False, length=length, values_callable=lambda items: [i.value for i in items])


def _now() -> datetime:
    return datetime.now()


class Client(Base):
    __tablename__ = "clients"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    company: Mapped[str] = mapped_column(String(160), index=True)
    email: Mapped[str] = mapped_column(String(180), unique=True, index=True)
    phone: Mapped[str] = mapped_column(String(40))
    city: Mapped[str] = mapped_column(String(80))
    client_type: Mapped[ClientType] = mapped_column(_enum(ClientType))
    temperature: Mapped[Temperature] = mapped_column(_enum(Temperature), index=True, default=Temperature.warm)
    notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=_now, onupdate=_now)

    deals: Mapped[list[Deal]] = relationship(back_populates="client")
    sales: Mapped[list[Sale]] = relationship(back_populates="client")


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sku: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(160))
    category: Mapped[Category] = mapped_column(_enum(Category))
    age_range: Mapped[str] = mapped_column(String(16))
    unit_price: Mapped[float] = mapped_column(Float)
    stock: Mapped[int] = mapped_column(Integer, default=0)
    description: Mapped[str] = mapped_column(Text, default="")

    items: Mapped[list[SaleItem]] = relationship(back_populates="product")


class Deal(Base):
    __tablename__ = "deals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id"), index=True)
    title: Mapped[str] = mapped_column(String(180))
    stage: Mapped[Stage] = mapped_column(_enum(Stage), index=True, default=Stage.lead)
    temperature: Mapped[Temperature] = mapped_column(_enum(Temperature), index=True, default=Temperature.warm)
    value: Mapped[float] = mapped_column(Float, default=0)
    expected_close: Mapped[date | None] = mapped_column(Date, nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=_now, onupdate=_now)

    client: Mapped[Client] = relationship(back_populates="deals")
    sales: Mapped[list[Sale]] = relationship(back_populates="deal")

    @property
    def client_company(self) -> str:
        return self.client.company if self.client else ""

    @property
    def client_name(self) -> str:
        return self.client.name if self.client else ""


class Sale(Base):
    __tablename__ = "sales"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_number: Mapped[str] = mapped_column(String(24), unique=True, index=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id"), index=True)
    deal_id: Mapped[int | None] = mapped_column(ForeignKey("deals.id"), nullable=True, index=True)
    status: Mapped[SaleStatus] = mapped_column(_enum(SaleStatus), index=True, default=SaleStatus.pending)
    notes: Mapped[str] = mapped_column(Text, default="")
    order_date: Mapped[datetime] = mapped_column(DateTime, default=_now)

    client: Mapped[Client] = relationship(back_populates="sales")
    deal: Mapped[Deal | None] = relationship(back_populates="sales")
    items: Mapped[list[SaleItem]] = relationship(back_populates="sale", cascade="all, delete-orphan")

    @property
    def client_company(self) -> str:
        return self.client.company if self.client else ""

    @property
    def total(self) -> float:
        return round(sum(item.quantity * item.unit_price for item in self.items), 2)


class SaleItem(Base):
    __tablename__ = "sale_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sale_id: Mapped[int] = mapped_column(ForeignKey("sales.id", ondelete="CASCADE"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True)
    quantity: Mapped[int] = mapped_column(Integer)
    unit_price: Mapped[float] = mapped_column(Float)

    sale: Mapped[Sale] = relationship(back_populates="items")
    product: Mapped[Product] = relationship(back_populates="items")

    @property
    def product_name(self) -> str:
        return self.product.name if self.product else ""

    @property
    def sku(self) -> str:
        return self.product.sku if self.product else ""

    @property
    def line_total(self) -> float:
        return round(self.quantity * self.unit_price, 2)

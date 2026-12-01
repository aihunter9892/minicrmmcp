"""Request and response shapes for the CRM API."""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models import Category, ClientType, SaleStatus, Stage, Temperature


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True, str_strip_whitespace=True)


def _email(value: str) -> str:
    value = value.strip().lower()
    if "@" not in value or value.startswith("@") or value.endswith("@") or " " in value:
        raise ValueError("Enter a real email address.")
    local, _, domain = value.partition("@")
    if not local or "." not in domain:
        raise ValueError("Enter a real email address.")
    return value


class ClientCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=2, max_length=120)
    company: str = Field(min_length=2, max_length=160)
    email: str = Field(max_length=180)
    phone: str = Field(min_length=7, max_length=40)
    city: str = Field(min_length=2, max_length=80)
    client_type: ClientType
    temperature: Temperature = Temperature.warm
    notes: str = Field(default="", max_length=2000)

    @field_validator("email")
    @classmethod
    def check_email(cls, value: str) -> str:
        return _email(value)


class ClientUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str | None = Field(default=None, min_length=2, max_length=120)
    company: str | None = Field(default=None, min_length=2, max_length=160)
    email: str | None = Field(default=None, max_length=180)
    phone: str | None = Field(default=None, min_length=7, max_length=40)
    city: str | None = Field(default=None, min_length=2, max_length=80)
    client_type: ClientType | None = None
    temperature: Temperature | None = None
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("email")
    @classmethod
    def check_email(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _email(value)


class ClientOut(ORMModel):
    id: int
    name: str
    company: str
    email: str
    phone: str
    city: str
    client_type: ClientType
    temperature: Temperature
    notes: str
    created_at: datetime
    updated_at: datetime


class ProductCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    sku: str = Field(min_length=3, max_length=32)
    name: str = Field(min_length=2, max_length=160)
    category: Category
    age_range: str = Field(min_length=1, max_length=16)
    unit_price: float = Field(gt=0, le=10000)
    stock: int = Field(ge=0, le=1_000_000)
    description: str = Field(default="", max_length=2000)

    @field_validator("sku")
    @classmethod
    def sku_upper(cls, value: str) -> str:
        return value.strip().upper()


class ProductUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    sku: str | None = Field(default=None, min_length=3, max_length=32)
    name: str | None = Field(default=None, min_length=2, max_length=160)
    category: Category | None = None
    age_range: str | None = Field(default=None, min_length=1, max_length=16)
    unit_price: float | None = Field(default=None, gt=0, le=10000)
    stock: int | None = Field(default=None, ge=0, le=1_000_000)
    description: str | None = Field(default=None, max_length=2000)

    @field_validator("sku")
    @classmethod
    def sku_upper(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip().upper()


class ProductOut(ORMModel):
    id: int
    sku: str
    name: str
    category: Category
    age_range: str
    unit_price: float
    stock: int
    description: str


class DealCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    client_id: int
    title: str = Field(min_length=3, max_length=180)
    stage: Stage = Stage.lead
    temperature: Temperature = Temperature.warm
    value: float = Field(ge=0, le=10_000_000)
    expected_close: date | None = None
    notes: str = Field(default="", max_length=2000)


class DealUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    client_id: int | None = None
    title: str | None = Field(default=None, min_length=3, max_length=180)
    stage: Stage | None = None
    temperature: Temperature | None = None
    value: float | None = Field(default=None, ge=0, le=10_000_000)
    expected_close: date | None = None
    notes: str | None = Field(default=None, max_length=2000)


class DealOut(ORMModel):
    id: int
    client_id: int
    client_company: str
    client_name: str
    title: str
    stage: Stage
    temperature: Temperature
    value: float
    expected_close: date | None
    notes: str
    created_at: datetime
    updated_at: datetime


class SaleItemIn(BaseModel):
    product_id: int
    quantity: int = Field(gt=0, le=10000)


class SaleItemOut(ORMModel):
    id: int
    product_id: int
    product_name: str
    sku: str
    quantity: int
    unit_price: float
    line_total: float


class SaleCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    client_id: int
    deal_id: int | None = None
    status: SaleStatus = SaleStatus.pending
    notes: str = Field(default="", max_length=2000)
    items: list[SaleItemIn] = Field(min_length=1)


class SaleUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    status: SaleStatus | None = None
    notes: str | None = Field(default=None, max_length=2000)


class SaleOut(ORMModel):
    id: int
    order_number: str
    client_id: int
    client_company: str
    deal_id: int | None
    status: SaleStatus
    notes: str
    order_date: datetime
    total: float
    items: list[SaleItemOut]


class SaleBrief(ORMModel):
    id: int
    order_number: str
    status: SaleStatus
    order_date: datetime
    total: float


class ClientDetail(ClientOut):
    deals: list[DealOut]
    sales: list[SaleBrief]


class StageBucket(BaseModel):
    stage: Stage
    label: str
    count: int
    value: float
    deals: list[DealOut]


class TempBucket(BaseModel):
    temperature: Temperature
    count: int
    value: float


class PipelineOut(BaseModel):
    stages: list[StageBucket]
    by_temperature: list[TempBucket]
    open_value: float
    won_value: float
    lost_value: float


class ClientHeat(BaseModel):
    total: int
    hot: int
    warm: int
    cold: int


class SalesSummary(BaseModel):
    count: int
    revenue: float
    open_orders: int


class DashboardOut(BaseModel):
    clients: ClientHeat
    pipeline: PipelineOut
    sales: SalesSummary
    hot_leads: list[DealOut]
    recent_sales: list[SaleOut]
    low_stock: list[ProductOut]

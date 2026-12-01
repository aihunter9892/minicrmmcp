"""Pipeline board and the morning desk summary."""

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.constants import OPEN_STAGES, STAGE_LABELS
from app.db import get_db
from app.models import Client, Deal, Product, Sale, SaleItem, SaleStatus, Stage, Temperature
from app.schemas import (
    ClientHeat,
    DashboardOut,
    PipelineOut,
    ProductOut,
    SalesSummary,
    StageBucket,
    TempBucket,
)

router = APIRouter()


def build_pipeline(db: Session, temperature: Temperature | None = None) -> PipelineOut:
    stmt = select(Deal).options(joinedload(Deal.client)).order_by(Deal.value.desc(), Deal.id)
    if temperature is not None:
        stmt = stmt.where(Deal.temperature == temperature)
    deals = list(db.scalars(stmt).all())
    buckets: list[StageBucket] = []
    for stage in Stage:
        rows = [deal for deal in deals if deal.stage == stage]
        buckets.append(
            StageBucket(
                stage=stage,
                label=STAGE_LABELS[stage.value],
                count=len(rows),
                value=round(sum(deal.value for deal in rows), 2),
                deals=rows,
            )
        )

    heat: list[TempBucket] = []
    for temp in Temperature:
        rows = [deal for deal in deals if deal.temperature == temp and deal.stage.value in OPEN_STAGES]
        heat.append(
            TempBucket(
                temperature=temp,
                count=len(rows),
                value=round(sum(deal.value for deal in rows), 2),
            )
        )

    def stage_value(names: tuple[str, ...] | set[str]) -> float:
        return round(sum(deal.value for deal in deals if deal.stage.value in names), 2)

    return PipelineOut(
        stages=buckets,
        by_temperature=heat,
        open_value=stage_value(OPEN_STAGES),
        won_value=stage_value({"won"}),
        lost_value=stage_value({"lost"}),
    )


@router.get("/pipeline", response_model=PipelineOut, summary="Deals grouped by stage")
def pipeline(
    temperature: Temperature | None = None,
    db: Session = Depends(get_db),
) -> PipelineOut:
    return build_pipeline(db, temperature)


@router.get("/dashboard", response_model=DashboardOut, summary="Desk totals, hot leads, recent orders")
def dashboard(db: Session = Depends(get_db)) -> DashboardOut:
    counts: dict[str, int] = {}
    for key, count in db.execute(select(Client.temperature, func.count()).group_by(Client.temperature)).all():
        name = key.value if isinstance(key, Temperature) else str(key)
        counts[name] = int(count)
    heat = ClientHeat(
        total=sum(counts.values()),
        hot=counts.get("hot", 0),
        warm=counts.get("warm", 0),
        cold=counts.get("cold", 0),
    )

    revenue = db.scalar(
        select(func.coalesce(func.sum(SaleItem.quantity * SaleItem.unit_price), 0))
        .join(Sale, SaleItem.sale_id == Sale.id)
        .where(Sale.status != SaleStatus.cancelled)
    )
    order_count = db.scalar(
        select(func.count()).select_from(Sale).where(Sale.status != SaleStatus.cancelled)
    ) or 0
    open_orders = db.scalar(
        select(func.count()).select_from(Sale).where(Sale.status.in_([SaleStatus.pending, SaleStatus.packed, SaleStatus.shipped]))
    ) or 0

    hot_stmt = (
        select(Deal)
        .options(joinedload(Deal.client))
        .where(Deal.temperature == Temperature.hot, Deal.stage.in_([Stage(name) for name in OPEN_STAGES]))
        .order_by(Deal.value.desc())
    )
    recent_stmt = (
        select(Sale)
        .options(joinedload(Sale.client), joinedload(Sale.items).joinedload(SaleItem.product))
        .order_by(Sale.order_date.desc(), Sale.id.desc())
        .limit(5)
    )
    low_stmt = select(Product).where(Product.stock < 50).order_by(Product.stock, Product.name)

    return DashboardOut(
        clients=heat,
        pipeline=build_pipeline(db),
        sales=SalesSummary(count=int(order_count), revenue=round(float(revenue or 0), 2), open_orders=int(open_orders)),
        hot_leads=list(db.scalars(hot_stmt).all()),
        recent_sales=list(db.scalars(recent_stmt).unique().all()),
        low_stock=[ProductOut.model_validate(product) for product in db.scalars(low_stmt).all()],
    )

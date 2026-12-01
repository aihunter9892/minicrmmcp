"""Wholesale orders. Creating an order pulls stock. Cancelling puts it back."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.db import get_db
from app.models import Client, Deal, Product, Sale, SaleItem, SaleStatus, Stage
from app.schemas import SaleCreate, SaleOut, SaleUpdate
from app.services import adjust_stock, apply_status_change, next_order_number

router = APIRouter()


def _load_sale(db: Session, sale_id: int) -> Sale:
    stmt = (
        select(Sale)
        .where(Sale.id == sale_id)
        .options(
            joinedload(Sale.client),
            joinedload(Sale.items).joinedload(SaleItem.product),
        )
    )
    sale = db.scalars(stmt).unique().one_or_none()
    if sale is None:
        raise HTTPException(status_code=404, detail="Order not found.")
    return sale


@router.get("", response_model=list[SaleOut], summary="List orders")
def list_sales(
    status: SaleStatus | None = None,
    client_id: int | None = None,
    db: Session = Depends(get_db),
) -> list[Sale]:
    stmt = (
        select(Sale)
        .options(
            joinedload(Sale.client),
            joinedload(Sale.items).joinedload(SaleItem.product),
        )
        .order_by(Sale.order_date.desc(), Sale.id.desc())
    )
    if status is not None:
        stmt = stmt.where(Sale.status == status)
    if client_id is not None:
        stmt = stmt.where(Sale.client_id == client_id)
    return list(db.scalars(stmt).unique().all())


@router.post("", response_model=SaleOut, status_code=201, summary="Book an order")
def create_sale(payload: SaleCreate, db: Session = Depends(get_db)) -> Sale:
    client = db.get(Client, payload.client_id)
    if client is None:
        raise HTTPException(status_code=404, detail="Client not found.")

    deal = None
    if payload.deal_id is not None:
        deal = db.get(Deal, payload.deal_id)
        if deal is None:
            raise HTTPException(status_code=404, detail="Deal not found.")
        if deal.client_id != client.id:
            raise HTTPException(status_code=400, detail="That deal belongs to a different client.")

    if payload.status != SaleStatus.cancelled:
        adjust_stock(db, [(item.product_id, item.quantity) for item in payload.items], -1)

    sale = Sale(
        order_number=next_order_number(db),
        client_id=client.id,
        deal_id=deal.id if deal else None,
        status=payload.status,
        notes=payload.notes,
    )
    db.add(sale)
    db.flush()
    for item in payload.items:
        product = db.get(Product, item.product_id)
        if product is None:
            raise HTTPException(status_code=404, detail=f"Product {item.product_id} not found.")
        db.add(
            SaleItem(
                sale_id=sale.id,
                product_id=product.id,
                quantity=item.quantity,
                unit_price=round(float(product.unit_price), 2),
            )
        )
    if deal is not None and payload.status != SaleStatus.cancelled:
        deal.stage = Stage.won
    db.flush()
    return _load_sale(db, sale.id)


@router.get("/{sale_id}", response_model=SaleOut, summary="One order")
def get_sale(sale_id: int, db: Session = Depends(get_db)) -> Sale:
    return _load_sale(db, sale_id)


@router.patch("/{sale_id}", response_model=SaleOut, summary="Update order status or notes")
def update_sale(sale_id: int, payload: SaleUpdate, db: Session = Depends(get_db)) -> Sale:
    sale = _load_sale(db, sale_id)
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=400, detail="No fields to update.")
    if "status" in changes and changes["status"] is not None:
        apply_status_change(db, sale, changes["status"])
    if "notes" in changes:
        sale.notes = changes["notes"]
    db.flush()
    return _load_sale(db, sale.id)


@router.delete("/{sale_id}", status_code=204, summary="Delete an order and return stock")
def delete_sale(sale_id: int, db: Session = Depends(get_db)) -> None:
    sale = _load_sale(db, sale_id)
    if sale.status != SaleStatus.cancelled:
        adjust_stock(db, [(item.product_id, item.quantity) for item in sale.items], +1)
    db.delete(sale)

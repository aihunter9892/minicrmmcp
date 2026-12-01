"""Deals moving through the wholesale pipeline."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.db import get_db
from app.models import Client, Deal, Sale, Stage, Temperature
from app.schemas import DealCreate, DealOut, DealUpdate

router = APIRouter()


def _load_deal(db: Session, deal_id: int) -> Deal:
    stmt = select(Deal).where(Deal.id == deal_id).options(joinedload(Deal.client))
    deal = db.scalars(stmt).one_or_none()
    if deal is None:
        raise HTTPException(status_code=404, detail="Deal not found.")
    return deal


@router.get("", response_model=list[DealOut], summary="List deals")
def list_deals(
    stage: Stage | None = None,
    temperature: Temperature | None = None,
    client_id: int | None = None,
    db: Session = Depends(get_db),
) -> list[Deal]:
    stmt = select(Deal).options(joinedload(Deal.client)).order_by(Deal.expected_close.is_(None), Deal.expected_close, Deal.id)
    if stage is not None:
        stmt = stmt.where(Deal.stage == stage)
    if temperature is not None:
        stmt = stmt.where(Deal.temperature == temperature)
    if client_id is not None:
        stmt = stmt.where(Deal.client_id == client_id)
    return list(db.scalars(stmt).all())


@router.post("", response_model=DealOut, status_code=201, summary="Open a deal")
def create_deal(payload: DealCreate, db: Session = Depends(get_db)) -> Deal:
    if db.get(Client, payload.client_id) is None:
        raise HTTPException(status_code=404, detail="Client not found.")
    deal = Deal(**payload.model_dump())
    db.add(deal)
    db.flush()
    return _load_deal(db, deal.id)


@router.get("/{deal_id}", response_model=DealOut, summary="One deal")
def get_deal(deal_id: int, db: Session = Depends(get_db)) -> Deal:
    return _load_deal(db, deal_id)


@router.patch("/{deal_id}", response_model=DealOut, summary="Update a deal, including stage and heat")
def update_deal(deal_id: int, payload: DealUpdate, db: Session = Depends(get_db)) -> Deal:
    deal = _load_deal(db, deal_id)
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=400, detail="No fields to update.")
    if "client_id" in changes and db.get(Client, changes["client_id"]) is None:
        raise HTTPException(status_code=404, detail="Client not found.")
    for key, value in changes.items():
        setattr(deal, key, value)
    db.flush()
    return _load_deal(db, deal.id)


@router.delete("/{deal_id}", status_code=204, summary="Delete a deal with no orders")
def delete_deal(deal_id: int, db: Session = Depends(get_db)) -> None:
    deal = _load_deal(db, deal_id)
    sale_id = db.scalar(select(Sale.id).where(Sale.deal_id == deal.id).limit(1))
    if sale_id is not None:
        raise HTTPException(status_code=409, detail="An order is tied to this deal. Keep the deal.")
    db.delete(deal)

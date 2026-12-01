"""Shop and buyer records."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.db import get_db
from app.models import Client, ClientType, Deal, Sale, Temperature
from app.schemas import ClientCreate, ClientDetail, ClientOut, ClientUpdate

router = APIRouter()


def _get_client(db: Session, client_id: int) -> Client:
    client = db.get(Client, client_id)
    if client is None:
        raise HTTPException(status_code=404, detail="Client not found.")
    return client


def _email_taken(db: Session, email: str, ignore_id: int | None = None) -> bool:
    stmt = select(Client.id).where(Client.email == email)
    if ignore_id is not None:
        stmt = stmt.where(Client.id != ignore_id)
    return db.scalar(stmt) is not None


@router.get("", response_model=list[ClientOut], summary="List clients")
def list_clients(
    temperature: Temperature | None = None,
    client_type: ClientType | None = None,
    q: str | None = Query(default=None, description="Match name, shop, city, or email"),
    db: Session = Depends(get_db),
) -> list[Client]:
    stmt = select(Client).order_by(Client.company)
    if temperature is not None:
        stmt = stmt.where(Client.temperature == temperature)
    if client_type is not None:
        stmt = stmt.where(Client.client_type == client_type)
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                Client.name.ilike(like),
                Client.company.ilike(like),
                Client.city.ilike(like),
                Client.email.ilike(like),
            )
        )
    return list(db.scalars(stmt).all())


@router.post("", response_model=ClientOut, status_code=201, summary="Add a client")
def create_client(payload: ClientCreate, db: Session = Depends(get_db)) -> Client:
    if _email_taken(db, payload.email):
        raise HTTPException(status_code=409, detail="A client with that email already exists.")
    client = Client(**payload.model_dump())
    db.add(client)
    db.flush()
    db.refresh(client)
    return client


@router.get("/{client_id}", response_model=ClientDetail, summary="Client with deals and orders")
def get_client(client_id: int, db: Session = Depends(get_db)) -> Client:
    stmt = (
        select(Client)
        .where(Client.id == client_id)
        .options(
            joinedload(Client.deals),
            joinedload(Client.sales).joinedload(Sale.items),
        )
    )
    client = db.scalars(stmt).unique().one_or_none()
    if client is None:
        raise HTTPException(status_code=404, detail="Client not found.")
    return client


@router.patch("/{client_id}", response_model=ClientOut, summary="Update a client")
def update_client(client_id: int, payload: ClientUpdate, db: Session = Depends(get_db)) -> Client:
    client = _get_client(db, client_id)
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=400, detail="No fields to update.")
    if "email" in changes and _email_taken(db, changes["email"], ignore_id=client.id):
        raise HTTPException(status_code=409, detail="A client with that email already exists.")
    for key, value in changes.items():
        setattr(client, key, value)
    db.flush()
    db.refresh(client)
    return client


@router.delete("/{client_id}", status_code=204, summary="Delete a client with no deals or orders")
def delete_client(client_id: int, db: Session = Depends(get_db)) -> None:
    client = _get_client(db, client_id)
    deal_id = db.scalar(select(Deal.id).where(Deal.client_id == client.id).limit(1))
    sale_id = db.scalar(select(Sale.id).where(Sale.client_id == client.id).limit(1))
    if deal_id or sale_id:
        raise HTTPException(status_code=409, detail="Client has deals or orders. Close those first.")
    db.delete(client)

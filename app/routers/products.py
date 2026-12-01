"""Toy catalog."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Category, Product, SaleItem
from app.schemas import ProductCreate, ProductOut, ProductUpdate

router = APIRouter()


def _get_product(db: Session, product_id: int) -> Product:
    product = db.get(Product, product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found.")
    return product


@router.get("", response_model=list[ProductOut], summary="List toys")
def list_products(
    category: Category | None = None,
    q: str | None = None,
    db: Session = Depends(get_db),
) -> list[Product]:
    stmt = select(Product).order_by(Product.name)
    if category is not None:
        stmt = stmt.where(Product.category == category)
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(or_(Product.name.ilike(like), Product.sku.ilike(like)))
    return list(db.scalars(stmt).all())


@router.post("", response_model=ProductOut, status_code=201, summary="Add a toy")
def create_product(payload: ProductCreate, db: Session = Depends(get_db)) -> Product:
    taken = db.scalar(select(Product.id).where(Product.sku == payload.sku))
    if taken is not None:
        raise HTTPException(status_code=409, detail="That SKU already exists.")
    product = Product(**payload.model_dump())
    db.add(product)
    db.flush()
    db.refresh(product)
    return product


@router.get("/{product_id}", response_model=ProductOut, summary="One toy")
def get_product(product_id: int, db: Session = Depends(get_db)) -> Product:
    return _get_product(db, product_id)


@router.patch("/{product_id}", response_model=ProductOut, summary="Update a toy")
def update_product(product_id: int, payload: ProductUpdate, db: Session = Depends(get_db)) -> Product:
    product = _get_product(db, product_id)
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=400, detail="No fields to update.")
    if "sku" in changes:
        taken = db.scalar(select(Product.id).where(Product.sku == changes["sku"], Product.id != product.id))
        if taken is not None:
            raise HTTPException(status_code=409, detail="That SKU already exists.")
    for key, value in changes.items():
        setattr(product, key, value)
    db.flush()
    db.refresh(product)
    return product


@router.delete("/{product_id}", status_code=204, summary="Delete a toy that has never been ordered")
def delete_product(product_id: int, db: Session = Depends(get_db)) -> None:
    product = _get_product(db, product_id)
    used = db.scalar(select(SaleItem.id).where(SaleItem.product_id == product.id).limit(1))
    if used is not None:
        raise HTTPException(status_code=409, detail="This toy is on an order. Keep the SKU.")
    db.delete(product)

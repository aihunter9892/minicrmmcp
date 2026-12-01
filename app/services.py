"""Stock moves and order numbers."""

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Product, Sale, SaleItem, SaleStatus


def adjust_stock(db: Session, lines: list[tuple[int, int]], sign: int) -> None:
    """Apply sign * quantity to each product. sign is -1 when selling, +1 when restocking."""
    touched: dict[int, Product] = {}
    for product_id, quantity in lines:
        product = touched.get(product_id)
        if product is None:
            product = db.get(Product, product_id)
            if product is None:
                raise HTTPException(status_code=404, detail=f"Product {product_id} not found.")
            touched[product_id] = product
        next_stock = product.stock + (sign * quantity)
        if next_stock < 0:
            raise HTTPException(
                status_code=400,
                detail=f"Only {product.stock} left of {product.name} ({product.sku}).",
            )
        product.stock = next_stock


def sale_lines(sale: Sale) -> list[tuple[int, int]]:
    return [(item.product_id, item.quantity) for item in sale.items]


def next_order_number(db: Session) -> str:
    last_id = db.scalar(select(func.max(Sale.id))) or 0
    return f"PC-{1040 + last_id + 1}"


def apply_status_change(db: Session, sale: Sale, new_status: SaleStatus) -> None:
    old = sale.status
    if old == new_status:
        return
    if new_status == SaleStatus.cancelled and old != SaleStatus.cancelled:
        adjust_stock(db, sale_lines(sale), +1)
    elif old == SaleStatus.cancelled and new_status != SaleStatus.cancelled:
        adjust_stock(db, sale_lines(sale), -1)
    sale.status = new_status

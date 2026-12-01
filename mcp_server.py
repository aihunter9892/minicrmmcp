"""MCP server for the Playcrate toy CRM.

Local Cursor starts this over stdio. FastMCP Horizon (FastMCP Gateway) loads the
`mcp` object and serves it over HTTP. Set the hosted entrypoint to `mcp_server.py:mcp`.

Horizon's disk is ephemeral. Set DATABASE_URL on the server to a Postgres URL
if clients, deals, and orders must survive a restart.
"""

from __future__ import annotations

import logging
import os
import sys
import threading
import warnings
from pathlib import Path
from typing import Any

logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

warnings.filterwarnings("ignore", message="Using `httpx` with `starlette.testclient`")

from fastapi.testclient import TestClient  # noqa: E402
from fastmcp import FastMCP  # noqa: E402

from app.main import app as crm_app  # noqa: E402

mcp = FastMCP(
    name="playcrate-crm",
    instructions=(
        "Operate the Playcrate wholesale toy CRM. "
        "Clients are shops and buyers. Lead heat is hot (buying this season), "
        "warm (in conversation), or cold (gone quiet). "
        "Deal stages run lead, qualified, proposal, negotiation, won, lost. "
        "Booking a sale removes stock. Cancelling a sale puts stock back. "
        "Linking a sale to a deal marks that deal won. "
        "Client types: boutique, retailer, daycare, online, department. "
        "Toy categories: plush, wooden, stem, outdoor, dolls, vehicles, games."
    ),
)
server = mcp

_client: TestClient | None = None
_lock = threading.Lock()


def _crm() -> TestClient:
    global _client
    if _client is None:
        _client = TestClient(crm_app)
        _client.__enter__()
    return _client


def _detail(response) -> str:
    try:
        payload = response.json()
    except Exception:
        return response.text
    detail = payload.get("detail", payload)
    if isinstance(detail, list):
        return "; ".join(str(item.get("msg", item)) for item in detail)
    return str(detail)


def _call(method: str, path: str, *, params: dict | None = None, body: dict | None = None) -> Any:
    query = {key: value for key, value in (params or {}).items() if value is not None and value != ""}
    with _lock:
        response = _crm().request(method, path, params=query or None, json=body)
    if response.status_code >= 400:
        raise RuntimeError(f"{response.status_code}: {_detail(response)}")
    if response.status_code == 204:
        return {"ok": True}
    return response.json()


def _changes(**fields: Any) -> dict:
    body = {key: value for key, value in fields.items() if value is not None}
    if not body:
        raise RuntimeError("No fields to update.")
    return body


@mcp.tool
def get_dashboard() -> dict:
    """Morning desk: client heat, open pipeline, hot leads, recent orders, low stock."""
    return _call("GET", "/api/dashboard")


@mcp.tool
def get_pipeline(temperature: str | None = None) -> dict:
    """Deals grouped by stage. temperature filters to hot, warm, or cold."""
    return _call("GET", "/api/pipeline", params={"temperature": temperature})


@mcp.tool
def list_clients(
    temperature: str | None = None,
    client_type: str | None = None,
    q: str | None = None,
) -> list:
    """List shops and buyers. Filter by heat, type, or a search across name, shop, city, and email."""
    return _call("GET", "/api/clients", params={"temperature": temperature, "client_type": client_type, "q": q})


@mcp.tool
def get_client(client_id: int) -> dict:
    """One client, including that shop's deals and orders."""
    return _call("GET", f"/api/clients/{client_id}")


@mcp.tool
def add_client(
    name: str,
    company: str,
    email: str,
    phone: str,
    city: str,
    client_type: str,
    temperature: str = "warm",
    notes: str = "",
) -> dict:
    """Add a shop or buyer. client_type is boutique, retailer, daycare, online, or department. temperature is hot, warm, or cold."""
    return _call(
        "POST",
        "/api/clients",
        body={
            "name": name,
            "company": company,
            "email": email,
            "phone": phone,
            "city": city,
            "client_type": client_type,
            "temperature": temperature,
            "notes": notes,
        },
    )


@mcp.tool
def update_client(
    client_id: int,
    name: str | None = None,
    company: str | None = None,
    email: str | None = None,
    phone: str | None = None,
    city: str | None = None,
    client_type: str | None = None,
    temperature: str | None = None,
    notes: str | None = None,
) -> dict:
    """Edit a client. Send only the fields that should change. temperature is hot, warm, or cold."""
    return _call("PATCH", f"/api/clients/{client_id}", body=_changes(
        name=name,
        company=company,
        email=email,
        phone=phone,
        city=city,
        client_type=client_type,
        temperature=temperature,
        notes=notes,
    ))


@mcp.tool
def delete_client(client_id: int) -> dict:
    """Delete a client that has no deals and no orders."""
    _call("DELETE", f"/api/clients/{client_id}")
    return {"ok": True, "id": client_id}


@mcp.tool
def list_products(category: str | None = None, q: str | None = None) -> list:
    """List toys in the catalog. category is plush, wooden, stem, outdoor, dolls, vehicles, or games."""
    return _call("GET", "/api/products", params={"category": category, "q": q})


@mcp.tool
def get_product(product_id: int) -> dict:
    """One toy: SKU, price, and stock on hand."""
    return _call("GET", f"/api/products/{product_id}")


@mcp.tool
def add_product(
    sku: str,
    name: str,
    category: str,
    age_range: str,
    unit_price: float,
    stock: int = 0,
    description: str = "",
) -> dict:
    """Add a toy. age_range is 0-2, 3-5, 6-8, 9-12, or all. unit_price is the wholesale price."""
    return _call(
        "POST",
        "/api/products",
        body={
            "sku": sku,
            "name": name,
            "category": category,
            "age_range": age_range,
            "unit_price": unit_price,
            "stock": stock,
            "description": description,
        },
    )


@mcp.tool
def update_product(
    product_id: int,
    sku: str | None = None,
    name: str | None = None,
    category: str | None = None,
    age_range: str | None = None,
    unit_price: float | None = None,
    stock: int | None = None,
    description: str | None = None,
) -> dict:
    """Edit a toy. Use stock to receive or correct inventory."""
    return _call("PATCH", f"/api/products/{product_id}", body=_changes(
        sku=sku,
        name=name,
        category=category,
        age_range=age_range,
        unit_price=unit_price,
        stock=stock,
        description=description,
    ))


@mcp.tool
def delete_product(product_id: int) -> dict:
    """Delete a toy that has never been on an order."""
    _call("DELETE", f"/api/products/{product_id}")
    return {"ok": True, "id": product_id}


@mcp.tool
def list_deals(
    stage: str | None = None,
    temperature: str | None = None,
    client_id: int | None = None,
) -> list:
    """List deals. stage is lead, qualified, proposal, negotiation, won, or lost."""
    return _call("GET", "/api/deals", params={"stage": stage, "temperature": temperature, "client_id": client_id})


@mcp.tool
def get_deal(deal_id: int) -> dict:
    """One deal, including the shop name and pipeline stage."""
    return _call("GET", f"/api/deals/{deal_id}")


@mcp.tool
def add_deal(
    client_id: int,
    title: str,
    value: float,
    stage: str = "lead",
    temperature: str = "warm",
    expected_close: str | None = None,
    notes: str = "",
) -> dict:
    """Open a deal for a client. expected_close is YYYY-MM-DD. value is the quote in dollars."""
    body = {
        "client_id": client_id,
        "title": title,
        "value": value,
        "stage": stage,
        "temperature": temperature,
        "notes": notes,
    }
    if expected_close:
        body["expected_close"] = expected_close
    return _call("POST", "/api/deals", body=body)


@mcp.tool
def update_deal(
    deal_id: int,
    client_id: int | None = None,
    title: str | None = None,
    stage: str | None = None,
    temperature: str | None = None,
    value: float | None = None,
    expected_close: str | None = None,
    notes: str | None = None,
) -> dict:
    """Edit a deal. Use stage to move it along the pipeline, and temperature to set hot, warm, or cold."""
    return _call("PATCH", f"/api/deals/{deal_id}", body=_changes(
        client_id=client_id,
        title=title,
        stage=stage,
        temperature=temperature,
        value=value,
        expected_close=expected_close,
        notes=notes,
    ))


@mcp.tool
def delete_deal(deal_id: int) -> dict:
    """Delete a deal that has no orders tied to it."""
    _call("DELETE", f"/api/deals/{deal_id}")
    return {"ok": True, "id": deal_id}


@mcp.tool
def list_sales(status: str | None = None, client_id: int | None = None) -> list:
    """List orders. status is pending, packed, shipped, delivered, or cancelled."""
    return _call("GET", "/api/sales", params={"status": status, "client_id": client_id})


@mcp.tool
def get_sale(sale_id: int) -> dict:
    """One order with line items and the total."""
    return _call("GET", f"/api/sales/{sale_id}")


@mcp.tool
def add_sale(
    client_id: int,
    items: list[dict],
    deal_id: int | None = None,
    status: str = "pending",
    notes: str = "",
) -> dict:
    """Book an order. items is a list of {product_id, quantity}. Stock drops unless status is cancelled. A linked deal is marked won."""
    if not items:
        raise RuntimeError("An order needs at least one toy.")
    lines = []
    for item in items:
        if "product_id" not in item or "quantity" not in item:
            raise RuntimeError("Each line needs product_id and quantity.")
        lines.append({"product_id": int(item["product_id"]), "quantity": int(item["quantity"])})
    body: dict[str, Any] = {"client_id": client_id, "status": status, "notes": notes, "items": lines}
    if deal_id is not None:
        body["deal_id"] = deal_id
    return _call("POST", "/api/sales", body=body)


@mcp.tool
def update_sale(sale_id: int, status: str | None = None, notes: str | None = None) -> dict:
    """Change an order's status or notes. Setting status to cancelled returns the stock."""
    return _call("PATCH", f"/api/sales/{sale_id}", body=_changes(status=status, notes=notes))


@mcp.tool
def delete_sale(sale_id: int) -> dict:
    """Delete an order. Stock comes back unless the order was already cancelled."""
    _call("DELETE", f"/api/sales/{sale_id}")
    return {"ok": True, "id": sale_id}


def main() -> None:
    transport = os.environ.get("MCP_TRANSPORT", "stdio")
    if transport == "http":
        mcp.run(transport="http", host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
        return
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()

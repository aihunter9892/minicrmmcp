"""Playcrate Toys CRM. Wholesale desk for shops, daycares, and the holiday line."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func, select

import app.models  # noqa: F401  (register tables)
from app.db import Base, SessionLocal, engine
from app.models import Client
from app.routers import clients, deals, products, reports, sales
from app.seed import seed

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        existing = db.scalar(select(func.count()).select_from(Client)) or 0
        if existing == 0:
            seed(db)
            db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
    yield


app = FastAPI(
    title="Playcrate Toys CRM",
    version="1.0.0",
    description=(
        "Wholesale CRM for Playcrate, a toy company. "
        "Tracks shop clients, lead heat (hot, warm, cold), the deal pipeline, and sales orders."
    ),
    lifespan=lifespan,
)

app.include_router(clients.router, prefix="/api/clients", tags=["Clients"])
app.include_router(products.router, prefix="/api/products", tags=["Catalog"])
app.include_router(deals.router, prefix="/api/deals", tags=["Deals"])
app.include_router(sales.router, prefix="/api/sales", tags=["Sales"])
app.include_router(reports.router, prefix="/api", tags=["Pipeline"])


@app.get("/api/health", tags=["Meta"], summary="Liveness check")
def health() -> dict:
    return {"status": "ok", "database": "sqlite"}


@app.get("/api", tags=["Meta"], summary="Endpoint index")
def api_index() -> dict:
    return {
        "name": "Playcrate Toys CRM",
        "docs": "/docs",
        "database": "sqlite data/playcrate.db",
        "lead_heat": {
            "hot": "Buying this season. Call this week.",
            "warm": "In conversation. Keep the quote moving.",
            "cold": "Gone quiet. Nurture or archive.",
        },
        "pipeline_stages": ["lead", "qualified", "proposal", "negotiation", "won", "lost"],
        "endpoints": [
            "GET /api/dashboard",
            "GET /api/pipeline?temperature=hot|warm|cold",
            "GET|POST /api/clients",
            "GET|PATCH|DELETE /api/clients/{id}",
            "GET|POST /api/products",
            "GET|PATCH|DELETE /api/products/{id}",
            "GET|POST /api/deals",
            "GET|PATCH|DELETE /api/deals/{id}",
            "GET|POST /api/sales",
            "GET|PATCH|DELETE /api/sales/{id}",
        ],
    }


@app.get("/", include_in_schema=False)
def home() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

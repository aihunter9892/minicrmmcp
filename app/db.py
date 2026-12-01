"""Database connection for the Playcrate CRM."""

import os
import tempfile
from collections.abc import Generator
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

BASE_DIR = Path(__file__).resolve().parent.parent


def _writable_sqlite_path() -> Path:
    """Horizon mounts /app read-only. Fall back to a temp dir when data/ cannot be created."""
    override = os.environ.get("PLAYCRATE_DB", "").strip()
    candidates = [Path(override)] if override else [BASE_DIR / "data" / "playcrate.db"]
    if not override:
        candidates.append(Path(tempfile.gettempdir()) / "playcrate" / "playcrate.db")
    last_error: OSError | None = None
    for path in candidates:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            last_error = exc
            continue
        return path
    raise last_error or OSError("No writable directory for the SQLite database.")


def _engine_url() -> tuple[str, dict]:
    """Postgres when DATABASE_URL is set. Otherwise SQLite on a writable path."""
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        return f"sqlite:///{_writable_sqlite_path().as_posix()}", {"check_same_thread": False}
    if url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url.removeprefix("postgres://")
    elif url.startswith("postgresql://") and "+" not in url.split("://", 1)[0]:
        url = "postgresql+psycopg://" + url.removeprefix("postgresql://")
    return url, {}


_URL, _CONNECT_ARGS = _engine_url()
engine = create_engine(_URL, connect_args=_CONNECT_ARGS, pool_pre_ping=True)


@event.listens_for(engine, "connect")
def _enable_sqlite(dbapi_conn, _record) -> None:
    if engine.dialect.name != "sqlite":
        return
    cursor = dbapi_conn.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA busy_timeout=5000")
    cursor.close()


class Base(DeclarativeBase):
    pass


SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

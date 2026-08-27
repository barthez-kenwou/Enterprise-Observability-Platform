"""
Database access layer. `simulate_slow=True` injects a real `pg_sleep(2)`
into the query — this is what the flagship incident demo
(demo-scenarios/incident-01-slow-postgres-query) toggles on to make P95
latency visibly climb on the RED-method dashboard, and it is a genuine
slow database span, not a synthetic delay in application code — so it
shows up exactly where a real slow query would: as a `db` span under
the request trace, in Tempo.
"""
import logging
import os
from dataclasses import dataclass

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

logger = logging.getLogger(__name__)

DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql://obs_app:changeme_dev_only@postgres:5432/observability_demo"
)

# pool_pre_ping avoids handing out dead connections after Postgres restarts
# — a small but real production-hygiene detail worth keeping in a demo.
engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_size=10, max_overflow=5)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


@dataclass
class Product:
    id: int
    name: str
    description: str
    price_cents: int
    currency: str
    stock: int


def get_product_from_db(product_id: int, simulate_slow: bool = False) -> Product | None:
    with SessionLocal() as session:
        if simulate_slow:
            # Real, visible-in-the-trace artificial latency — deliberately
            # NOT a Python time.sleep(), which would show up as unexplained
            # gap time instead of a proper, investigable database span.
            session.execute(text("SELECT pg_sleep(2)"))

        row = session.execute(
            text(
                "SELECT id, name, description, price_cents, currency, stock "
                "FROM products WHERE id = :id"
            ),
            {"id": product_id},
        ).fetchone()

        if row is None:
            return None
        return Product(*row)


def check_db_connection() -> bool:
    try:
        with SessionLocal() as session:
            session.execute(text("SELECT 1"))
        return True
    except Exception:
        logger.exception("database readiness check failed")
        return False

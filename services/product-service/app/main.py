"""
product-service — FastAPI backend for the "e-commerce" demo scenario.

Endpoint of interest for the flagship incident demo:
  GET /products/{id}?simulate_slow=true   — forces a real pg_sleep(2)
  POST /admin/chaos/slow-queries/{state}  — flips the shared Redis chaos
                                             flag so ALL requests (even ones
                                             that don't pass simulate_slow)
                                             go slow, without redeploying
                                             anything. See
                                             /demo-scenarios/incident-01-slow-postgres-query.
"""
import logging
from dataclasses import asdict

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError

from app.logging_config import configure_logging
from app.db import engine, get_product_from_db, check_db_connection
from app.cache import (
    get_cached_product,
    set_cached_product,
    is_slow_query_chaos_enabled,
    set_slow_query_chaos,
    check_redis_connection,
)
from app.instrumentation import setup_instrumentation

configure_logging()
logger = logging.getLogger("product-service")

app = FastAPI(title="product-service")

# Instrumentation is wired up AFTER the FastAPI app and DB engine exist
# (FastAPIInstrumentor/SQLAlchemyInstrumentor both need a live object to
# instrument), but BEFORE the app starts serving requests.
setup_instrumentation(app, engine)


@app.get("/healthz")
def healthz():
    """Liveness only — deliberately has no external dependency, so it
    can't false-negative just because Postgres/Redis had a hiccup."""
    return {"status": "ok"}


@app.get("/readyz")
def readyz():
    """Readiness — checks the dependencies this service actually needs
    to serve real traffic. Modeled on the Kubernetes liveness/readiness
    split so the pattern carries over cleanly in Phase 2."""
    db_ok = check_db_connection()
    redis_ok = check_redis_connection()
    status = "ok" if db_ok else "degraded"
    body = {"status": status, "postgres": db_ok, "redis": redis_ok}
    return JSONResponse(content=body, status_code=200 if db_ok else 503)


@app.get("/products/{product_id}")
def get_product(product_id: int, simulate_slow: bool = False):
    chaos_enabled = is_slow_query_chaos_enabled()
    force_slow = simulate_slow or chaos_enabled

    if not force_slow:
        cached = get_cached_product(product_id)
        if cached is not None:
            return cached

    try:
        product = get_product_from_db(product_id, simulate_slow=force_slow)
    except OperationalError:
        # A raw SQLAlchemy/psycopg2 traceback must never reach a client —
        # it leaks internal connection details and, unhandled, would show
        # up as a generic 500 instead of a clean, alertable signal. The
        # span this request is part of still records the real exception
        # (auto-instrumentation marks it as an error span either way), so
        # nothing is lost for the trace-based incident investigation —
        # only the HTTP response is sanitized.
        logger.exception("database unavailable while fetching product %s", product_id)
        raise HTTPException(status_code=503, detail="database temporarily unavailable")

    if product is None:
        raise HTTPException(status_code=404, detail="product not found")

    payload = asdict(product)
    if not force_slow:
        set_cached_product(product_id, payload)
    return payload


@app.post("/admin/chaos/slow-queries/{state}")
def toggle_slow_query_chaos(state: str):
    """state: 'on' or 'off'. Used by demo-scenarios/incident-01's trigger
    script — deliberately unauthenticated because this is a lab, not
    production (see docs/roadmap.md Phase 3 for the real auth/RBAC layer
    this would need before going anywhere near a real environment)."""
    if state not in ("on", "off"):
        raise HTTPException(status_code=400, detail="state must be 'on' or 'off'")
    set_slow_query_chaos(state == "on")
    logger.warning("slow_queries chaos toggled %s", state)
    return {"chaos_slow_queries": state}

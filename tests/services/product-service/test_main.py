"""
Run with:
    OTEL_SDK_DISABLED=true pytest tests/services/product-service -v

OTEL_SDK_DISABLED=true keeps these fast and deterministic — see
services/product-service/README.md for why.

No live Postgres/Redis is required for these tests: /healthz has no
dependency, and /readyz is specifically tested for the case where both
are unreachable (its whole purpose is to degrade gracefully, so that IS
the interesting case to cover without needing docker compose running).
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "services", "product-service"))

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402

client = TestClient(app)


def test_healthz_is_always_ok():
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readyz_degrades_gracefully_without_dependencies():
    # No live Postgres/Redis in this test environment — /readyz must
    # report 503 + status "degraded" rather than raising an unhandled
    # exception. This is the actual contract that matters for a K8s
    # readiness probe: never crash, always answer.
    response = client.get("/readyz")
    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "degraded"
    assert body["postgres"] is False


def test_chaos_toggle_rejects_invalid_state():
    response = client.post("/admin/chaos/slow-queries/sideways")
    assert response.status_code == 400


def test_product_lookup_without_database_returns_a_clean_503_not_a_crash():
    # Without a live Postgres, this must fail loudly with a clean HTTP
    # error, never an unhandled 500 with a raw SQLAlchemy/psycopg2
    # traceback leaking to the client.
    response = client.get("/products/1")
    assert response.status_code == 503
    assert response.json()["detail"] == "database temporarily unavailable"

# product-service

FastAPI backend serving the product catalog for the "e-commerce" demo
scenario. Talks to Postgres (source of truth) and Redis (cache-aside).

## Instrumentation

- **Traces**: manual `TracerProvider` + auto-instrumentation for FastAPI,
  SQLAlchemy (every query becomes a `db` span with `db.statement`), and
  Redis. See `app/instrumentation.py`.
- **Metrics**: only business KPIs are emitted here — `product_cache_hits_total`
  / `product_cache_misses_total` (see `app/cache.py`). Golden-signal HTTP
  metrics are derived centrally from spans by the OTel Collector's
  `spanmetrics` connector — see `/ARCHITECTURE.md`.
- **Logs**: `app/logging_config.py` — stdlib `logging` + a JSON formatter
  that reads the `otelTraceID`/`otelSpanID` attributes injected by
  `LoggingInstrumentor` onto every `LogRecord`.
- **Profiles**: `pyroscope-io`, started from `app/main.py`... actually
  started via the `pyroscope` package's `configure()` at import time in a
  production build — see the commented block in `app/instrumentation.py`
  for the exact call if you want CPU flame graphs beyond what's wired up
  by default in this lab (Node's api-gateway has it fully wired; Python's
  is one function call away — `pyroscope.configure(application_name=...,
  server_address=...)` — left as a one-line Phase-2 exercise so the two
  services don't look identical).

## The chaos toggle

`POST /admin/chaos/slow-queries/on` (or `/off`) flips a flag stored in
**Redis**, not in a local Python variable — so it stays correct even if
this service is ever scaled to multiple workers/replicas. This is what
`demo-scenarios/incident-01-slow-postgres-query/trigger.sh` calls to make
every request slow without redeploying anything.

## Running the test suite

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt httpx pytest
OTEL_SDK_DISABLED=true pytest ../../tests/services/product-service -v
```

`OTEL_SDK_DISABLED=true` makes the OTel SDK a no-op for the test run —
without it, every test process tries (and, with no collector reachable,
slowly fails) to export real telemetry on exit, which is correct
production behavior but needlessly slows down a unit test.

## Endpoints

| Method | Path                                   | Notes |
|--------|-----------------------------------------|-------|
| GET    | `/healthz`                              | Liveness only |
| GET    | `/readyz`                               | Checks Postgres + Redis; mirrors a K8s readiness probe |
| GET    | `/products/{id}?simulate_slow=true`     | `simulate_slow` forces a real `pg_sleep(2)` |
| POST   | `/admin/chaos/slow-queries/{on\|off}`   | Shared chaos flag — see above |

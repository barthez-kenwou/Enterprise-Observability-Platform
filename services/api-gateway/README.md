# api-gateway

Demo Express service acting as the public entrypoint for the "e-commerce"
scenario. Receives checkout requests, calls `product-service`, simulates a
payment step.

## Instrumentation

- **Traces**: `@opentelemetry/auto-instrumentations-node` covers Express and
  the outbound HTTP call to `product-service` automatically — no manual
  span code needed for the request/response path.
- **Metrics**: golden-signal (rate/error/duration) metrics are intentionally
  **not** emitted from this service — see `src/metrics.ts`. They're derived
  centrally by the OTel Collector's `spanmetrics` connector from the spans
  above. This service only emits the business metrics that can't be derived
  from a span: `checkout_attempts_total`, `checkout_failures_total`.
- **Logs**: `src/logger.ts` is a structured JSON (pino) logger whose
  `mixin()` injects the active `trace_id`/`span_id` into every line — this
  is what makes a log line clickable back to its trace in Grafana.
- **Profiles**: `@pyroscope/nodejs`, started in `src/instrumentation.ts`.

## Local development (without Docker)

```bash
npm install
cp ../../.env.example .env   # or export the OTEL_* vars yourself
npm run dev
```

Requires an OTel Collector reachable at `OTEL_EXPORTER_OTLP_ENDPOINT`
(defaults to `http://otel-collector:4317`, which only resolves inside the
docker compose network — override it to `http://localhost:4317` for local
dev against `docker compose up otel-collector`).

## Routes

| Method | Path                         | Notes                                                    |
|--------|------------------------------|-----------------------------------------------------------|
| GET    | `/healthz`                   | Liveness only — no downstream dependency checks           |
| POST   | `/api/checkout`               | `{ "productId": 1 }`; `?simulateSlow=true` forwards a chaos flag to product-service — see `/demo-scenarios/incident-01-slow-postgres-query` |

# Quick Start

## Prerequisites

- Docker Engine + the Compose plugin (`docker compose version` should
  work — this repo does not use the legacy standalone `docker-compose`
  binary)
- ~4GB of free RAM for the full stack (Postgres, Redis, the two demo
  services, OTel Collector, Prometheus, Alertmanager, Loki, Tempo,
  Pyroscope, Grafana, and 5 infra exporters — 15 containers total)
- Ports free on the host: 3000, 3001, 3100, 3200, 4317, 4318, 5432,
  6379, 8001, 8888, 8889, 9090, 9093

## Start the platform

```bash
cp .env.example .env
# edit .env if you want non-default credentials
docker compose up -d --build
```

First build takes a few minutes (installing Node/Python dependencies
inside the service images). Subsequent starts are seconds.

## Confirm it's healthy

```bash
docker compose ps
```

Every service should show `healthy` (or, for services without a defined
healthcheck — `load-generator`, `node-exporter`, `cadvisor`, the
exporters — just `running`). If `product-service` or `api-gateway` are
stuck `starting`, they're waiting on `postgres`/`redis` to pass their
own healthchecks first — give it another 15–20 seconds before assuming
something's wrong.

Generate some traffic manually if you don't want to wait for
`load-generator`'s background traffic:
```bash
curl -X POST http://localhost:3001/api/checkout -H 'Content-Type: application/json' -d '{"productId": 1}'
```

## Explore

1. **Grafana** (<http://localhost:3000>) — start on the **Executive
   Overview** dashboard, then drill into **Service RED Method**.
2. **Prometheus** (<http://localhost:9090>) → Status → Targets: every
   scrape target should show `UP`. If `otel-collector` isn't `UP`,
   check `docker compose logs otel-collector`.
3. **Alertmanager** (<http://localhost:9093>) — should be empty on a
   healthy baseline.

Then run the flagship demo:
[`demo-scenarios/incident-01-slow-postgres-query`](../demo-scenarios/incident-01-slow-postgres-query/README.md).

## Tearing down

```bash
docker compose down          # stop, keep volumes (data persists)
docker compose down -v       # stop and wipe all data — start clean
```

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| Grafana dashboards show "No data" everywhere | Give it ~30s after startup for the first scrape/export cycle; if it persists, check `docker compose logs otel-collector` and `docker compose logs prometheus` |
| `product-service` never becomes healthy | Check `docker compose logs postgres` — the init script (`platform/postgres/init.sql`) only runs on a fresh volume; if you changed it after first start, `docker compose down -v` and start again |
| Exemplars don't appear on latency panels | Prometheus needs a few scrape cycles with real traffic flowing before exemplars accumulate — run the load generator (on by default) for a minute first |
| Port already in use | Something else on your host is using one of the ports listed above — either stop it or remap the port in `docker-compose.yml` |

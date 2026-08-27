# Enterprise Observability Platform

**Unified Metrics, Logs, Traces & Profiles.**

A reusable, multi-application observability platform — not "installed
Grafana", but the pipeline, correlation, and alerting layer a Platform
Engineering/SRE team would actually build in front of it. Built as a
public portfolio lab; see [`docs/roadmap.md`](./docs/roadmap.md) for what
this becomes as it grows toward Kubernetes, a DevSecOps security layer,
formal SRE tooling, and a self-service developer platform.

> **Current status: Phase 1 — Core Observability Pipeline.**
> Everything in this repository runs on `docker compose` and has been
> validated against the real config parsers/validators of every
> component it configures (`promtool`, `otelcol-contrib validate`, the
> Loki and Tempo binaries' own `-verify-config`) — see
> [`ARCHITECTURE.md`](./ARCHITECTURE.md) for design rationale and
> [`docs/roadmap.md`](./docs/roadmap.md) for what's next.

## What this demonstrates

- Instrumenting real applications end-to-end with OpenTelemetry
- Understanding distributed systems well enough to reason about
  sampling bias, not just wire up dashboards
- Designing metrics/logs/traces/profiles correlation as a *platform*
  property (declarative provisioning), not a per-dashboard hack
- Defining and alerting on SLOs with multi-window burn rates, the way
  the Google SRE workbook describes it — not just "alert if error
  rate > X"
- Diagnosing a production incident end-to-end, from a dashboard to the
  exact slow query, without leaving Grafana
- Writing infrastructure-as-code that's actually been validated, with
  the receipts to prove it (see [CI](#validation--ci))

## Quick start

```bash
git clone <this-repo>
cd observability-platform
cp .env.example .env
docker compose up -d --build

# wait ~30s, then check everything is healthy
docker compose ps
```

| Tool | URL | Notes |
|---|---|---|
| Grafana | <http://localhost:3000> | credentials from `.env` |
| Prometheus | <http://localhost:9090> | |
| Alertmanager | <http://localhost:9093> | |
| Tempo | <http://localhost:3200> | queried via Grafana, not usually browsed directly |
| Loki | <http://localhost:3100> | same |

Then go straight to the flagship demo:
[`demo-scenarios/incident-01-slow-postgres-query`](./demo-scenarios/incident-01-slow-postgres-query/README.md).
Full step-by-step first-run instructions (including what "healthy" looks
like for each container) are in [`docs/quick-start.md`](./docs/quick-start.md).

## Architecture

```mermaid
flowchart LR
    Apps[api-gateway / product-service] -- OTLP --> OTC[OTel Collector]
    OTC --> TEMPO[(Tempo)]
    OTC --> PROM[(Prometheus)]
    OTC --> LOKI[(Loki)]
    Apps -.profiles.-> PYRO[(Pyroscope)]
    TEMPO & PROM & LOKI & PYRO --> GRAF[Grafana]
    PROM --> AM[Alertmanager]
```

Full rationale — including *why* RED metrics are computed before tail
sampling, not after, and the honest trade-off that creates — lives in
[`ARCHITECTURE.md`](./ARCHITECTURE.md).

## Repository structure

```
platform/            All infrastructure config: OTel Collector, Prometheus
                      (+ rules), Alertmanager, Loki, Tempo, Pyroscope,
                      Grafana provisioning (datasources + dashboards),
                      exporters, Postgres init
services/             Two instrumented demo services + a load generator
demo-scenarios/       Reproducible incidents (start with incident-01)
docs/                 Quick start, runbooks, ADRs, postmortem template, roadmap
tests/                promtool rule unit tests + service unit tests
.github/workflows/    CI: config validation, security scanning, service tests
```

## Tech stack

| Layer | Tool |
|---|---|
| Instrumentation | OpenTelemetry SDKs (Node.js, Python) |
| Collection | OpenTelemetry Collector (Contrib) |
| Metrics | Prometheus + Alertmanager |
| Logs | Grafana Loki |
| Traces | Grafana Tempo |
| Profiles | Grafana Pyroscope |
| Visualization | Grafana |
| Demo services | Express/TypeScript, FastAPI/Python, PostgreSQL, Redis |

## Validation & CI

Every config in `platform/` was checked against its own tool's real
validator while this repository was built, not hand-written and hoped
for:

- `platform/prometheus/**` → `promtool check config`, `promtool check
  rules`, and real `promtool test rules` unit tests
  ([`tests/prometheus`](./tests/prometheus))
- `platform/alertmanager/alertmanager.yml` → `amtool check-config`
- `platform/otel-collector/otel-collector-config.yaml` →
  `otelcol-contrib validate`
- `platform/loki/loki-config.yaml` → the Loki binary's own
  `-verify-config` (this caught two real schema errors during
  development)
- `platform/tempo/tempo.yaml` → the Tempo binary's own `-config.verify`
- Every Grafana dashboard → JSON-schema-valid, checked programmatically
- Both demo services → real dependency installs, real compiler/import
  checks, and real unit tests (`tests/services/`)

All of the above is wired into [`.github/workflows/ci.yml`](./.github/workflows/ci.yml)
so it re-runs on every change. [`security-scan.yml`](./.github/workflows/security-scan.yml)
adds dependency and secret scanning on top.

## Roadmap

This is Phase 1 of 5. See [`docs/roadmap.md`](./docs/roadmap.md) for
Kubernetes/GitOps, the DevSecOps security layer (Falco, Kyverno, Vault,
Cilium/Hubble), chaos engineering, and the Backstage developer portal.

## License

[MIT](./LICENSE)

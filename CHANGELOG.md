# Changelog

All notable changes to this project are documented here.
Format loosely follows [Keep a Changelog](https://keepachangelog.com/).

## [0.1.0] — Phase 1: Core Observability Pipeline

### Added
- OpenTelemetry Collector pipeline: OTLP ingestion, tail sampling
  (100% errors, 100% slow, 10% baseline), pre-sampling RED metrics via
  the `spanmetrics`/`servicegraph` connectors, secret redaction.
- Prometheus + Alertmanager: RED/USE recording rules, multi-window
  multi-burn-rate SLO alerts, symptom-based alerts.
- Loki (native OTLP log ingestion), Tempo (OTLP trace storage),
  Pyroscope (continuous profiling).
- Grafana: full cross-signal correlation provisioning (exemplars,
  trace-to-logs, trace-to-metrics, trace-to-profiles, service map) and
  6 dashboards.
- Two instrumented demo services (`api-gateway` — Node.js/TypeScript,
  `product-service` — Python/FastAPI) plus a load generator.
- Flagship reproducible incident scenario
  (`demo-scenarios/incident-01-slow-postgres-query`).
- CI: config validation (`promtool`, `otelcol-contrib validate`,
  `yamllint`, JSON schema), service builds/tests, dependency and secret
  scanning.
- Documentation: architecture rationale, roadmap, runbooks, ADR,
  postmortem template.

### Known limitations (see `docs/roadmap.md`)
- Single-host `docker compose` only — no Kubernetes yet.
- No runtime security layer (Falco/Kyverno/Vault/Cilium) yet.
- No formal chaos engineering yet.
- No developer portal / self-service CLI yet.

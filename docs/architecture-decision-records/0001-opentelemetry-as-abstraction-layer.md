# ADR 0001: OpenTelemetry as the Only Telemetry API Applications See

- **Status:** Accepted
- **Date:** Phase 1

## Context

Every observability backend (Prometheus, Loki, Tempo, and whatever
replaces any of them later, or whatever a future SaaS migration
requires) has its own client library, wire protocol, and data model.
Wiring applications directly to those client libraries means every
backend swap is a re-instrumentation project across every service.

## Decision

Every application in this platform emits telemetry via the OpenTelemetry
SDK and OTLP, and nothing else. The OTel Collector is the only component
that knows Prometheus, Loki, and Tempo exist (see
`platform/otel-collector/otel-collector-config.yaml`).

## Consequences

**Positive:**
- Backend migrations (e.g. Tempo → a SaaS APM, or adding a second
  metrics backend during a phased migration) are Collector config
  changes, not application code changes.
- Cross-cutting policy (the secret-redaction processor, tail sampling,
  resource tagging) is enforced once, centrally, instead of depending on
  every service implementing it correctly.
- RED metrics can be derived once, from spans, instead of reimplemented
  per service (see `ARCHITECTURE.md`, "Why metrics come from spans, not
  app code") — a new service gets a dashboard row for free.

**Negative / accepted trade-offs:**
- An extra network hop and an extra process (the Collector) between
  every application and every backend, versus writing straight to
  Prometheus/Loki/Tempo. In practice this cost is small (the Collector
  is designed for exactly this and is what every OTel-based platform
  runs), and it's the same trade-off any API gateway or service mesh
  makes for the same reason: a small constant cost in exchange for not
  coupling every caller to every backend's specifics.
- Continuous profiling is the one signal that does NOT go through the
  Collector (see `ARCHITECTURE.md`, "Why profiles bypass the
  Collector") — OTLP profiling support is still experimental
  platform-wide, not just in this repo, so Pyroscope's own SDKs are used
  directly. This is revisited once OTLP profiling stabilizes.

## Alternatives considered

- **Direct backend SDKs per service** (e.g. `prom-client` in Node,
  `psycopg2` query logging to stdout for "logs"): rejected — this is
  exactly the coupling this ADR exists to avoid, and was the pattern the
  original spec explicitly called out as *not* the goal ("ne pas
  simplement installer Grafana").
- **A different abstraction (e.g. a custom internal telemetry
  library)**: rejected — OpenTelemetry is the de facto standard with
  first-class SDKs in every language this platform needs to support
  (see `docs/roadmap.md`), so building a custom equivalent would be
  reinventing (and having to maintain) something the ecosystem already
  solved.

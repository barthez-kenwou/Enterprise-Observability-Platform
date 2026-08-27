# Services

Two small, deliberately realistic demo services exist purely to give the
platform something real to observe. They are not the point of this
repository — the platform is. Each service's own README documents its
specific instrumentation; this file covers what's shared.

| Service | Language | Role |
|---|---|---|
| [`api-gateway`](./api-gateway/) | Node.js / TypeScript | Public entrypoint, calls product-service |
| [`product-service`](./product-service/) | Python / FastAPI | Product catalog, Postgres + Redis |
| [`load-generator`](./load-generator/) | Python | Steady background traffic |

## The golden rule: every service talks OTLP only

No service in this repository imports a Prometheus client library, a
Loki client, or a Tempo client. Every one of them is configured with a
single environment variable, `OTEL_EXPORTER_OTLP_ENDPOINT`, pointing at
the OTel Collector — and nothing else. This is the platform's central
architectural decision; see `/ARCHITECTURE.md` for the full reasoning.

## Why golden-signal metrics aren't emitted by the apps

Both services emit only **business** metrics (checkout attempts, cache
hit ratio) via the OTel Metrics SDK. Request rate, error rate, and
latency (the RED method) are deliberately computed once, centrally, by
the Collector's `spanmetrics` connector from the HTTP/DB spans every
auto-instrumentation library already produces — see
`platform/otel-collector/otel-collector-config.yaml`. Adding a new
service to this platform therefore does not require writing any
RED-metric code at all: instrument it for tracing (a few lines, usually
auto-instrumentation) and its dashboard row appears automatically.

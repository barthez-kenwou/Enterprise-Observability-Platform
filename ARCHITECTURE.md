# Architecture

This document explains the *why* behind the platform's design choices.
For *what* runs and *how to start it*, see [`README.md`](./README.md) and
[`docs/quick-start.md`](./docs/quick-start.md).

## Principle: Instrumentation → Collection → Processing → Storage → Query → Visualization → Alerting → Incident → Feedback

```mermaid
flowchart LR
    subgraph Apps["Instrumented applications"]
        AG[api-gateway]
        PS[product-service]
    end

    AG -- OTLP --> OTC[OTel Collector]
    PS -- OTLP --> OTC

    OTC -- traces (sampled) --> TEMPO[(Tempo)]
    OTC -- RED metrics + business metrics --> PROM[(Prometheus)]
    OTC -- logs --> LOKI[(Loki)]
    AG -. profiles .-> PYRO[(Pyroscope)]
    PS -. profiles .-> PYRO

    PROM --> AM[Alertmanager]
    TEMPO --> GRAF[Grafana]
    PROM --> GRAF
    LOKI --> GRAF
    PYRO --> GRAF
    AM --> GRAF
```

No application ever talks to Tempo, Loki, Prometheus, or Pyroscope
directly — everything goes through the OTel Collector via OTLP (profiles
are the one exception; see "Why profiles bypass the Collector" below).
Swapping Tempo for a SaaS APM backend, or adding a second metrics
backend for a migration, is a Collector config change, not a
re-instrumentation project.

## Why metrics come from spans, not app code

Every service could export its own `http_requests_total` counter. This
platform deliberately does not do that. Instead, the OTel Collector's
`spanmetrics` connector derives Rate/Error/Duration (RED) metrics
directly from the HTTP/DB spans that auto-instrumentation already
produces (see `platform/otel-collector/otel-collector-config.yaml`).

Two reasons:

1. **Consistency for free.** A new service that adds tracing
   auto-instrumentation automatically gets a RED dashboard row — nobody
   has to remember to also add a metrics middleware, and every service's
   metrics use identical label names and bucket boundaries because
   they're computed by the same code path.
2. **It composes with sampling correctly, if you're careful about
   ordering** — see the next section, which is the single most
   important design decision in this repository.

## Why RED metrics are computed *before* tail sampling, not after

The Collector tail-samples traces: 100% of errors, 100% of requests
slower than 500ms, and 10% of everything else are kept in Tempo (see
`tail_sampling` in the Collector config). This keeps trace storage cost
proportional to "traces worth looking at", not to raw request volume.

If RED metrics were computed *after* sampling — e.g. by Tempo's own
built-in metrics-generator, which only ever sees what tail sampling
decided to keep — request-rate and latency-percentile numbers would be
silently wrong: a service doing 1,000 req/s would appear to be doing
~190 req/s (100 error+slow + 10% of the remaining ~900), and every
percentile calculation would be skewed toward whatever tail sampling
happened to retain.

The fix, implemented here: the Collector fans the *same* incoming OTLP
stream out to two independent pipelines (`traces/sampling` and
`traces/metrics` — see the config). `traces/metrics` has no sampling
processor at all; it feeds 100% of spans into the `spanmetrics`
connector before anything is dropped. `traces/sampling` independently
tail-samples and forwards only the interesting subset to Tempo for
storage. One receiver, two pipelines, two very different jobs.

**The honest trade-off this creates:** the `spanmetrics` connector
attaches exemplars (trace ID references) to its duration histogram from
the full, unsampled stream — but a small fraction of those trace IDs
point at traces that `traces/sampling` decided *not* to keep, so an
exemplar link can occasionally 404 in Tempo. In practice this mostly
doesn't matter: the tail-sampling policy keeps 100% of errors and 100%
of slow requests, which is exactly the traffic you'd actually click an
exemplar to investigate. Only exemplars on fast, successful requests —
the least interesting ones — carry any real risk of pointing at a
dropped trace. This is a deliberate, documented trade of "a few dead
links on boring requests" for "accurate RED metrics on all requests",
and it's the kind of trade-off worth being able to explain in an
interview, not hide.

## Why profiles bypass the Collector

Pyroscope's ingestion model (continuous, pull/push profiling with its
own sampling and symbolication concerns) doesn't map cleanly onto
OTLP's request/response signal model the way traces/metrics/logs do —
this is true of the wider ecosystem too, not a shortcut specific to this
repo: even OpenTelemetry's own profiling signal is still experimental.
Both demo services push profiles straight to Pyroscope via its
dedicated SDK (`@pyroscope/nodejs`, `pyroscope-io`). The correlation
story isn't lost, though: Tempo's datasource is configured with
`tracesToProfiles` (see `platform/grafana/provisioning/datasources`), so
a trace can still jump straight to the matching CPU profile in Grafana.

## Tail sampling policy

| Policy | Rule | Rationale |
|---|---|---|
| `keep-all-errors` | 100% of traces containing an ERROR span | You should never lose the one trace you actually need |
| `keep-all-slow-traces` | 100% of traces over 500ms | Same reasoning, for latency incidents |
| `baseline-sample` | 10% of everything else | Enough to eyeball "normal" traffic without paying to store all of it |

## Security: redaction is a pipeline stage, not a convention

`attributes/redact` runs on both the traces and logs pipelines,
stripping `Authorization`/`Cookie` headers and any `db.statement`
parameter named `password` before anything is exported anywhere. This
is enforced centrally, in infrastructure, precisely so it doesn't depend
on every application developer remembering not to log a secret — see
`/docs/roadmap.md` Phase 3 for where this grows into a full DevSecOps
layer (Falco, Kyverno, Vault, image scanning).

## Correlation: what actually makes the flagship demo work

All of it lives in one file:
`platform/grafana/provisioning/datasources/datasources.yaml`.

- **Prometheus → Tempo**: `exemplarTraceIdDestinations` turns an
  exemplar dot on any latency panel into a link to the exact trace.
- **Tempo → Loki**: `tracesToLogsV2` turns a trace into a pre-filtered
  Loki query for that `trace_id`.
- **Loki → Tempo**: `derivedFields` does the reverse — every log line
  containing a `trace_id` field becomes clickable.
- **Tempo → Prometheus**: `tracesToMetrics` lets you jump from a single
  trace to "what did this service's request rate/latency look like
  around this time".
- **Tempo → Pyroscope**: `tracesToProfiles` links a trace to the CPU
  profile captured during that request.
- **Tempo → Prometheus (service graph)**: `serviceMap`, fed by the
  Collector's `servicegraph` connector, renders the live dependency
  graph on the Executive Overview dashboard with zero manual wiring.

None of this is a Grafana plugin or custom code — it's entirely
declarative provisioning, which is the point: the correlation is a
property of the *platform*, not of any one dashboard someone had to
build by hand.

## What Phase 1 deliberately does not include

See [`docs/roadmap.md`](./docs/roadmap.md) for the full plan. In short:
Kubernetes/GitOps, the DevSecOps runtime-security layer (Falco, Kyverno,
Vault, Cilium/Hubble), formal chaos engineering, the Backstage developer
portal, multi-tenancy, and cost engineering are Phase 2 and beyond. This
phase is the pipeline itself, proven correct end to end on a single
host — the foundation everything else gets layered onto.

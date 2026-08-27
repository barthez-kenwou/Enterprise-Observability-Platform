# Roadmap

Phase 1 is a complete, correct, independently-validated core pipeline —
not a slice of a bigger thing left half-working. Everything below is
scoped the way a real platform team would sequence it: each phase
depends on the last one being solid, not on hoping it is.

## Phase 1 — Core Observability Pipeline ✅ (this repository)

- OpenTelemetry Collector as the single ingestion point (OTLP in,
  fanned out to Tempo/Loki/Prometheus)
- All 4 pillars: metrics (via the `spanmetrics`/`servicegraph`
  connectors, computed pre-sampling), logs (Loki, native OTLP
  ingestion), traces (Tempo, tail-sampled), profiles (Pyroscope)
- Two instrumented demo services (Node.js/TypeScript, Python/FastAPI)
  covering HTTP, Postgres, and Redis spans
- RED + USE method dashboards, full cross-signal correlation
  (exemplars ↔ traces ↔ logs ↔ profiles ↔ service map)
- Multi-window multi-burn-rate SLO alerting + symptom-based alerts,
  every alert carrying a runbook and dashboard link
- One fully reproducible flagship incident scenario
- CI: config linting, `promtool`-validated rules with real unit tests,
  service builds/tests, dependency + secret scanning

## Phase 2 — Kubernetes & GitOps

- Helm charts (or `kube-prometheus-stack` as a base) for every
  platform component; Prometheus Operator with `ServiceMonitor`/
  `PodMonitor` replacing static scrape configs
- Argo CD managing the platform itself via GitOps — every change to
  `platform/` goes through a pull request, never `kubectl apply`
  by hand
- `ingress-nginx`, cert-manager, and the demo services re-platformed
  onto Kubernetes manifests
- Object storage backend (MinIO in-cluster, or S3) for Loki/Tempo/
  Pyroscope, replacing Phase 1's local-filesystem storage
- Tiered retention (7d / 30d / 90d / 1y) actually enforced, not just
  documented

## Phase 3 — Security & DevSecOps layer

- Falco for runtime threat detection + Kubernetes audit log ingestion
- Kyverno policies (no privileged pods, no `:latest` tags, mandatory
  resource limits) enforced at admission
- Vault (or Infisical) for secrets — no more `.env` files
- Cilium + Hubble for network-flow observability and `NetworkPolicy`
  enforcement between services
- Trivy (image + IaC scanning), SBOM generation, and cosign image
  signing wired into CI as hard gates, not advisory warnings
- Auth + RBAC on the chaos-toggle admin endpoints that Phase 1
  deliberately leaves open (documented as a known lab-only shortcut in
  `services/product-service/app/main.py`)

## Phase 4 — SRE layer: SLOs, synthetics, chaos

- Formal SLO-as-code (Sloth or equivalent) generating burn-rate alerts
  for every service, not just `api-gateway`
- Synthetic monitoring of full user journeys (login, checkout) via the
  Blackbox Exporter probes already scaffolded in
  `platform/exporters/blackbox`
- Chaos Mesh scenarios implementing incidents 2–5 from the original
  spec: memory leak → OOMKilled, external dependency failure with
  circuit breaking, bad-deploy canary with automatic rollback, and a
  simulated intrusion investigated via Falco + audit logs
- `k6` load and soak testing as a CI gate before merging platform changes

## Phase 5 — Platform & developer experience

- Backstage developer portal: software catalog, TechDocs, and
  scorecards (instrumentation / logging / alerting / SLO / security /
  documentation / ownership — one score per service, matching the
  original spec's "Observability Score")
- An `obs` CLI (`obs init`, `obs register`, `obs validate`, `obs doctor`)
  that scaffolds a new service with tracing, a dashboard, alerts, and an
  SLO already wired up — the platform's "golden path"
- Multi-tenancy: per-tenant retention, quotas, and dashboard/alert
  isolation
- Cost engineering: Kubecost integration, cardinality budgets, and a
  cost-per-signal dashboard

## Why this order

Security and chaos engineering are more convincing, and safer to
practice, once there's a real deployment target — that's Kubernetes, so
it comes first. SRE formalization (SLO-as-code, synthetics) matters
more once there's more than one service and one environment to keep
honest. The developer-portal layer only pays for itself once there's
more than one service that would ever be scaffolded through it. Building
these in the reverse order — say, Backstage before the pipeline it's
supposed to catalog is proven — is how projects end up with a lot of
YAML and no working system underneath it.

# Security Policy

## Scope

This is a personal lab/portfolio project, not a production system —
please read this policy with that in mind before reporting.

## Known, deliberate lab-only shortcuts

These are documented trade-offs, not oversights:

- `services/product-service/app/main.py`'s `/admin/chaos/slow-queries/*`
  endpoint has no authentication. It exists to drive
  `demo-scenarios/incident-01-slow-postgres-query` and is not meant to
  exist in anything resembling a production deployment — real
  auth/RBAC on admin surfaces is tracked in `docs/roadmap.md`, Phase 3.
- Default credentials in `.env.example` are placeholders
  (`changeme_dev_only`) — never reused anywhere real, and `.env` itself
  is gitignored.
- Alertmanager ships with no-op receivers (see
  `platform/alertmanager/alertmanager.yml`) — no real notification
  channel is wired up by default.
- `tempo` runs as `user: "0"` in `docker-compose.yml` for local-volume
  convenience — tightened in the Phase 2 Kubernetes deployment
  (non-root, read-only root filesystem, per `docs/roadmap.md` Phase 3).

## What IS enforced, even in Phase 1

- Secret redaction (`Authorization`/`Cookie` headers, password-shaped
  DB parameters) at the OTel Collector level, before any signal is
  exported anywhere — see `ARCHITECTURE.md`.
- Dependency and secret scanning on every push
  (`.github/workflows/security-scan.yml`).
- No hardcoded credentials anywhere in `platform/` or `services/` —
  everything sensitive is templated from environment variables.

## Reporting a vulnerability

Open an issue, or see the contact details on the author's profile if
the finding shouldn't be public before a fix lands.

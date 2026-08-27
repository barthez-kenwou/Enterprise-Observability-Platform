# Contributing

## Ground rules

- Every config change under `platform/` must pass `scripts/validate-configs.sh`
  locally before opening a PR — CI re-runs the same checks, but failing
  fast locally saves everyone a round trip.
- New Prometheus alerts need a `runbook_url` and (where meaningful) a
  `dashboard_url` annotation — no alert without an owner and an action,
  per the platform's alert-quality bar (see `ARCHITECTURE.md`).
- New services should follow the pattern in `services/README.md`: OTLP
  only, no direct Prometheus/Loki/Tempo client libraries, structured
  JSON logs with trace correlation.

## Local development loop

```bash
docker compose up -d --build <service>   # rebuild just one service
docker compose logs -f <service>
```

## Running the validation suite locally

```bash
./scripts/validate-configs.sh
```

This runs the same `promtool`, `otelcol-contrib validate`, `yamllint`,
and JSON-schema checks that CI runs (see `.github/workflows/ci.yml`).
It does not require `docker compose` to be running.

## Commit messages

Conventional Commits (`feat:`, `fix:`, `docs:`, `chore:`) — not enforced
by a bot yet (see `docs/roadmap.md`), but appreciated.

## Adding a new alert

1. Add the rule to the appropriate file under `platform/prometheus/rules/`.
2. Add a `promtool test rules` case to `tests/prometheus/alerting-rules.test.yml`
   proving it fires under the condition you expect and stays quiet
   otherwise.
3. Add or update the relevant runbook under `docs/runbooks/`.

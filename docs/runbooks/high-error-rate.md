# Runbook: High Error Rate

**Fired by:** `HighErrorRate`, `SLOErrorBudgetBurnFast`, `SLOErrorBudgetBurnSlow`
(`platform/prometheus/rules/alerting-rules.yml`, `slo-rules.yml`)

## Impact

Users of the affected service are seeing failed requests. If this is
`api-gateway`, checkouts are failing end-to-end.

## Diagnosis

1. Open **Service RED Method** (Grafana), set `$service` to the alert's
   `service_name` label. Confirm the error ratio panel matches what
   paged you.
2. Check the **Top slowest routes** table and the **Recent traces**
   panel on the same dashboard — sort by errors if the panel supports
   it, otherwise look for `status_code=STATUS_CODE_ERROR` in the traces
   panel's TraceQL query.
3. Open one of the erroring traces. Identify which span actually failed
   — the root cause is very often one specific downstream dependency
   (database, Redis, an external API), not the service the alert fired
   on.
4. Cross-check the **correlated logs** panel on the same dashboard,
   filtered to `service_name="<service>"` — look for stack traces or
   structured `error` fields around the alert's start time.
5. If the failing span is a database call: see
   [`postgres-slow-queries.md`](./postgres-slow-queries.md) — a fast
   burn rate from a *slow* dependency looks identical to one from
   errors until you look at the span itself.

## Mitigation

- If a recent deploy correlates with the start time: roll it back
  first, investigate after. Restoring service comes before root-causing
  it.
- If a downstream dependency is unhealthy (see `PostgresDown` /
  `RedisDown` alerts): follow
  [`service-down.md`](./service-down.md) for that dependency.
- If the error is isolated to one endpoint/route: consider whether a
  feature flag or a targeted rollback is faster than a full deploy
  rollback.

## Escalation

Page the service owner listed in the alert's `service` label if the
error ratio doesn't recover within 15 minutes of mitigation, or if the
root cause isn't clear within 10 minutes of starting the investigation.

## After resolution

File a postmortem using
[`docs/postmortem-template.md`](../postmortem-template.md) for anything
that paged (`severity: critical`), even if the fix was fast — burn-rate
alerts exist because "fast but frequent" is its own problem.

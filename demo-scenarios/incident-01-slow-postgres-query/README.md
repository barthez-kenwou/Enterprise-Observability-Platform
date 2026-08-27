# Incident 01 — Slow PostgreSQL Query

This is the platform's flagship demo: the one scenario that shows every
signal — metrics, traces, logs, profiles — working together as one
investigation, not four separate tools you happen to have open at once.

## Prerequisites

```bash
docker compose up -d --build
# wait ~30s for everything to report healthy
docker compose ps
```

Open Grafana at <http://localhost:3000> (credentials from your `.env`).

## Walkthrough

**1. Confirm the baseline is healthy.**
Open the **Service RED Method** dashboard, set `$service` to
`api-gateway`. Request rate should be a steady ~5 req/s (that's
`load-generator`), error ratio near 0, P95 latency well under 500ms.

**2. Start the incident.**
```bash
./trigger.sh on
```
This flips a flag in Redis that `product-service` checks on every
request — no redeploy, no restart, exactly like a real "someone shipped a
bad migration" or "a table lost its index" incident.

**3. Watch it happen on the dashboard.**
Within a few seconds:
- P95/P99 latency on **Service RED Method** climbs past 2s.
- **SLO Overview**'s error-budget gauge starts dropping (slow requests
  count against the latency-adjacent burn the same way errors do, since
  many will start timing out downstream).
- Within ~2 minutes, **SLOErrorBudgetBurnFast** or **HighLatencyP95**
  fires in Alertmanager (<http://localhost:9093>) — check the alert's
  annotations: it already carries a `runbook_url` and `dashboard_url`,
  exactly as required by the platform's alert-quality bar.

**4. Investigate — the actual point of this demo.**
On the **Service RED Method** dashboard, the latency panel's data points
are exemplars: hover one near the top of the spike and click it.
- You land directly in Tempo on the exact trace behind that one slow
  request.
- The trace waterfall shows the request spending ~2 seconds in a single
  `db` span — the `pg_sleep(2)` this scenario injects (see
  `services/product-service/app/db.py`).
- Click **"Logs for this span"**: you're now in Loki, pre-filtered to
  the logs for that exact `trace_id` — including the
  `database readiness/query` log lines that carry the same ID.
- If Pyroscope has been running long enough to have a profile for that
  window, follow the trace's **"Profiles for this span"** link to see
  the CPU flame graph for `product-service` at that moment.

That's the full loop the original spec calls the platform's reason to
exist: *metrics told you something was wrong, the exemplar told you
which trace, the trace told you which span, the span's logs told you
which query, and the profile tells you what the process was doing while
it waited.* No manual correlation, no grepping logs for a timestamp and
hoping it's the right one.

**5. Resolve it.**
```bash
./trigger.sh off
```
Watch the same dashboards recover over the next minute, and the
Alertmanager alert clear itself.

**6. Write it up.**
Use `docs/postmortem-template.md` — filling it in for a scenario you
just deliberately caused is a good way to check the template actually
asks the right questions before you need it for a real incident.

# Postmortem: [Incident title]

- **Date:**
- **Severity:** (matches the alert's `severity` label: critical / warning)
- **Duration:** (first alert fired → resolved)
- **Author:**
- **Status:** Draft / In review / Final

## Summary

One paragraph: what happened, what the user-facing impact was, and how
it was resolved. Someone who wasn't in the incident channel should be
able to read only this section and understand the shape of what
happened.

## Impact

- Which service(s)/SLO(s) were affected
- Estimated error-budget consumed (check `slo:*_errors:ratio_rate*` over
  the incident window in Prometheus)
- User-facing effect, if known

## Timeline

All times UTC. Pull exact timestamps from Alertmanager (alert
start/resolve) and from the traces/logs referenced below — don't rely on
memory for this section.

| Time | Event |
|---|---|
|  | First alert fired: `<alertname>` |
|  | Investigation started |
|  | Root cause identified |
|  | Mitigation applied |
|  | Alert resolved |
|  | Confirmed fully recovered |

## Detection

- Which alert(s) fired first? Was it a symptom-based alert or an SLO
  burn-rate alert?
- Was detection fast enough? If a human noticed before an alert fired,
  that's a gap worth fixing, not a coincidence to be grateful for.

## Root cause

What actually broke, at the level of the specific trace/span/query/
deploy — not "the database was slow", but which query, why, and what
changed. Link the actual trace ID(s) in Tempo and the log lines in Loki
that support this conclusion.

## Contributing factors

Anything that made this worse than it needed to be, or harder to
diagnose than it should have been — including gaps in the platform
itself (missing dashboard, alert that should have fired sooner, a
runbook that didn't cover this case).

## Corrective actions

Concrete, assigned, dated. "Add an index" is an action; "be more
careful with migrations" is not.

| Action | Owner | Due | Status |
|---|---|---|---|
|  |  |  |  |

## Preventive actions

Systemic changes — new alert, new dashboard panel, new runbook, new CI
check — that make the *class* of problem harder to reintroduce, not just
this one instance of it.

## Lessons learned

What would you tell the next person who hits something like this,
before they open a single dashboard?

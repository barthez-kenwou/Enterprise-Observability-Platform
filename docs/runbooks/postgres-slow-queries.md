# Runbook: PostgreSQL Slow Queries

**Fired by:** `HighLatencyP95` (`platform/prometheus/rules/alerting-rules.yml`)
when the slow span is a database call.

## Impact

Requests are succeeding but slow — worse for user experience than a
clean failure in some ways, and it will eventually cascade into
timeouts and `HighErrorRate` if connections start piling up.

## Diagnosis

1. Open **Service RED Method** for the affected service, confirm P95/P99
   latency is elevated (P50 staying normal while P99 spikes usually
   means a subset of queries, not all of them, are affected).
2. Click an exemplar on the latency panel to jump to a slow trace in
   Tempo. Confirm the slow span is a `db` span (SQLAlchemy/pg
   instrumentation attaches `db.statement`).
3. Open **PostgreSQL Overview**:
   - **Locks by mode** — a spike in `AccessExclusiveLock` or similar
     usually means a migration or `VACUUM FULL` is blocking normal
     traffic.
   - **Cache hit ratio** — a sudden drop suggests the working set no
     longer fits in shared buffers (data growth, or a query that
     changed access pattern).
   - **Deadlocks** — non-zero means application-level contention, not
     an infrastructure problem.
4. If nothing above explains it: this may be the platform's own
   flagship demo (`demo-scenarios/incident-01-slow-postgres-query`) left
   running — check whether the chaos flag is on:
   ```bash
   curl -s http://localhost:8001/readyz
   ```
   and turn it off if this isn't an intentional drill:
   ```bash
   ./demo-scenarios/incident-01-slow-postgres-query/trigger.sh off
   ```

## Mitigation

- Kill the specific offending query if one is identified and safe to
  kill (`SELECT pg_terminate_backend(pid)`), but only after confirming
  what it's doing — killing a long-running write mid-transaction can be
  worse than waiting.
- Scale read traffic away from the primary if a read replica exists
  (not present in this Phase 1 lab topology — see `docs/roadmap.md`).
- Add or fix an index if a specific query plan is the culprit — confirm
  with `EXPLAIN ANALYZE` before assuming.

## Escalation

Escalate to whoever owns the schema/migrations if the slow query
correlates with a recent migration, rather than treating it as a
pure infrastructure issue.

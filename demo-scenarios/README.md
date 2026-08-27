# Demo scenarios

Each folder here is a self-contained, reproducible incident you can
trigger on demand to exercise a specific part of the platform.

| Scenario | Exercises |
|---|---|
| [`incident-01-slow-postgres-query`](./incident-01-slow-postgres-query/) | Full metrics → exemplar → trace → logs → profile correlation loop; SLO burn-rate alerting |

More scenarios (memory leak / OOMKilled, external API failure with
circuit breaking, bad-deploy canary rollback, simulated intrusion via
Falco) are planned for Phase 4 of [`/docs/roadmap.md`](../docs/roadmap.md),
once Kubernetes and the security layer exist to make them meaningful —
"OOMKilled" and "canary rollback" aren't really demonstrable on a single
docker-compose host.

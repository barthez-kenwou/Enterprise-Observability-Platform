# Runbook: Service or Dependency Down

**Fired by:** `ServiceUnreachable`, `PostgresDown`, `RedisDown`,
`HighInfrastructureCPU`, `HighInfrastructureMemory`
(`platform/prometheus/rules/alerting-rules.yml`)

## Impact

Depends on what's down:
- `api-gateway` unreachable → the platform is fully down from a user's
  perspective.
- `product-service` unreachable → checkouts fail (see the
  `502 upstream_error` path in `services/api-gateway/src/routes/checkout.ts`).
- `postgres` down → `product-service` returns clean `503`s (see
  `services/product-service/app/main.py` — this was specifically fixed
  during development to never leak a raw database traceback to a
  client; if you see a raw traceback in a response body, that's a
  regression, not expected behavior).
- `redis` down → **not an outage**. `product-service`'s cache-aside
  layer (`app/cache.py`) catches Redis errors and falls back to
  Postgres directly — expect `product_cache_misses_total` to spike and
  latency to creep up, but requests should keep succeeding.

## Diagnosis

1. Confirm which container is actually unhealthy:
   ```bash
   docker compose ps
   docker compose logs <service> --tail=100
   ```
2. For `PostgresDown`/`RedisDown`: check whether this is a resource
   issue first — cross-reference **Infrastructure — USE Method**
   (memory/disk utilization) before assuming it's an application bug.
3. For `ServiceUnreachable` on `api-gateway`/`product-service`: check
   the container's own logs for a crash loop vs. a slow/hung startup
   (the `depends_on: condition: service_healthy` chains in
   `docker-compose.yml` mean a slow Postgres start can cascade into
   product-service failing its own healthcheck window — check
   `docker compose ps` timestamps before assuming the app itself is
   broken).

## Mitigation

```bash
docker compose restart <service>
# or, if config changed:
docker compose up -d --build <service>
```

If a dependency (Postgres/Redis) is out of disk or memory: this is a
single-host lab, so mitigation is usually `docker compose down -v` and
accepting data loss on the demo dataset, or freeing host disk space —
neither of which is a real production mitigation. See
`docs/roadmap.md` Phase 2 for the real, resource-limited, horizontally
scalable version of this.

## Escalation

If the root cause is a resource exhaustion pattern that keeps recurring
(not a one-off), that's a capacity-planning problem, not an incident —
track it separately rather than re-diagnosing it from scratch every time
it pages.

"""
Cache-aside layer for product lookups, plus the shared "chaos" flag used by
the flagship incident demo. The flag lives in Redis (not a local Python
variable) specifically so it stays consistent if product-service is ever
scaled to multiple replicas/workers — a subtlety worth calling out because
it is exactly the kind of thing an in-memory toggle gets wrong.
"""
import json
import logging
import os

import redis

from opentelemetry import metrics

logger = logging.getLogger(__name__)

REDIS_URL = os.environ.get("REDIS_URL", "redis://redis:6379/0")
CACHE_TTL_SECONDS = 30
CHAOS_KEY = "chaos:slow_queries_enabled"

redis_client = redis.Redis.from_url(REDIS_URL, decode_responses=True)

meter = metrics.get_meter("product-service")
cache_hits_total = meter.create_counter(
    "product_cache_hits_total", description="Product lookups served from Redis"
)
cache_misses_total = meter.create_counter(
    "product_cache_misses_total", description="Product lookups that missed Redis and hit Postgres"
)


def get_cached_product(product_id: int) -> dict | None:
    try:
        raw = redis_client.get(f"product:{product_id}")
    except redis.RedisError:
        logger.exception("redis unavailable on read — falling back to Postgres")
        return None

    if raw is None:
        cache_misses_total.add(1)
        return None

    cache_hits_total.add(1)
    return json.loads(raw)


def set_cached_product(product_id: int, product: dict) -> None:
    try:
        redis_client.setex(f"product:{product_id}", CACHE_TTL_SECONDS, json.dumps(product))
    except redis.RedisError:
        logger.exception("redis unavailable on write — continuing without caching")


def is_slow_query_chaos_enabled() -> bool:
    try:
        return redis_client.get(CHAOS_KEY) == "true"
    except redis.RedisError:
        return False


def set_slow_query_chaos(enabled: bool) -> None:
    redis_client.set(CHAOS_KEY, "true" if enabled else "false")


def check_redis_connection() -> bool:
    try:
        return bool(redis_client.ping())
    except redis.RedisError:
        return False

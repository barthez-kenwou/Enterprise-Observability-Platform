"""
Steady, boring background traffic generator. Its only job is to give the
RED-method dashboards something continuous to show — the *interesting*
part of the demo (the incident) is triggered separately and deliberately
by demo-scenarios/incident-01-slow-postgres-query/trigger.sh, so that the
"before" state on every dashboard is a flat, healthy baseline.
"""
import os
import random
import time

import requests

TARGET_URL = os.environ.get("TARGET_URL", "http://api-gateway:3000")
REQUESTS_PER_SECOND = float(os.environ.get("REQUESTS_PER_SECOND", "5"))
PRODUCT_ID_RANGE = (1, 8)  # matches the seeded rows in platform/postgres/init.sql


def main() -> None:
    interval = 1.0 / REQUESTS_PER_SECOND
    print(f"[load-generator] sending ~{REQUESTS_PER_SECOND} req/s to {TARGET_URL}", flush=True)

    while True:
        product_id = random.randint(*PRODUCT_ID_RANGE)
        try:
            requests.post(
                f"{TARGET_URL}/api/checkout",
                json={"productId": product_id},
                timeout=10,
            )
        except requests.RequestException as exc:
            print(f"[load-generator] request failed: {exc}", flush=True)

        time.sleep(interval)


if __name__ == "__main__":
    main()

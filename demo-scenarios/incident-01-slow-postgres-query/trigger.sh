#!/usr/bin/env bash
# =============================================================================
# Incident 01: slow PostgreSQL query
#
# Usage:
#   ./trigger.sh on    # start the incident
#   ./trigger.sh off   # resolve it
#
# See README.md in this directory for the full walkthrough of what to
# watch for in Grafana while this runs.
# =============================================================================
set -euo pipefail

STATE="${1:-}"
PRODUCT_SERVICE_URL="${PRODUCT_SERVICE_URL:-http://localhost:8001}"

if [[ "$STATE" != "on" && "$STATE" != "off" ]]; then
  echo "Usage: $0 [on|off]" >&2
  exit 1
fi

echo "Setting slow-query chaos: $STATE"
curl -sf -X POST "${PRODUCT_SERVICE_URL}/admin/chaos/slow-queries/${STATE}" | cat
echo
if [[ "$STATE" == "on" ]]; then
  echo "Done. The load-generator's existing background traffic will now hit"
  echo "the slow path automatically — no restart needed. Watch the Service"
  echo "RED Method dashboard for api-gateway / product-service."
else
  echo "Done. Traffic will return to normal within a few request cycles."
fi

#!/usr/bin/env bash
# =============================================================================
# Runs the same validation CI does (.github/workflows/ci.yml), locally.
# Downloads pinned tool binaries into .tools/ (gitignored) on first run.
#
# Usage: ./scripts/validate-configs.sh
# =============================================================================
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

TOOLS_DIR="$ROOT_DIR/.tools"
mkdir -p "$TOOLS_DIR"

echo "==> yamllint"
if ! command -v yamllint &>/dev/null; then
  pip install --quiet --break-system-packages yamllint 2>/dev/null || pip install --quiet yamllint
fi
yamllint -c .yamllint.yml platform/

echo "==> Grafana dashboard JSON validity"
for f in platform/grafana/provisioning/dashboards/json/*.json; do
  python3 -c "import json,sys; json.load(open('$f'))" || { echo "FAIL $f"; exit 1; }
done
echo "  all dashboards OK"

echo "==> promtool"
if [[ ! -x "$TOOLS_DIR/promtool" ]]; then
  curl -sL -o "$TOOLS_DIR/prometheus.tar.gz" \
    "https://github.com/prometheus/prometheus/releases/download/v3.0.1/prometheus-3.0.1.linux-amd64.tar.gz"
  tar xzf "$TOOLS_DIR/prometheus.tar.gz" -C "$TOOLS_DIR"
  cp "$TOOLS_DIR"/prometheus-*/promtool "$TOOLS_DIR/promtool"
fi
"$TOOLS_DIR/promtool" check config platform/prometheus/prometheus.yml
"$TOOLS_DIR/promtool" check rules platform/prometheus/rules/*.yml
"$TOOLS_DIR/promtool" test rules tests/prometheus/alerting-rules.test.yml

echo "==> amtool"
if [[ ! -x "$TOOLS_DIR/amtool" ]]; then
  curl -sL -o "$TOOLS_DIR/alertmanager.tar.gz" \
    "https://github.com/prometheus/alertmanager/releases/download/v0.27.0/alertmanager-0.27.0.linux-amd64.tar.gz"
  tar xzf "$TOOLS_DIR/alertmanager.tar.gz" -C "$TOOLS_DIR"
  cp "$TOOLS_DIR"/alertmanager-*/amtool "$TOOLS_DIR/amtool"
fi
"$TOOLS_DIR/amtool" check-config platform/alertmanager/alertmanager.yml

echo "==> otelcol-contrib validate"
if [[ ! -x "$TOOLS_DIR/otelcol-contrib" ]]; then
  curl -sL -o "$TOOLS_DIR/otelcol-contrib.tar.gz" \
    "https://github.com/open-telemetry/opentelemetry-collector-releases/releases/download/v0.112.0/otelcol-contrib_0.112.0_linux_amd64.tar.gz"
  tar xzf "$TOOLS_DIR/otelcol-contrib.tar.gz" -C "$TOOLS_DIR"
fi
"$TOOLS_DIR/otelcol-contrib" validate --config=platform/otel-collector/otel-collector-config.yaml

echo "==> Loki -verify-config"
if [[ ! -x "$TOOLS_DIR/loki" ]]; then
  curl -sL -o "$TOOLS_DIR/loki.zip" "https://github.com/grafana/loki/releases/download/v3.2.1/loki-linux-amd64.zip"
  unzip -qo "$TOOLS_DIR/loki.zip" -d "$TOOLS_DIR"
  mv "$TOOLS_DIR/loki-linux-amd64" "$TOOLS_DIR/loki"
  chmod +x "$TOOLS_DIR/loki"
fi
"$TOOLS_DIR/loki" -config.file=platform/loki/loki-config.yaml -verify-config

echo "==> Tempo -config.verify"
if [[ ! -x "$TOOLS_DIR/tempo" ]]; then
  curl -sL -o "$TOOLS_DIR/tempo.tar.gz" "https://github.com/grafana/tempo/releases/download/v2.6.1/tempo_2.6.1_linux_amd64.tar.gz"
  tar xzf "$TOOLS_DIR/tempo.tar.gz" -C "$TOOLS_DIR"
  chmod +x "$TOOLS_DIR/tempo"
fi
mkdir -p /tmp/tempo-validate/traces /tmp/tempo-validate/wal
sed 's|/var/tempo|/tmp/tempo-validate|g' platform/tempo/tempo.yaml > /tmp/tempo-validate.yaml
"$TOOLS_DIR/tempo" -config.file=/tmp/tempo-validate.yaml -config.verify=true

echo ""
echo "All checks passed."

/**
 * OpenTelemetry SDK bootstrap.
 *
 * IMPORTANT: this file must be loaded BEFORE any other module in the
 * process (see package.json's "start" script: `node -r ./dist/instrumentation.js`).
 * Auto-instrumentation works by monkey-patching modules (http, express,
 * pg, redis...) at require()-time — if `express` or `axios` are already
 * loaded by the time this file runs, they won't be instrumented at all,
 * and you'll get a "working" app that silently produces zero spans.
 *
 * Every application in this platform talks OTLP directly to the
 * otel-collector — never to Prometheus/Loki/Tempo. See
 * /platform/otel-collector/otel-collector-config.yaml for why.
 */
import { NodeSDK } from "@opentelemetry/sdk-node";
import { getNodeAutoInstrumentations } from "@opentelemetry/auto-instrumentations-node";
import { OTLPTraceExporter } from "@opentelemetry/exporter-trace-otlp-grpc";
import { OTLPMetricExporter } from "@opentelemetry/exporter-metrics-otlp-grpc";
import { PeriodicExportingMetricReader } from "@opentelemetry/sdk-metrics";
import { Resource } from "@opentelemetry/resources";
import {
  ATTR_SERVICE_NAME,
  ATTR_SERVICE_VERSION,
} from "@opentelemetry/semantic-conventions";

const serviceName = process.env.OTEL_SERVICE_NAME || "api-gateway";
const otlpEndpoint = process.env.OTEL_EXPORTER_OTLP_ENDPOINT || "http://otel-collector:4317";

const sdk = new NodeSDK({
  resource: new Resource({
    [ATTR_SERVICE_NAME]: serviceName,
    [ATTR_SERVICE_VERSION]: process.env.npm_package_version || "1.0.0",
  }),
  traceExporter: new OTLPTraceExporter({ url: otlpEndpoint }),
  metricReader: new PeriodicExportingMetricReader({
    exporter: new OTLPMetricExporter({ url: otlpEndpoint }),
    exportIntervalMillis: 15000,
  }),
  instrumentations: [
    getNodeAutoInstrumentations({
      // Reduce noise: we don't need every filesystem read traced.
      "@opentelemetry/instrumentation-fs": { enabled: false },
    }),
  ],
});

sdk.start();

// Continuous profiling (the 4th pillar). Pushed to Pyroscope independently
// of the OTel pipeline — profiling and tracing are complementary signals
// with very different sampling models, so they're kept as separate SDKs.
if (process.env.PYROSCOPE_SERVER_ADDRESS) {
  // Loaded lazily so a missing/misbehaving profiler can never block startup.
  // eslint-disable-next-line @typescript-eslint/no-var-requires
  const Pyroscope = require("@pyroscope/nodejs");
  Pyroscope.init({
    serverAddress: process.env.PYROSCOPE_SERVER_ADDRESS,
    appName: serviceName,
  });
  Pyroscope.start();
}

process.on("SIGTERM", () => {
  sdk
    .shutdown()
    .catch((err) => console.error("Error shutting down OpenTelemetry SDK", err))
    .finally(() => process.exit(0));
});

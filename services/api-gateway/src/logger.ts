/**
 * Structured JSON logger. Every log line automatically carries the active
 * trace_id/span_id (when a span is active), which is what lets Grafana's
 * Loki datasource turn `"trace_id":"..."` into a clickable link straight
 * into Tempo — see platform/grafana/provisioning/datasources/datasources.yaml.
 */
import pino from "pino";
import { trace, context } from "@opentelemetry/api";

const logger = pino({
  level: process.env.LOG_LEVEL || "info",
  formatters: {
    level(label) {
      return { level: label };
    },
  },
  mixin() {
    const span = trace.getSpan(context.active());
    if (!span) return {};
    const spanContext = span.spanContext();
    return {
      trace_id: spanContext.traceId,
      span_id: spanContext.spanId,
    };
  },
  base: {
    service_name: process.env.OTEL_SERVICE_NAME || "api-gateway",
  },
});

export default logger;

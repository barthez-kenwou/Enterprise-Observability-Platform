"""
Structured JSON logging. Reads the otelTraceID/otelSpanID attributes that
LoggingInstrumentor (see instrumentation.py) injects into every LogRecord,
and emits them as `trace_id`/`span_id` JSON fields — matching the field
names the Grafana Loki datasource's derived-field regex expects (see
platform/grafana/provisioning/datasources/datasources.yaml).
"""
import json
import logging
import os


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "service_name": os.environ.get("OTEL_SERVICE_NAME", "product-service"),
            "message": record.getMessage(),
            "logger": record.name,
        }

        trace_id = getattr(record, "otelTraceID", None)
        span_id = getattr(record, "otelSpanID", None)
        # LoggingInstrumentor sets these to the literal string "0" when no
        # span is active — skip them rather than emitting a fake trace link.
        if trace_id and trace_id != "0":
            payload["trace_id"] = trace_id
        if span_id and span_id != "0":
            payload["span_id"] = span_id

        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)

        return json.dumps(payload)


def configure_logging() -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())

    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(os.environ.get("LOG_LEVEL", "INFO").upper())

    # Quiet down noisy third-party loggers so `docker compose logs` stays legible.
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)

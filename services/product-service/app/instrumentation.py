"""
OpenTelemetry SDK bootstrap for product-service.

Unlike the Node.js api-gateway (which uses `-r` to preload instrumentation
before anything else loads), Python's instrumentation libraries patch
classes/functions directly and can be applied any time before the
instrumented object is actually *used* — so we call `setup_instrumentation()`
explicitly from main.py, right after creating the FastAPI app, the DB
engine, and the Redis client. See main.py for the call order, which matters:
instrument() must run before the first request/query/command, not
necessarily before import.
"""
import logging

from opentelemetry import trace, metrics
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.instrumentation.redis import RedisInstrumentor
from opentelemetry.instrumentation.logging import LoggingInstrumentor

import os

SERVICE_NAME = os.environ.get("OTEL_SERVICE_NAME", "product-service")
OTLP_ENDPOINT = os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT", "http://otel-collector:4317")


def setup_instrumentation(app, db_engine):
    resource = Resource.create({"service.name": SERVICE_NAME, "service.version": "1.0.0"})

    # --- Traces ---
    tracer_provider = TracerProvider(resource=resource)
    tracer_provider.add_span_processor(
        BatchSpanProcessor(OTLPSpanExporter(endpoint=OTLP_ENDPOINT, insecure=True))
    )
    trace.set_tracer_provider(tracer_provider)

    # --- Metrics (business KPIs only — see metrics.py for why RED metrics
    # are not duplicated here) ---
    metric_reader = PeriodicExportingMetricReader(
        OTLPMetricExporter(endpoint=OTLP_ENDPOINT, insecure=True),
        export_interval_millis=15000,
    )
    meter_provider = MeterProvider(resource=resource, metric_readers=[metric_reader])
    metrics.set_meter_provider(meter_provider)

    # --- Auto-instrumentation ---
    FastAPIInstrumentor.instrument_app(app, tracer_provider=tracer_provider)
    SQLAlchemyInstrumentor().instrument(engine=db_engine, tracer_provider=tracer_provider)
    RedisInstrumentor().instrument(tracer_provider=tracer_provider)

    # Injects otelTraceID / otelSpanID / otelServiceName onto every
    # stdlib LogRecord — see logging_config.py's JSON formatter, which
    # reads these attributes to correlate logs with traces in Loki/Tempo.
    LoggingInstrumentor().instrument(set_logging_format=False, log_level=logging.INFO)

    return tracer_provider, meter_provider

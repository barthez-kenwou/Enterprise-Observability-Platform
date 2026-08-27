/**
 * Business-level metrics only. Golden-signal (Rate/Errors/Duration) HTTP
 * metrics are deliberately NOT duplicated here — they're derived by the
 * OTel Collector's `spanmetrics` connector directly from HTTP spans (see
 * /ARCHITECTURE.md, "Why metrics come from spans, not app code"). This
 * keeps request/latency numbers consistent across every service without
 * every service having to reimplement the same middleware.
 */
import { metrics } from "@opentelemetry/api";

const meter = metrics.getMeter("api-gateway");

export const checkoutAttemptsTotal = meter.createCounter("checkout_attempts_total", {
  description: "Number of checkout attempts received",
});

export const checkoutFailuresTotal = meter.createCounter("checkout_failures_total", {
  description: "Number of checkout attempts that resulted in a simulated payment failure",
});

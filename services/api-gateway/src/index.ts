import express from "express";
import logger from "./logger";
import checkoutRouter from "./routes/checkout";

const app = express();
const port = Number(process.env.PORT) || 3000;

app.use(express.json());

app.use((req, _res, next) => {
  logger.info({ method: req.method, path: req.path }, "incoming request");
  next();
});

// Liveness: does the process respond at all. Scraped by the blackbox
// exporter (see platform/prometheus/prometheus.yml) so we know a service
// is down even if it has stopped emitting telemetry entirely.
app.get("/healthz", (_req, res) => {
  res.status(200).json({ status: "ok" });
});

app.use("/api", checkoutRouter);

app.use((req, res) => {
  res.status(404).json({ error: "not_found", path: req.path });
});

app.listen(port, () => {
  logger.info({ port }, "api-gateway listening");
});

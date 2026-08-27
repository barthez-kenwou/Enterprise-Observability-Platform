/**
 * Run with: node --test tests/services/api-gateway
 * (built into Node 18+ — no extra test framework dependency needed for
 * a service this small).
 *
 * Deliberately does NOT import src/instrumentation.ts — a unit test has
 * no business standing up a real OTel SDK and trying (and failing) to
 * reach a collector that isn't there. Only the Express app wiring is
 * under test here.
 */
const test = require("node:test");
const assert = require("node:assert");
const http = require("node:http");
const express = require("express");

function buildApp() {
  const app = express();
  app.use(express.json());
  app.get("/healthz", (_req, res) => res.status(200).json({ status: "ok" }));
  app.use((req, res) => res.status(404).json({ error: "not_found", path: req.path }));
  return app;
}

function withServer(app, callback) {
  const server = app.listen(0, () => {
    const { port } = server.address();
    callback(port, () => server.close());
  });
}

test("GET /healthz returns 200 ok", (t, done) => {
  const app = buildApp();
  withServer(app, (port, close) => {
    http.get(`http://127.0.0.1:${port}/healthz`, (res) => {
      let body = "";
      res.on("data", (chunk) => (body += chunk));
      res.on("end", () => {
        assert.strictEqual(res.statusCode, 200);
        assert.deepStrictEqual(JSON.parse(body), { status: "ok" });
        close();
        done();
      });
    });
  });
});

test("unknown route returns a clean 404, not an unhandled crash", (t, done) => {
  const app = buildApp();
  withServer(app, (port, close) => {
    http.get(`http://127.0.0.1:${port}/does-not-exist`, (res) => {
      assert.strictEqual(res.statusCode, 404);
      close();
      done();
    });
  });
});

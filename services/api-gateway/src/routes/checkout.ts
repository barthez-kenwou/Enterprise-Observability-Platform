import { Router, Request, Response } from "express";
import axios from "axios";
import logger from "../logger";
import { checkoutAttemptsTotal, checkoutFailuresTotal } from "../metrics";

const router = Router();
const PRODUCT_SERVICE_URL = process.env.PRODUCT_SERVICE_URL || "http://product-service:8000";

// Roughly matches the original spec's explicit "Failed payments" business
// metric — a small, constant background failure rate so the checkout
// failure counter/dashboard panel always has something real to show.
const PAYMENT_FAILURE_RATE = 0.05;

router.post("/checkout", async (req: Request, res: Response) => {
  checkoutAttemptsTotal.add(1);

  const productId = req.body?.productId ?? 1;
  const simulateSlow = req.query.simulateSlow === "true";

  try {
    const { data: product } = await axios.get(`${PRODUCT_SERVICE_URL}/products/${productId}`, {
      params: simulateSlow ? { simulate_slow: "true" } : undefined,
      timeout: 15000,
    });

    const paymentSucceeded = Math.random() > PAYMENT_FAILURE_RATE;
    if (!paymentSucceeded) {
      checkoutFailuresTotal.add(1);
      logger.warn({ productId }, "simulated payment failure");
      return res.status(402).json({ status: "payment_failed", product });
    }

    logger.info({ productId }, "checkout completed");
    return res.status(200).json({ status: "confirmed", product });
  } catch (err) {
    checkoutFailuresTotal.add(1);
    logger.error({ err: (err as Error).message, productId }, "checkout failed — upstream error");
    return res.status(502).json({ status: "upstream_error" });
  }
});

export default router;

/**
 * `/api/witness-submit` - the operator-signed relay for the GenLayer Evidence Witness (T-PW-02).
 * Everything that decides anything lives in `../_lib/witnessRelay.js`, where a test can reach it with
 * a mocked client; this file only names the HTTP methods Pages routes to it.
 *
 *   GET   -> { enabled, operator, contract, limits }   (enabled:false when switched off or unconfigured)
 *   POST  -> 202 { tx_hash, explorer_url, track_url }  |  400 | 403 | 429 | 502 | 503
 *
 * THE SWITCH. While `CHAIN_STATE.live` is false (PROVEK-WITNESS-RPC-1208 ruling-1) both methods answer
 * "off" here, before either handler: no key is read, no client library is loaded, no RPC is called.
 * `live` is a parameter only so that a test can pass `true`; Pages passes the context alone.
 */
import {
  LIMITS, NOT_MEASURED, defaultDeps, handleGet, handlePost, methodNotAllowed,
} from "../_lib/witnessRelay.js";
import { CHAIN_STATE } from "../../src/witnessChainConfig.js";
import { CONTRACT_ADDRESS } from "../../src/witnessView.js";

const MOVED = `the contract's network moved to a new consensus deployment and no check can be written (measured ${CHAIN_STATE.measured})`;
const off = (body, status) => Response.json(body, { status, headers: { "cache-control": "no-store" } });

export const onRequestGet = (ctx, deps = defaultDeps, live = CHAIN_STATE.live) => {
  if (live) return handleGet(ctx, deps);
  return off({
    enabled: false,
    operator: null,
    contract: CONTRACT_ADDRESS,
    funded: NOT_MEASURED,
    fee_quote: NOT_MEASURED,
    limits: LIMITS,
    reason: MOVED,
  }, 200);
};
export const onRequestPost = (ctx, deps = defaultDeps, live = CHAIN_STATE.live) => {
  if (live) return handlePost(ctx, deps);
  return off({ ok: false, error: `Submissions are switched off: ${MOVED}.` }, 503);
};
export const onRequest = () => methodNotAllowed();

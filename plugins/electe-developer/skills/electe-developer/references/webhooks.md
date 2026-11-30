# Webhooks (REST hooks)

## Subscribe

`POST /v1/workspaces/{workspaceId}/webhooks`, scope `webhooks:write`, owners and admins only, at most 25 per
workspace.

```json
{ "url": "https://example.com/hooks/electe",
  "events": ["report.completed", "report.failed"],
  "name": "Report notifier" }
```

- `url`: https only, must resolve to a public address (checked again on every delivery).
- `events`: any of `report.completed`, `report.failed`, `report.sent`, `alert.fired`, `insight.created`,
  `sync.completed`. Omit for all of them.
- The 201 answer carries the webhook and its **`secret`, shown once**. Store it in your secret manager immediately;
  the list route never returns it again. Lost it: delete the webhook and create a new one.

Unsubscribe: `DELETE /v1/workspaces/{workspaceId}/webhooks/{webhookId}` (204).

## A delivery

A JSON `POST` to your URL:

```json
{ "id": "…", "event": "report.completed", "workspace_id": "…",
  "report": { "id": "…", "name": "…", "summary": "…", "url": "…" },
  "actor": { "name": "…" }, "metadata": {}, "timestamp": "…" }
```

Headers: `X-Electe-Event`, `X-Electe-Timestamp` (Unix time in **milliseconds**), `X-Electe-Signature: sha256=<hex>`.

A delivery carries the report's id, name, summary and link, never its figures: fetch the report through the API if
you need them.

## Verify every delivery

The signature is the HMAC-SHA-256 of `<timestamp>.<raw body>`, keyed with the webhook's secret. Verify against the
**raw bytes** as received, before any JSON parsing, with a constant-time comparison, and reject timestamps more than a
few minutes old: the timestamp is inside the signed string, so this is what stops a captured delivery being replayed.

```python
import hmac, hashlib, time

def verify(secret: str, raw_body: bytes, timestamp, signature, tolerance_s=300) -> bool:
    # X-Electe-Timestamp is Unix time in milliseconds, as a string. Headers are untrusted:
    # anything malformed is refused, never raised.
    if not isinstance(timestamp, str) or len(timestamp) > 16 or not (timestamp.isascii() and timestamp.isdigit()):
        return False
    if abs(time.time() * 1000 - int(timestamp)) > tolerance_s * 1000:
        return False
    expected = "sha256=" + hmac.new(secret.encode(), timestamp.encode() + b"." + raw_body, hashlib.sha256).hexdigest()
    if not isinstance(signature, str):
        return False
    return hmac.compare_digest(expected.encode(), signature.encode("utf-8", "replace"))
```

```js
import { createHmac, timingSafeEqual } from "node:crypto";

export function verify(secret, rawBody /* Buffer */, timestamp, signature, toleranceMs = 300_000) {
  // X-Electe-Timestamp is Unix time in milliseconds, as a string.
  if (!/^\d+$/.test(timestamp ?? "") || Math.abs(Date.now() - Number(timestamp)) > toleranceMs) return false;
  const expected = "sha256=" + createHmac("sha256", secret)
    .update(`${timestamp}.`).update(rawBody).digest("hex");
  const a = Buffer.from(expected), b = Buffer.from(signature ?? "");
  return a.length === b.length && timingSafeEqual(a, b);
}
```

In Express, read the body with `express.raw({ type: "application/json" })` on the webhook route; a JSON parser
changes the bytes and every signature fails.

## Retries and idempotency

- Answer `2xx` quickly (queue the work); anything else is a failure.
- A failed delivery is retried up to five times, at least 90 seconds apart. **Five error answers in a row disable the
  webhook**: re-create it after fixing the endpoint.
- `id` is stable per report and event: store the ids you processed and drop a repeat.

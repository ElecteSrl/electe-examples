# Errors

Every non-2xx answer is an RFC 9457 problem document, `Content-Type: application/problem+json`:

```json
{ "type": "https://…", "title": "…", "status": 401, "code": "UNAUTHORIZED", "detail": "…" }
```

Branch on `code` (stable); show `detail` to a person; do not parse `title`. Real captured examples are in
`fixtures/` in this repository.

| Code | Status | Meaning | Do |
|---|---|---|---|
| `VALIDATION_ERROR` | 400 | The request body or a parameter is invalid; `detail` says which | Fix the request |
| `UNAUTHORIZED` | 401 | Missing, malformed, revoked or unknown key | Check the header is `Authorization: Bearer <key>`; issue a new key if it was revoked |
| `KEY_EXPIRED` | 401 | The key's validity window has ended | Issue a new key |
| `KEY_NOT_YET_VALID` | 401 | The window has not started | Wait, or issue a key without a start date |
| `FORBIDDEN` | 403 | The key lacks the scope (the answer names `required_scope`) or the role (webhooks need an owner or admin; ingest refuses a viewer) | Check `GET /v1/me`; use a key with the right scope |
| `KEY_IP_NOT_ALLOWED` | 403 | The caller's IP is outside the key's networks | Call from an allowed network, or widen the key |
| `NOT_FOUND` | 404 | Does not exist, **or the key cannot see it** (deliberately the same) | Check the key's workspaces in `GET /v1/me` |
| `METHOD_NOT_ALLOWED` | 405 | Wrong method for the route | Check [routes](routes.md) |
| `INGEST_CONFLICT` | 409 | A row in the ingest batch is already filed in another workspace; nothing written | Check the `workspaceId`; do not retry unchanged |
| `PAYLOAD_TOO_LARGE` | 413 | Body too large (ingest: 500 events / 5,000 rows) | Split the request |
| `RATE_LIMITED` | 429 | Per-key, per-minute rate limit | Wait `Retry-After` seconds |
| `KEY_USAGE_LIMIT_EXCEEDED` | 429 | The key's hourly or daily budget (API and MCP together) is spent | Wait `Retry-After`; the budget resets on the UTC hour or day |
| `INTERNAL_ERROR` | 500 | Server error | Retry with back-off; report the time and route to support |
| `UPSTREAM_ERROR` | 502 | A platform service failed or timed out (e.g. the report Markdown route) | Retry with back-off |
| `SERVICE_UNAVAILABLE` | 503 | Temporarily unavailable | Retry with back-off |
| `KEY_LIMIT_UNAVAILABLE` | 503 | The key's budget could not be checked, so the request was refused | Retry with back-off |
| `UPSTREAM_AUTH` | 503 | The API could not authenticate to an internal service: an ELECTE setting, never your key | Retry later; tell support if it persists |
| `BILLING_*` | 400–503 | See [billing](billing.md) | |


## Retry policy

Retry only `429`, `500`, `502` and `503`, honouring `Retry-After` when present, otherwise exponential back-off with jitter
(1 s, 2 s, 4 s … capped at 30 s, about five attempts). For writes, retry with the same ingest `id`s or the same
`Idempotency-Key`. Never retry a `400`, `401`, `403` or `404` unchanged.

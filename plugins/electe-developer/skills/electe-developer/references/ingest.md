# Sending figures in: `POST /v1/workspaces/{workspaceId}/ingest`

Needs a "Read and write" key (`data:write`). A workspace viewer is refused. The figures feed the workspace's forecasts.

## Body

One event, an array of events, or `{ "events": [...] }`. At most **500 events and 5,000 rows per request**. One
invalid event refuses the whole request before anything is written.

| Field | Meaning |
|---|---|
| `id` | Idempotency key (≤200 chars). An id already seen for this user is answered `duplicate` and writes nothing. **Required with `mode: "add"`.** |
| `event_type` | `data.sales` (default), `data.financial` or `data.batch` |
| `mode` | `set` (default) replaces the figure for that date and category; `add` increments it |
| `date` | `YYYY-MM-DD`, `YYYY-MM` (the first of the month) or an ISO 8601 timestamp |

- **`data.sales`:** `date`, `sales` (or `value`, or `amount`), optional `category`: `sales` (default), `revenue`,
  `expenses`, `profit`, `cash_flow`, `assets`, `liabilities`, `equity`, `stock_price`.
- **`data.financial`:** `date` and any of `revenue`, `expenses`, `profit`, `cash_flow`, `assets`, `liabilities`,
  `equity`.
- **`data.batch`:** `type` (`sales` or `financial`) and `records`, each shaped like the matching event.

Fields may also sit under `data`. A figure is a number or a plain numeric string.

## Examples

```bash
curl -s -X POST "https://api.electe.net/v1/workspaces/$WS/ingest" \
  -H "Authorization: Bearer $ELECTE_API_KEY" -H "Content-Type: application/json" \
  -d '{"id":"shop-2026-11-30","date":"2026-11-30","sales":1840.5}'
```

```json
{ "events": [
  { "id": "m-2026-10", "event_type": "data.financial", "date": "2026-10",
    "revenue": 128400, "expenses": 97250, "cash_flow": 21800 },
  { "id": "orders-2026-11-30-batch-1", "event_type": "data.batch", "type": "sales",
    "records": [ { "date": "2026-11-30", "sales": 310, "category": "revenue" },
                 { "date": "2026-11-29", "sales": 295, "category": "revenue" } ] }
] }
```

## Rules for a reliable sync

- Derive `id` from your own record (order id, export date plus batch number), never from a random value, so a retry
  after a timeout writes nothing twice.
- Use `set` for "the figure for this date is X" (exports, end-of-day totals). Use `add` only for increments, and only
  with an `id`.
- Chunk large back-fills to 500 events and 5,000 rows per request, oldest first.
- `409 INGEST_CONFLICT` means a row in the batch is already filed in another workspace; nothing was written. Check you
  are sending to the right `workspaceId`; retrying unchanged will fail again.
- `413 PAYLOAD_TOO_LARGE` means the request is too large: split it. `400 VALIDATION_ERROR` names the bad event.

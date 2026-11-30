# Billing through the API

For apps that let a customer manage their ELECTE subscription. Only the workspace owner's key can use these
routes (`BILLING_NOT_OWNER` otherwise). Reads need `billing:read`; writes need `billing:write` (not covered by `read`).

| Route | Use |
|---|---|
| `GET /v1/workspaces/{workspaceId}/billing` | Current plan (`none` when nothing is bought or granted) and how it is paid |
| `GET /v1/workspaces/{workspaceId}/billing/invoices` | Invoices, newest first, with hosted links |
| `POST /v1/workspaces/{workspaceId}/billing/portal-session` | A Stripe Customer Portal link: payment method, invoices, anything the API does not cover |
| `POST /v1/workspaces/{workspaceId}/billing/cancel` | Cancel at the end of the paid period |
| `POST /v1/workspaces/{workspaceId}/billing/plan` | `{ "plan": "starter" \| "professional", "seats": 1–100 }`, either or both; the billing period is kept |

`professional` is the plan shown as **Business**. Enterprise is sold by contact, not through the API. Seats cannot go
below the people already using the plan.

## Idempotency-Key (required on every write)

1–128 printable characters, unique per change. Repeating the same key with the same body within 48 hours replays the
first answer (header `Idempotent-Replayed: true`) and changes nothing; the same key with a different body answers
`409 BILLING_IDEMPOTENCY_CONFLICT`. Generate one per user action and reuse it on retries of that action.

```bash
# CHANGE_ID is created once for this change (e.g. a UUID stored with the user's request) and reused on every retry.
curl -s -X POST "https://api.electe.net/v1/workspaces/$WS/billing/plan" \
  -H "Authorization: Bearer $ELECTE_API_KEY" -H "Content-Type: application/json" \
  -H "Idempotency-Key: $CHANGE_ID" \
  -d '{"seats":5}'
```

## Refusals worth handling

| Code | Meaning | Do |
|---|---|---|
| `BILLING_NOT_OWNER` (403) | The key is not the workspace owner's | Use the payer's key |
| `BILLING_IDEMPOTENCY_KEY_REQUIRED` (400) | No `Idempotency-Key` header | Add one |
| `BILLING_NO_SUBSCRIPTION` (404) | Nothing to change | Send the user to sign up on the platform |
| `BILLING_PREPAID_TERM` (409) | A prepaid agent term is running | Wait for its end, or use the portal |
| `BILLING_INVALID_REQUEST` (400) | Bad body, or a subscription on a price no longer sold | Fix the body, or open a portal session |
| `BILLING_IDEMPOTENCY_IN_PROGRESS` (409) | The same key is still being processed | Retry later with the same key |
| `BILLING_IDEMPOTENCY_CONFLICT` (409) | Same key, different body | Use a new key for a new change |
| `BILLING_RATE_LIMITED` (429) | Too many billing writes | Honour `Retry-After` |
| `BILLING_STRIPE_ERROR`, `BILLING_UNAVAILABLE` (502/503) | Payment provider trouble | Retry later with the same key |

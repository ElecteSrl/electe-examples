# Platform API routes (v1)

Base `https://api.electe.net`. Every route takes `Authorization: Bearer <key>`. `{workspaceId}` is a UUID the key must
have an active membership in. Lists take `limit` (1–100, default 25) and `offset`. The live list is
`https://api.electe.net/?path=openapi`; this table matches the snapshot in `openapi/` (a test fails when they differ).

## Identity and workspaces

| Route | Scope | What it answers |
|---|---|---|
| `GET /v1/me` | any valid key | The key's user, scopes, reachable workspaces and restrictions |
| `GET /v1/workspaces` | `workspaces:read` | The workspaces this key can reach |
| `GET /v1/workspaces/{workspaceId}` | `workspaces:read` | One workspace, with the key's role in it |

## Data, reports and usage

| Route | Scope | What it answers |
|---|---|---|
| `GET /v1/workspaces/{workspaceId}/data-sources` | `data-sources:read` | Connected data sources; credentials are never returned |
| `GET /v1/workspaces/{workspaceId}/reports` | `reports:read` | Generated reports (the body is on the single-report route) |
| `GET /v1/reports/{reportId}` | `reports:read` | One report with its generated content |
| `GET /v1/reports/{reportId}/status` | `reports:read` | Generation stage: `queued`, `analysing`, `writing`, `exporting`, `completed`, `failed` |
| `GET /v1/reports/{reportId}/markdown` | `reports:read` | The report as Markdown for an AI agent (format `electe-report/1`): YAML front matter (id, name, type, language, period, currency, revision, confidence, source freshness, review status), then every figure as the PDF prints it. Only for a completed report not held for review; otherwise 404 |
| `GET /v1/workspaces/{workspaceId}/usage` | `usage:read` | Metered usage for the key's user, the records billing is computed from |

Polling a report: call `…/status` with a back-off (start at 2 s, cap at 30 s) until `completed` or `failed`, then
read the report or its Markdown. `python/wait_for_report.py` and `node/wait-for-report.mjs` do this.

## Metrics, dashboards and forecasts

All figures are strings, exactly as computed. Quote them; do not recompute.

| Route | Scope | What it answers |
|---|---|---|
| `GET /v1/workspaces/{workspaceId}/metrics` | `metrics:read` | The workspace's metrics with definitions (slug, name, description, unit, current value). `language`: en, it, de, es, fr, ja |
| `GET /v1/workspaces/{workspaceId}/metrics/{metricSlug}` | `metrics:read` | One metric's latest value, comparisons, breakdown, refresh status and series. `periods` 1–24 (default 12), `from`/`to` as YYYY-MM-DD, `language` |
| `GET /v1/workspaces/{workspaceId}/dashboards` | `dashboards:read` | Dashboards, the default first |
| `GET /v1/workspaces/{workspaceId}/dashboards/{dashboardId}` | `dashboards:read` | A dashboard's tiles: each metric's value, comparison and recent series. `language` |
| `GET /v1/workspaces/{workspaceId}/forecasts` | `forecasts:read` | Saved forecasts with the latest run of each, newest first. `metric` filters by metric. A run its own fit rejected carries the verdict and fit, never a forecast value |

A metric filtered on a personal field is never published through the API.

## Webhooks

| Route | Scope | What it does |
|---|---|---|
| `GET /v1/workspaces/{workspaceId}/webhooks` | `webhooks:read` | List the workspace's webhooks; the signing secret is never returned |
| `POST /v1/workspaces/{workspaceId}/webhooks` | `webhooks:write` | Subscribe an https URL; answers 201 with the secret, shown once. Owners and admins only. See [webhooks](webhooks.md) |
| `DELETE /v1/workspaces/{workspaceId}/webhooks/{webhookId}` | `webhooks:write` | Unsubscribe; answers 204. Owners and admins only |

## Ingest

| Route | Scope | What it does |
|---|---|---|
| `POST /v1/workspaces/{workspaceId}/ingest` | `data:write` | Send sales or financial figures into the forecasts. All or nothing. See [ingest](ingest.md) |

## Billing

The payer's key only. Writes need an `Idempotency-Key` header. See [billing](billing.md).

| Route | Scope | What it does |
|---|---|---|
| `GET /v1/workspaces/{workspaceId}/billing` | `billing:read` | Plan and how it is paid |
| `GET /v1/workspaces/{workspaceId}/billing/invoices` | `billing:read` | Invoices of the paying subscription, newest first, with hosted links |
| `POST /v1/workspaces/{workspaceId}/billing/portal-session` | `billing:write` | A Stripe Customer Portal link for the payer |
| `POST /v1/workspaces/{workspaceId}/billing/cancel` | `billing:write` | Cancel at the end of the paid period |
| `POST /v1/workspaces/{workspaceId}/billing/plan` | `billing:write` | Change plan (`starter` or `professional`) and/or seats |

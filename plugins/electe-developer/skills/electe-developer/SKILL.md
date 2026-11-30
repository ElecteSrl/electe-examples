---
name: electe-developer
description: Developer guide for building on ELECTE (electe.net), the AI analytics and forecasting platform. Use when writing code that calls the ELECTE Platform API (api.electe.net, /v1 routes), sends figures with the ingest route, subscribes or verifies ELECTE webhooks, changes billing through the API, connects an MCP client to mcp.electe.net, or debugs an ELECTE error code, scope or rate limit.
---

# Building on ELECTE

ELECTE gives developers two surfaces:

| | Platform API | MCP server |
|---|---|---|
| Base | `https://api.electe.net` | `https://mcp.electe.net/sse` |
| Protocol | REST, JSON, `/v1` | JSON-RPC over HTTP `POST` (streamable HTTP; no event stream despite the path) |
| Auth | `Authorization: Bearer <key>` | `Authorization: Bearer <key>` (`x-api-key` also accepted) |
| Key from | platform Settings › API keys | platform **MCP Server** screen (a separate key) |
| Use it for | your own code: read workspaces, reports, metrics, dashboards, forecasts, usage; send figures in; webhooks; billing | an AI client querying the data a workspace's integrations have synced |

The live API description is `https://api.electe.net/?path=openapi` (ReDoc at
`https://api.electe.net/.netlify/functions/docs?path=redoc`). When this guide and the live document differ, the live
document wins. Runnable examples for every route are in this repository: `curl/`, `python/`, `node/`, `mcp/`.

## Working rules

1. **Never put a key in code or a repository.** Read it from an environment variable (`ELECTE_API_KEY`). Only a
   SHA-256 hash is stored server-side, so a lost key cannot be recovered: revoke it and issue another.
2. **Start every integration with `GET /v1/me`.** It answers which user the key belongs to, its scopes, its
   workspaces and its restrictions (workspace, IP networks, validity window, hourly and daily budget). Most "why is
   this 403/404" questions are answered there.
3. **Ask for the narrowest scope.** `read` covers every read except billing. Narrower: `workspaces:read`,
   `data-sources:read`, `reports:read`, `usage:read`, `metrics:read`, `dashboards:read`, `forecasts:read`,
   `webhooks:read`, `billing:read`. Writes need a key created as "Read and write" (`data:write`, `webhooks:write`);
   `billing:read` and `billing:write` are separate and only the workspace owner's key can use them.
4. **Figures are strings. Quote them, never recompute them.** Metric, dashboard and forecast routes answer every
   number exactly as the database computed it (`"-0.10"`, not `-0.1`). Parse for display if you must, but do not
   round, sum or re-derive a figure and present it as ELECTE's.
5. **A rejected forecast carries no forecast value.** A saved forecast whose own fit rejected it returns its verdict
   and fit metrics only. Show the verdict; do not fill the gap.
6. **404 can mean "not yours".** A resource the key cannot see answers exactly like one that does not exist, on
   purpose. Check the key's workspaces before concluding something was deleted.
7. **Respect the rate-limit headers.** Every answer carries `X-RateLimit-Limit`, `X-RateLimit-Remaining`,
   `X-RateLimit-Reset` (Unix time); a `429` adds `Retry-After`. Wait that long; never retry in a tight loop.
8. **Every write that can be repeated is idempotent: use it.** Ingest events take an `id`; billing writes require an
   `Idempotency-Key` header. Reuse the same key when retrying the same change.
9. **Errors are RFC 9457 problem documents** (`application/problem+json`) with a stable `code`. Branch on `code`,
   show `detail`, never parse `title`.

## Pagination

List routes take `limit` (1–100, default 25) and `offset`. Page until a page comes back shorter than `limit`.

## Where to look next

- Every route, its scope and parameters: [routes](references/routes.md)
- Sending sales and financial figures in: [ingest](references/ingest.md)
- Subscribing to events and verifying deliveries: [webhooks](references/webhooks.md)
- Plan, seats, invoices and the customer portal: [billing](references/billing.md)
- Error codes and what to do with each: [errors](references/errors.md)
- Connecting an MCP client, the seven tools: [mcp](references/mcp.md)

## Quick start

```bash
export ELECTE_API_KEY=...            # Settings › API keys on platform.electe.net
curl -s https://api.electe.net/v1/me -H "Authorization: Bearer $ELECTE_API_KEY"
curl -s "https://api.electe.net/v1/workspaces?limit=10" -H "Authorization: Bearer $ELECTE_API_KEY"
```

```python
import os, json, urllib.request

def electe(path, method="GET", body=None, headers=None):
    req = urllib.request.Request(
        "https://api.electe.net" + path,
        method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": f"Bearer {os.environ['ELECTE_API_KEY']}",
                 "Content-Type": "application/json", **(headers or {})},
    )
    with urllib.request.urlopen(req) as r:   # raises HTTPError on non-2xx; read e.read() for the problem document
        return json.loads(r.read() or b"null")

me = electe("/v1/me")
```

A fuller client with rate-limit handling is `python/electe_api.py` (standard library) and `node/electe-api.mjs`
(`fetch`, no dependencies) in this repository.

## Support

API questions: support@electe.net. Status: the platform's status page, linked from electe.net.

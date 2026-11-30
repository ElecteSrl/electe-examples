# The ELECTE MCP server

| | |
|---|---|
| Endpoint | `https://mcp.electe.net/sse` |
| Transport | JSON-RPC over HTTP `POST` (streamable HTTP). `/sse` is a name only: there is no event stream to subscribe to |
| Auth | `Authorization: Bearer <key>` (`x-api-key: <key>` also accepted). Keys are personal, created and revoked on the platform's **MCP Server** screen, separate from API keys |
| Budget | A key's hourly and daily request budget counts API and MCP calls together |
| Direction | Read-focused and one-directional: clients query ELECTE; ELECTE never acts on external systems through MCP |
| Residency | Data hosted in Germany; the server sends nothing to model providers |

## Tools

| Tool | What it does |
|---|---|
| `list_integrations` | The workspace's connected integrations |
| `get_integration` | One integration's details |
| `get_data_sources` | The data sources and their state |
| `get_synced_data` | Records an integration has synced |
| `search_synced_data` | Search across synced records |
| `get_sync_logs` | Recent sync runs and their outcome |
| `sync_integration` | Trigger a sync (the one action; the same one the user can trigger in the app) |

The live list is the server's own `tools/list`; when it differs from this table, the server wins.

## Connect a client

Claude Code:

```bash
claude mcp add --transport http electe https://mcp.electe.net/sse \
  --header "Authorization: Bearer $ELECTE_MCP_KEY"
```

Claude Desktop and other clients: the configs in this repository's `mcp/` folder (`claude_desktop_config.json` goes
through `mcp-remote` with the header passed via `env`, so the key stays out of the process list).

## Call it without a client

```bash
curl -s https://mcp.electe.net/sse \
  -H "Authorization: Bearer $ELECTE_MCP_KEY" -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
```

A full session is `initialize`, then `notifications/initialized`, then `tools/list` or `tools/call`;
`mcp/mcp_client.py` does it in 120 lines of standard library. Without a key the server answers `401` with a
JSON-RPC error `-32600` (`fixtures/mcp-401-missing-key.json`).

## API or MCP?

- Your own backend, a scheduled job, a webhook consumer, anything that writes: the **API**.
- An AI assistant answering questions over a workspace's synced data: **MCP**.

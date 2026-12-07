# Configure Factory-A Workers

Each MCP host can use its own Worker routes. Copy the bundled
`mcp_server/workers.yaml` to a folder you manage and set
`FACTORY_WORKER_CONFIG` in your MCP launcher environment to the absolute
path of that copy. Reconnect MCP once after setting the environment. Editing the
YAML thereafter takes effect on the next call.

```yaml
worker_broker:
  routing_strategy: priority_fallback
  fallback_on: []
  workers:
    - id: local-qwen
      base_url: http://127.0.0.1:11434/v1
      model: your-installed-model-id
    - id: cloud-backup
      enabled: false
      base_url: https://your-gateway.example/v1
      api_key_env: MY_GATEWAY_KEY
      model: your-provider-model-id
```

Hosted routes use HTTPS and read their key from the named environment variable.
Loopback HTTP can run without a key. Credentials belong in your launcher
environment, never in the YAML. Use a base URL ending before
`/chat/completions`. Endpoint and model must support the OpenAI-compatible
chat completion contract. Keep IDs `deepseek` and `kimi` in your configuration
if existing clients use those compatibility tools.

Use `worker_list` to find your aliases. Send a prompt with `worker_run`, or
pass an alias as the existing `model` argument to `worker_write`. Select
`auto` to use the first enabled route. Adding `HTTP_402` or `HTTP_429` to
`fallback_on` explicitly allows `auto` to send the same prompt to the next
enabled endpoint on that response. Explicit aliases always stay on that
route. Failed auth, redirects, network timeouts and truncated responses do
not trigger fallback. The writer requires a nonempty response with
`finish_reason: stop`.

## 2-Layer Token-Saver Lock (First-Run Prompt)

Factory-A v0.9.5 broadcasts protocol-level MCP instructions on startup. Once per repository, paste this prompt into your AI client (Antigravity, Claude, Codex, or Cursor) so the orchestrator verifies your Worker route and appends a concise reminder into its own native project rule file (`CLAUDE.md`, `AGENTS.md`, or `GEMINI.md`) without overwriting existing rules:

```text
Call Factory-A worker_list to verify my configured Workers, then append a concise "## Factory-A Worker & Gate Rules" reminder to this project's native agent .md file (CLAUDE.md / AGENTS.md / GEMINI.md, preserving all existing content) so future sessions delegate bulk code writing to worker_write / worker_run by default and verify outputs through Factory-A gates.
```

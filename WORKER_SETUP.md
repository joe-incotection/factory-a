# Configure Factory-A Workers

## Start here on any desktop MCP client

Factory-A uses the same Worker API settings across IDEs and desktop clients
running under one Windows account. Connect Factory-A MCP, then ask your agent
to check `worker_list`. It will report whether an enabled Worker has a key.
If unavailable, the result includes setup and skip instructions. Worker API is
optional; you can continue with your host's agent.

To store a key locally, open a terminal and run the Python used by your MCP
installation with `mcp_server/worker_credentials.py`:

```text
python <Factory-A-folder>/mcp_server/worker_credentials.py upsert --id my-worker --base-url https://your-endpoint/v1 --model your-model --index 0 --key-stdin
```

Replace the endpoint/model with the values provided by your API service. The
terminal asks for the key with input hidden. It stores it in Windows Credential
Manager. Do not paste keys into chat or put them in source files. Run `list`
to inspect aliases, `remove --id my-worker` to remove one, or `skip` to leave
settings alone. `--preset <existing-route-id>` copies an existing endpoint/model.

The shared file is `%LOCALAPPDATA%/Factory-A/workers.yaml`. Each call reloads
that file. Explicit `FACTORY_WORKER_CONFIG` overrides it. When neither exists,
Factory-A reads its packaged compatibility routes. Agents can help with endpoint,
model and config paths; the user supplies the secret locally.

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





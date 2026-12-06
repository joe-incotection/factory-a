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

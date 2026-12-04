# Factory-A MCP Server Setup (v0.8.0)

Register `python` as the stdio command and the absolute path to `mcp_server/server.py` as its argument. Works with **Claude Code, Claude Desktop, Cursor, Codex CLI, and Antigravity**.

```json
{
  "mcpServers": {
    "factory-a": {
      "command": "python",
      "args": ["<ABSOLUTE_PATH>/mcp_server/server.py"]
    }
  }
}
```

## Prerequisites
```bash
python -m pip install mcp pytest pyyaml jsonschema
```

## Tools (9 tools)

| Tool | Purpose |
| --- | --- |
| `factory_a_language_discover` | Read-only bounded workspace scan across Python/JS/TS/Go/Rust/SQL/JSON/YAML + toolchains + plugin contract v1. |
| `factory_a_language_check` | Fail-closed quality gate in a disposable copy (`LANGUAGE_QUALITY_ONLY`: syntax/type/tests/schema + redacted secret scan + custom declarative plugins). |
| `factory_a_language_prepare` | Generates hash-bound `json-stdio-v1` bridge files (`__init__.py`, `_fca_bridge.py`, `bridge.json`) for JS/TS/Go/Rust modules before spec approval. |
| `factory_a_run_gate` | Runs `run_gate.py` contract gate (hallucination check → tests → replay → Gate-C receipt). |
| `memory_map_pack` | Reads `<workspace>/.factory-a/memory_map/*.yaml` knowledge nodes as structured context. |
| `memory_map_validate` | Validates workspace memory map YAML nodes against schema. |
| `memory_map_save` | Appends a new governed knowledge node (append-only, auto-ID). |
| `worker_deepseek` | Delegates tasks to DeepSeek (requires `DEEPSEEK_API_KEY`). |
| `worker_kimi` | Delegates tasks to Kimi/Moonshot (requires `MOONSHOT_API_KEY`). |

## Licensing & Founding Rate
Factory-A v0.8.0 includes a **60-Day Free Preview** (no card, no auto-charge).
Register your email at **https://incott.dev** to lock in the **\$9.90/month Founding Rate**.

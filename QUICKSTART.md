# Factory-A Quickstart (v0.8.0)

New to Factory-A? See the full step-by-step checklist in **[ONBOARDING.md](ONBOARDING.md)**.

## 1. Install Dependencies

Requires Python 3.10+ on `PATH`:

```bash
python -m pip install pytest pyyaml jsonschema mcp
```

## 2. Run the Included Contract Demo

```bash
python run_gate.py examples/safe_stats --profile general
```

- Output: `PASS`
- Report: `examples/_safe_stats_gate_report.json`
- Receipt: `examples/safe_stats/receipts/`

## 3. Run Multi-Language Discovery & Quality Gates

Pass an explicit absolute path (relative paths are rejected by design):

```python
import json
from pathlib import Path
from gate_plugins import discover, check

root = str(Path("examples/js_stats").resolve())
print(json.dumps(discover(root), indent=2))
print(json.dumps(check(root, "javascript"), indent=2))
```

- See [LANGUAGE_GATES.md](LANGUAGE_GATES.md) for all supported languages (`python`, `javascript`, `typescript`, `go`, `rust`, `sql`, `json`, `yaml`) and canonical reason codes.
- See [CREATE_GATE_PLUGIN.md](CREATE_GATE_PLUGIN.md) to add custom declarative plugins.

## 4. Connect MCP to Your AI Client

Add to Claude Code, Codex CLI, Cursor, Antigravity, or Claude Desktop:

```json
{
  "mcpServers": {
    "factory-a": {
      "command": "python",
      "args": ["<absolute-path-to-repo>/mcp_server/server.py"]
    }
  }
}
```

## 5. 60-Day Free Preview & Founding Rate

Factory-A v0.8.0 includes a **60-Day Free Preview** (no card, no auto-charge).
Register your email at **[https://incott.dev](https://incott.dev)** to lock in the **\$9.90/month Founding Rate** and get notified 14 days before your preview ends.

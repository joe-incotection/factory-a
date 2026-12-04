# Factory-A Onboarding Board (v0.8.0)

Welcome to **Factory-A** — contract-driven AI coding, deterministic verification gates, multi-language quality checks, and portable project memory for every MCP-compatible AI client.

> **60-Day Free Preview (No Card Required)**
> Evaluate Factory-A free for **60 days** — no payment card, no automatic billing, no retroactive charge.
> After 60 days, continue with the **Founding Rate (\$9.90/month)**.
> **[Register your email at incott.dev](https://incott.dev)** to lock in the \$9.90/month Founding Rate and get notified 14 days before your preview ends.

---

## Onboarding Checklist (Start to Verified in ~5 Minutes)

Track your setup step by step:

| Step | Goal | Time | Status |
| --- | --- | --- | --- |
| **1. Install** | Install Python prerequisites + VS Code Extension (or clone repo) | 1 min | `[ ]` |
| **2. Connect MCP** | Wire Factory-A MCP into Claude Code, Codex, Cursor, or Antigravity | 1 min | `[ ]` |
| **3. Discover & Check** | Run `factory_a_language_discover` & `factory_a_language_check` on your repo | 1 min | `[ ]` |
| **4. Run Verified Demo** | Verify `examples/safe_stats` end-to-end and inspect the receipt | 1 min | `[ ]` |
| **5. Go Multi-Language / Custom** | Prepare a JS/TS/Go/Rust bridge or author a custom plugin | 2 min | `[ ]` |
| **6. Lock Founding Rate** | Register your email at [https://incott.dev](https://incott.dev) | 30 sec | `[ ]` |

---

## Step 1 — Install

### Prerequisites
- **Python 3.10+** on `PATH`
- Core Python packages:
  ```bash
  python -m pip install pytest pyyaml jsonschema mcp
  ```
- Optional language toolchains (only for the languages you check): `node` (JS), `tsc` (TS), `go` (Go), `cargo` (Rust). Missing toolchains always fail closed as `BLOCKED / TOOLCHAIN_MISSING` — never fake `PASS`.

### Option A: VS Code Extension (Fastest)
1. Install **Factory-A — Verified AI Coding** (`i1980200888.factory-a`) from the [VS Code Marketplace](https://marketplace.visualstudio.com/items?itemName=i1980200888.factory-a) (or install the `factory-a-0.8.0.vsix` package via **Extensions → Install from VSIX...**).
2. Open any project folder in VS Code and press `Ctrl+Shift+P` (`Cmd+Shift+P` on macOS).
3. Run **Factory-A: Discover Languages & Toolchains** or **Factory-A: Show MCP Server Setup**.

### Option B: Standalone Repository / CLI
```bash
git clone https://github.com/joe-incotection/factory-a.git
cd factory-a
python -m pip install pytest pyyaml jsonschema mcp
```

---

## Step 2 — Connect Your AI Client via MCP

Factory-A exposes a single stdio MCP server (`mcp_server/server.py`) that works identically across **Claude Code, Codex CLI, Cursor, Antigravity, and Claude Desktop**.

Add this entry to your AI client's MCP configuration (replace `<PATH_TO_FACTORY_A>` with your absolute path — or run **Factory-A: Show MCP Server Setup** in VS Code to copy the exact path automatically):

```json
{
  "mcpServers": {
    "factory-a": {
      "command": "python",
      "args": ["<PATH_TO_FACTORY_A>/mcp_server/server.py"]
    }
  }
}
```

### Bundled MCP Tools (9 tools in this package)

| Tool | What it does |
| --- | --- |
| `factory_a_language_discover` | Read-only bounded workspace scan across Python/JS/TS/Go/Rust/SQL/JSON/YAML + installed toolchains + missing requirements. |
| `factory_a_language_check` | Fail-closed quality gate in a disposable copy (`LANGUAGE_QUALITY_ONLY`: syntax/type/tests/schema + redacted secret scan + custom plugins). |
| `factory_a_language_prepare` | Generates hash-bound `json-stdio-v1` bridge files (`__init__.py`, `_fca_bridge.py`, `bridge.json`) for JS/TS/Go/Rust modules before spec approval. |
| `factory_a_run_gate` | Runs `run_gate.py` contract gate (hallucination check → tests → replay → Gate-C receipt). |
| `memory_map_pack` | Loads past governed knowledge nodes (`KNOWLEDGE_FACT` / `FORMULA` / `REASONING_PATTERN`) into the session. |
| `memory_map_validate` | Validates `.factory-a/memory_map/*.yaml` against schema. |
| `memory_map_save` | Appends a new governed knowledge node (append-only, auto-ID). |
| `worker_deepseek` | Delegates bounded coding tasks to DeepSeek (requires `DEEPSEEK_API_KEY`). |
| `worker_kimi` | Delegates long-context tasks to Kimi/Moonshot (requires `MOONSHOT_API_KEY`). |

---

## Step 3 — Run Multi-Language Discovery & Quality Check (2 Minutes)

Ask your AI client (or run via Python):

```python
from gate_plugins import discover, check

# 1. Inspect any workspace (read-only, never executes scripts)
print(discover("/absolute/path/to/your/project"))

# 2. Run quality checks in a disposable copy (caller files are never mutated)
print(check("/absolute/path/to/your/project", "javascript"))
print(check("/absolute/path/to/your/project", "sql", {"dialect": "sqlite"}))
print(check("/absolute/path/to/your/project", "json", {"schema_path": "schema.json"}))
```

**Important honesty boundary:**
- `factory_a_language_check` returns `scope: "LANGUAGE_QUALITY_ONLY"`.
- A quality `PASS` confirms syntax/types/schema/tests/secret-scan within declared scope — it is **not** full contract certification.
- Missing toolchains return `BLOCKED (TOOLCHAIN_MISSING)`. Ambiguous SQL dialects return `UNSUPPORTED (UNSUPPORTED_CHECK)`.

---

## Step 4 — Run the Included Verified Demo

Test the full contract-driven gate on the included `examples/safe_stats` module:

```bash
python run_gate.py examples/safe_stats --profile general
```

Expected output:
- Final status: **PASS**
- Report written to `examples/_safe_stats_gate_report.json`
- Receipt written under `examples/safe_stats/receipts/`

To run the fast Python phantom-name pre-check on existing code without a spec pack yet:
```bash
python run_gate.py "<your-python-folder>" --halonly
```

---

## Step 5 — Multi-Language Bridges & Custom Gate Plugins

- **Multi-language guide & reason codes:** Read [LANGUAGE_GATES.md](LANGUAGE_GATES.md)
- **Write your own custom gate plugin (Declarative Contract v1):** Read [CREATE_GATE_PLUGIN.md](CREATE_GATE_PLUGIN.md) — includes a tested JSON manifest example for running custom linters/test runners safely without shell execution.
- **Foreign-language production bridge:** Put JS/TS/Go/Rust source under `<module_id>/foreign/`, call `factory_a_language_prepare`, lock the 3 generated bridge contract files (`__init__.py`, `_fca_bridge.py`, `bridge.json`) in your spec hashes, and run full verification over finite JSON stdio.

---

## Step 6 — Free Preview & Month 3+ Founding Rate

| Stage | Access | Billing |
| --- | --- | --- |
| **Days 1–60 (Free Preview)** | Full evaluation access | **\$0** — no card required, no auto-charge |
| **Month 3+ (Founding Rate)** | Continued verified jobs & updates | **\$9.90/month** (voluntary opt-in via [incott.dev](https://incott.dev); cancel anytime) |

- **Privacy:** Your code and reports stay on your machine. License checks transmit only a product ID and a one-way SHA-256 device hash.
- **Zero lock-in:** If a preview or subscription ends, all existing source files, specs, memory maps, and reports remain 100% readable.

**Register now to lock your \$9.90/mo Founding Rate & receive 14-day advance reminders:**
👉 **[https://incott.dev](https://incott.dev)**

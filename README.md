# Factory-A (v0.8.0)

**Build to a contract. Verify work from humans or AI. Keep the evidence.**

Specs guide the build; deterministic gates check the submitted work. Passing runs produce reports and receipts, multi-language quality gates check polyglot workspaces without mutating your source, and an append-only memory map carries verified knowledge across AI sessions and vendors.

- **Start Here (Onboarding Board):** [ONBOARDING.md](ONBOARDING.md)
- **Register / Pricing (60-Day Free Preview → \$9.90/mo Founding Rate):** https://incott.dev
- **VS Code Marketplace:** [Factory-A — Verified AI Coding](https://marketplace.visualstudio.com/items?itemName=i1980200888.factory-a)
- **Multi-Language Gates & Bridges:** [LANGUAGE_GATES.md](LANGUAGE_GATES.md)
- **Build a Custom Plugin:** [CREATE_GATE_PLUGIN.md](CREATE_GATE_PLUGIN.md)
- **License:** [Commercial Software License — 60-Day Free Preview](LICENSE) (see [FREE-PREVIEW.txt](FREE-PREVIEW.txt))

---

## What's New in v0.8.0

1. **Multi-Language Quality Gates (`gate_plugins/`):**
   - Read-only bounded monorepo discovery (`factory_a_language_discover`) across **Python, JavaScript, TypeScript, Go, Rust, SQL, JSON, and YAML**.
   - Fail-closed quality checks (`factory_a_language_check`) executed in a **disposable copy** (`shell=False`, offline Go/Rust flags, bounded time & output, Windows Job Object cleanup, source-drift detection, and redacted secret-pattern scanning).
   - **Declarative Plugin Contract v1** ([CREATE_GATE_PLUGIN.md](CREATE_GATE_PLUGIN.md)) — add custom linters/test runners via validated JSON manifests with structured JUnit / Go-JSON test evidence (exit code `0` with zero tests never passes).
2. **Finite JSON-Stdio Foreign Bridge (`factory_a_language_prepare`):**
   - Hash-bound `json-stdio-v1` bridge for **JavaScript, TypeScript, Go, and Rust** modules so real foreign code executes cleanly inside Factory-A's contract & deterministic wiring verification pipeline.
3. **GitHub Onboarding Board ([ONBOARDING.md](ONBOARDING.md)) & VS Code Extension v0.8.0:**
   - New VS Code commands for multi-language discovery, quality checks, MCP setup, and onboarding.
4. **Commercial 60-Day Free Preview Terms:**
   - Free for **60 days** (no payment card, no automatic charge, no retroactive billing).
   - **\$9.90/month Founding Rate** after preview — register your email at **[https://incott.dev](https://incott.dev)** to lock in the rate and receive a 14-day advance reminder.

---

## What Factory-A actually does

**AI writes. Humans write. Factory-A verifies.**

Factory-A separates two clear levels of assurance so nothing is ever overstated:

| Level | Tools / Entry | What It Proves |
| --- | --- | --- |
| **Multi-Language Quality Gate** (`LANGUAGE_QUALITY_ONLY`) | `factory_a_language_discover`, `factory_a_language_check`, VS Code commands | Syntax, types, schema validation, structured tests (when declared), and redacted secret-pattern scanning in a disposable copy. **Not** full contract certification. |
| **Contract Gate & Certified Pipeline** | `run_gate.py`, `factory_a_run_gate`, `factory_a_language_prepare` + full spec pack | Contract-pack intake, wiring checks, phantom-name check, M8, Stage2 tests, M7 replay, and Gate-C receipts. **No spec pack, no full gate acceptance.** |

---

## Which path should I use?

| Your starting point | Choose | First Action |
| --- | --- | --- |
| First time using Factory-A | **Onboarding Board** | Follow [ONBOARDING.md](ONBOARDING.md) (~5 min checklist) |
| Check a polyglot repo right now | **Multi-Language Quality Gate** | Run `factory_a_language_discover` → `factory_a_language_check` ([LANGUAGE_GATES.md](LANGUAGE_GATES.md)) |
| Try the included contract demo | **A — Included Demo** | `python run_gate.py examples/safe_stats --profile general` |
| Already have Python code, no spec yet | **B — Lite Gate + Spec Draft** | `python run_gate.py "<folder>" --halonly`, then draft a spec pack |
| Build a new verified module (Python or JS/TS/Go/Rust) | **C — Spec-First + Bridge** | Use `examples/safe_stats/` + `factory_a_language_prepare` for foreign modules |

---

## Quick Demo (1 Minute)

Prerequisite: Python 3.10+ on `PATH`.

```bash
python -m pip install pytest pyyaml jsonschema mcp
python run_gate.py examples/safe_stats --profile general
```

Expect a final **PASS**, a JSON report at `examples/_safe_stats_gate_report.json`, and a receipt under `examples/safe_stats/receipts/`. See [QUICKSTART.md](QUICKSTART.md) and [ONBOARDING.md](ONBOARDING.md) for MCP and VS Code setup.

---

## Connect Any AI Client via MCP

```json
{
  "mcpServers": {
    "factory-a": {
      "command": "python",
      "args": ["<absolute path>/mcp_server/server.py"]
    }
  }
}
```

Works with **Claude Code, Codex CLI, Cursor, Antigravity, and Claude Desktop**. Exposes 9 self-contained tools in this repository (`factory_a_language_discover`, `factory_a_language_check`, `factory_a_language_prepare`, `factory_a_run_gate`, `memory_map_pack`, `memory_map_validate`, `memory_map_save`, `worker_deepseek`, `worker_kimi`).

---

## Licensing & Pricing

- **60-Day Free Preview:** Free to install and evaluate for 60 days — no credit card, no auto-charge, no retroactive billing.
- **Paid Subscription (Month 3+):** **\$9.90/month (Founding Rate)** — voluntary opt-in once billing opens at **[https://incott.dev](https://incott.dev)**.
- **Local & Private:** Source code and reports stay on your machine. See [LICENSE](LICENSE) and [FREE-PREVIEW.txt](FREE-PREVIEW.txt) for complete terms.

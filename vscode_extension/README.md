# Factory-A — Verified AI Coding (v0.8.0)

**AI writes. Humans write. Factory-A verifies.**

Contract-driven AI coding, **multi-language quality gates** (Python, JS, TS, Go, Rust, SQL, JSON, YAML), declarative custom plugin SDK, bundled **9-tool MCP server** (Claude Code, Codex CLI, Cursor, Antigravity, Claude Desktop), inline hallucination diagnostics, and deterministic Gate-C receipts.

> **60-Day Free Preview — No Card Required**
> Evaluate Factory-A free for **60 days** (no automatic billing, no retroactive charge).
> Continue in Month 3+ at the **Founding Rate (\$9.90/month)** — register your email at **[https://incott.dev](https://incott.dev)** to lock your rate and receive 14-day advance reminders.

---

## Commands (Command Palette → `Factory-A`)

| Command | What it does |
| --- | --- |
| **Factory-A: Discover Languages & Toolchains** | Read-only bounded workspace scan across Python/JS/TS/Go/Rust/SQL/JSON/YAML, installed executables, missing requirements, and plugin capabilities. |
| **Factory-A: Run Multi-Language Quality Check** | Runs fail-closed quality checks in a disposable copy (`LANGUAGE_QUALITY_ONLY`: syntax/type/schema/tests + redacted secret scan; never mutates caller files). |
| **Factory-A: Verify Folder (full gate)** | Full contract gate (`run_gate.py`: contract intake → hallucination check → tests → replay → Gate-C receipt). |
| **Factory-A: Check for Hallucinated Names (fast)** | Fast Python phantom-name & syntax pre-check with inline squiggles in the Problems panel. |
| **Factory-A: Add Master Guide to Folder (start here)** | Drops `FACTORY_A_START_HERE.md` + worked spec-pack examples into your workspace. |
| **Factory-A: Show MCP Server Setup (any AI client)** | Copies the exact `server.py` path and opens the MCP setup guide for Claude Code, Codex, Cursor, Antigravity, and Claude Desktop. |
| **Factory-A: Open Onboarding & Pricing Guide** | Opens the bundled `ONBOARDING.md` checklist and Founding Rate registration link. |

---

## Bundled MCP Server (9 Tools)

Any MCP-compatible AI client can connect directly to the bundled `engine/mcp_server/server.py`:
- **Multi-Language & Bridge (3):** `factory_a_language_discover`, `factory_a_language_check`, `factory_a_language_prepare`
- **Contract Gate (1):** `factory_a_run_gate`
- **Governed Memory Map (3):** `memory_map_pack`, `memory_map_validate`, `memory_map_save`
- **Workers (2):** `worker_deepseek`, `worker_kimi`

---

## Requirements

- **Python 3.10+** on `PATH`:
  ```bash
  python -m pip install pytest pyyaml jsonschema mcp
  ```
- Optional language toolchains (`node`, `tsc`, `go`, `cargo`) for the languages you verify. Missing tools fail closed as `BLOCKED (TOOLCHAIN_MISSING)` — never fake `PASS`.

## Licensing & Privacy

- **License:** Commercial Software License — 60-Day Free Preview → \$9.90/month Founding Rate (see `LICENSE` and `FREE-PREVIEW.txt`).
- **Privacy:** All checks run locally on your machine; source code and reports are never uploaded.
- **Website & Founding Rate Registration:** [https://incott.dev](https://incott.dev)
- **GitHub & Onboarding Board:** [https://github.com/joe-incotection/factory-a](https://github.com/joe-incotection/factory-a)

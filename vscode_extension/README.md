# Factory-A — Verified AI Coding (v0.9.4)

**AI writes. Humans write. Factory-A verifies.**

This VS Code extension is the thin editor surface for your locally installed **Factory-A Runtime** (33-tool MCP Control Plane, Multi-Language Quality Gates, Declarative Plugin SDK v1, JSON-stdio foreign bridges, compiled Micro-PAL native policy, and Gate-C receipts).

> **60-Day Free Preview — No Card Required**
> Download the licensed Factory-A Runtime at **[https://incott.dev/factory-a](https://incott.dev/factory-a/)** (free for 60 days, no automatic billing). Continue in Month 3+ at the **\$9.90/month Founding Rate**.

## Setup (2 Minutes)
1. Install this VS Code Extension (`i1980200888.factory-a`).
2. Install the **Factory-A Windows Preview Runtime** (`Install.cmd` installs cleanly into `%LOCALAPPDATA%\Factory-A-Preview` with an isolated Python 3.11 `.venv` — no global pip changes).
3. Open any workspace in VS Code → Command Palette (`Ctrl+Shift+P`) → **Factory-A: Discover Languages & Toolchains** or **Factory-A: Show MCP Server Setup**.

## Commands
- **Factory-A: Discover Languages & Toolchains** — Read-only monorepo scan across Python/JS/TS/Go/Rust/C/C++/SQL/JSON/YAML.
- **Factory-A: Run Multi-Language Quality Check** — Fail-closed disposable-copy quality check (`LANGUAGE_QUALITY_ONLY` + redacted secret scan).
- **Factory-A: Verify Folder (full gate)** — Contract gate with Gate-C receipt.
- **Factory-A: Check for Hallucinated Names (fast)** — Inline diagnostics in the Problems panel.
- **Factory-A: Add Master Guide to Folder** — Drops `FACTORY_A_START_HERE.md` and spec examples.
- **Factory-A: Show MCP Server Setup** — Copies the installed `mcp_server/server.py` path for Claude Code, Codex CLI, Cursor, and Antigravity.
- **Factory-A: Open Onboarding & Pricing Guide** — Opens `ONBOARDING.md` and `https://incott.dev/factory-a/`.

## Licensing & Privacy
- **Commercial Software License:** 60-Day Free Preview → \$9.90/mo Founding Rate (see `LICENSE` and `FREE-PREVIEW.txt`).
- **100% Local Execution:** Source code and reports never leave your machine.
- **Website & Downloads:** https://incott.dev/factory-a/
- **GitHub & Onboarding:** https://github.com/joe-incotection/factory-a

## Custom AI Workers

See [Worker setup](WORKER_SETUP.md) and [example routes](workers.example.yaml).

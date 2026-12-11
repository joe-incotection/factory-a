# Factory-A (v0.9.6)

**AI writes. Humans write. Factory-A verifies.**

Contract-driven AI coding control plane, multi-language quality gates (Python, JS, TS, Go, Rust, C, C++, SQL, JSON, YAML), declarative Plugin SDK v1, JSON-stdio foreign bridges, compiled Micro-PAL native policy, and Gate-C receipts across **Claude Code, Codex CLI, Cursor, and Antigravity**.

- **Product & Runtime Download:** https://incott.dev/factory-a/
- **Onboarding Board:** [ONBOARDING.md](ONBOARDING.md)
- **VS Code Marketplace (Thin Shell v0.9.6):** [Factory-A — Verified AI Coding](https://marketplace.visualstudio.com/items?itemName=i1980200888.factory-a)
- **Multi-Language Gates & Bridges:** [LANGUAGE_GATES.md](LANGUAGE_GATES.md)
- **Declarative Plugin SDK v1:** [CREATE_GATE_PLUGIN.md](CREATE_GATE_PLUGIN.md)
- **License:** [Commercial Software License — 60-Day Free Preview → \$9.90/mo Founding Rate](LICENSE) (see [FREE-PREVIEW.txt](FREE-PREVIEW.txt))

---

## Repository Scope (v0.9.4+)

This public repository hosts:
- Official **Onboarding, Multi-Language Gate, and Plugin SDK v1 documentation**
- The **Thin-Shell VS Code Extension** (`vscode_extension/`, ~52 KB)
- Worked **Smart Spec & Golden Contract templates** (`examples/`, `prompts/`, `FACTORY_A_START_HERE.md`)

The licensed **Factory-A Windows Preview Runtime** (36-tool MCP Control Plane, 4-engine AIEL-T, Gate-C Vault, compiled Micro-PAL `pal_gate.dll`, and `fca_access` Ed25519 license admission) is distributed as a signed per-user Windows package at **[https://incott.dev/factory-a/](https://incott.dev/factory-a/)**.

---

## Quick Start (3 Steps)

1. **Install the Licensed Factory-A Runtime** (60-Day Free Preview, no card required):
   - Download `Factory-A-Windows-0.9.6.zip` from **[GitHub Releases](https://github.com/joe-incotection/factory-a/releases/tag/v0.9.6)**, extract, and run `Install.cmd`.
   - Installs cleanly into `%LOCALAPPDATA%\Factory-A-Preview` with an isolated Python 3.11 `.venv` and offline wheels (zero global pip changes).
2. **Connect Your AI Client (MCP):**
   - Copy the generated `mcp-config.json` (Claude Code, Codex CLI, Cursor, Antigravity) or `vscode-mcp.json` into your client and reconnect.
3. **Install the VS Code Extension (`v0.9.6`):**
   - Install `i1980200888.factory-a` from the VS Code Marketplace and run **Factory-A: Discover Languages & Toolchains**.

See **[ONBOARDING.md](ONBOARDING.md)** for the full step-by-step checklist and **[CREATE_GATE_PLUGIN.md](CREATE_GATE_PLUGIN.md)** to author custom plugins.

---

## Pricing & Privacy

- **60-Day Free Preview:** \$0 for 60 days — no credit card, no automatic billing, no retroactive charges.
- **Month 3+ Founding Rate:** \$9.90/month — register your email at **[https://incott.dev/factory-a/#waitlist](https://incott.dev/factory-a/#waitlist)** to lock your rate and receive a 14-day advance reminder.
- **100% Local Execution:** Source code and reports never leave your machine. License checks send only a product ID and a one-way SHA-256 device hash.

## Custom AI Workers

See [Worker setup](WORKER_SETUP.md) and [example routes](workers.example.yaml).

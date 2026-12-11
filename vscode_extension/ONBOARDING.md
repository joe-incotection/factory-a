# Factory-A Onboarding Board (v0.9.6)

Welcome to **Factory-A** — the contract-driven AI verification control plane for **Claude Code, Codex CLI, Cursor, and Antigravity**.

> **60-Day Free Preview (No Card Required)**
> Evaluate the licensed Factory-A Runtime free for **60 days** — no payment card, no automatic billing, no retroactive charge.
> **[Register at incott.dev/factory-a](https://incott.dev/factory-a/#waitlist)** to lock the **\$9.90/month Founding Rate** and receive a 14-day advance reminder before preview ends.

---

## Onboarding Checklist (~5 Minutes)

| Step | Goal | Time | Status |
| --- | --- | --- | --- |
| **1. Install Runtime** | Extract `Factory-A-Windows-0.9.6.zip` and run `Install.cmd` | 2 min | `[ ]` |
| **2. Connect MCP** | Paste generated `mcp-config.json` into Claude / Codex / Cursor / Antigravity | 1 min | `[ ]` |
| **3. Install VS Code Shell** | Install `i1980200888.factory-a` (`v0.9.6`) from VS Code Marketplace | 30 sec | `[ ]` |
| **4. Run First Check** | Run `factory_a_language_discover` + `factory_a_language_check` on your workspace | 1 min | `[ ]` |
| **5. Lock Founding Rate** | Register your email at [https://incott.dev/factory-a/#waitlist](https://incott.dev/factory-a/#waitlist) | 30 sec | `[ ]` |

---

## Step 1 — Install the Licensed Factory-A Runtime (Windows x64)

1. Prerequisite: **Python 3.11 x64** on Windows.
2. Download `Factory-A-Windows-0.9.6.zip` from **[GitHub Releases](https://github.com/joe-incotection/factory-a/releases/tag/v0.9.6)** and extract it.
3. Run `Install.cmd` (no Administrator required):
   - Verifies package SHA-256 hashes against `MANIFEST.json`.
   - Installs into `%LOCALAPPDATA%\Factory-A-Preview` with an isolated `.venv` using bundled offline wheels.
   - Generates ready-to-paste `mcp-config.json` and `vscode-mcp.json`.

---

## Step 2 — Connect Your AI Client (36 MCP Tools)

Open `%LOCALAPPDATA%\Factory-A-Preview\mcp-config.json` and merge the `factory-a` block into your AI client config:

```json
{
  "mcpServers": {
    "factory-a": {
      "command": "%LOCALAPPDATA%\\Factory-A-Preview\\.venv\\Scripts\\python.exe",
      "args": ["-B", "%LOCALAPPDATA%\\Factory-A-Preview\\mcp_server\\server.py"]
    }
  }
}
```

Key tool groups exposed by the licensed Runtime:
- **Multi-Language Quality Gates & Bridge (3):** `factory_a_language_discover`, `factory_a_language_check`, `factory_a_language_prepare`
- **Production Job Pipeline (8):** `factory_a_production_guide`, `factory_a_spec_check`, `factory_a_rework_plan`, `factory_a_job_open`, `factory_a_job_approve`, `factory_a_job_submit`, `factory_a_job_status`, `factory_a_job_brief`
- **Safety & Mutation Gates (7):** `action_gate_check` (native `pal_gate.dll`), `action_gate_compile`, `factory_a_mutation_check`, `factory_a_run_gate`, `factory_a_demo_native_verify`, `factory_a_check_graph`, `factory_a_submit_reviewed_project`
- **Memory & Governance (5):** `memory_map_pack`, `memory_map_validate`, `memory_map_save`, `memory_gate_status`, `memory_gate_install`
- **Workers & Handoff (8):** `worker_list`, `worker_run`, `worker_deepseek`, `worker_kimi`, `worker_write`, `handoff_post`, `handoff_inbox`, `handoff_update`

---

## Step 3 — First Checks & Custom Plugins

- **Multi-language coverage & honest limits:** [LANGUAGE_GATES.md](LANGUAGE_GATES.md)
- **Author custom declarative plugins (JSON Contract v1):** [CREATE_GATE_PLUGIN.md](CREATE_GATE_PLUGIN.md)
- **Configure custom OpenAI-compatible AI Workers:** [WORKER_SETUP.md](WORKER_SETUP.md) (`workers.example.yaml`)
- **Save orchestrator tokens automatically (2-Layer Lock):** Paste the 1-line **First-Run Worker Self-Memo Prompt** from [WORKER_SETUP.md](WORKER_SETUP.md) once per repo so your main AI verifies `worker_list` and appends Factory-A worker rules to its own native `.md` (`CLAUDE.md`, `AGENTS.md`, or `GEMINI.md`).
- **Worked spec-pack templates:** See `examples/safe_stats/` and `FACTORY_A_START_HERE.md`.

---

## Step 4 — 60-Day Free Preview & Month 3+ Founding Rate

- **Days 1–60:** \$0 — no credit card, no auto-charge. Signed Ed25519 leases support offline use (up to 30 days per lease).
- **Month 3+:** \$9.90/month Founding Rate (voluntary checkout via **[https://incott.dev/factory-a/](https://incott.dev/factory-a/)**).
- **Zero Lock-In:** Your code, specs, memory maps, and reports stay 100% readable on your machine forever.

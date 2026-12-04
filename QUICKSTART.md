# Factory-A Quickstart (v0.9.1)

See the complete checklist in **[ONBOARDING.md](ONBOARDING.md)**.

## 1. Install the Licensed Windows Preview Runtime
1. Download `Factory-A-Windows-Preview-0.9.1.zip` from **[https://incott.dev/factory-a/](https://incott.dev/factory-a/)**.
2. Extract and run `Install.cmd` (requires Windows x64 + Python 3.11 x64).
3. Run `Run-Demo.cmd` inside `%LOCALAPPDATA%\Factory-A-Preview` to confirm installation.

## 2. Connect Your AI Client via MCP
Copy `%LOCALAPPDATA%\Factory-A-Preview\mcp-config.json` into **Claude Code, Codex CLI, Cursor, or Antigravity** and reconnect.

## 3. Install the VS Code Extension (v0.9.1)
Install `i1980200888.factory-a` from the VS Code Marketplace. It automatically detects `%LOCALAPPDATA%\Factory-A-Preview` and exposes:
- **Factory-A: Discover Languages & Toolchains**
- **Factory-A: Run Multi-Language Quality Check**
- **Factory-A: Show MCP Server Setup**
- **Factory-A: Verify Folder (full gate)**

## 4. Author Specs & Custom Plugins
- Spec template: `examples/safe_stats/` + `FACTORY_A_START_HERE.md`
- Multi-language coverage: [LANGUAGE_GATES.md](LANGUAGE_GATES.md)
- Declarative Plugin SDK v1: [CREATE_GATE_PLUGIN.md](CREATE_GATE_PLUGIN.md)

# Changelog

## 0.9.6

### Added
- 36 MCP tools.
- Opt-in `factory_a_job_author` queues bounded file authoring on an approved job, then routes immutable source through existing native verification.
- Shared external Worker configuration.
- Masked CLI BYOK via Windows Credential Manager, with Skip and environment-variable compatibility.
- `worker_list`, `worker_run`, and `worker_write` setup guidance for desktop clients.

### Changed
- Project-local `.factory-a` memory instructions resolve a scoped Stop-hook conflict.
- Host subagent completion is treated as a host responsibility, with reported provenance.
- Licensing remains enforced by existing entitlement; owner grant is excluded from the package.

### Fixed
- Regression-tested existing verified module reuse and wiring failure isolation.

### Notes
- A fresh Codex session spontaneously called `worker_list` and `worker_write`, then passed tests 16/16 and the quality gate. This was observed on one host only and is not a universal claim.
- Website postponed; Marketplace submission is manual.

### Upgrade (Windows)
1. Install the Windows ZIP.
2. Import the MCP config.
3. Upload the VSIX under the same extension identity.

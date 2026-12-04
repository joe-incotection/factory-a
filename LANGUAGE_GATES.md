# Factory-A Multi-Language Quality Gates & Production Bridge (v1)

Factory-A separates **fast multi-language quality checks** (`LANGUAGE_QUALITY_ONLY`) from **full native production certification** (`VERIFIED` with four-engine observed AIEL-T, Gate C receipt, M8/Stage2/M7, Vault, and deterministic wiring replay).

## 1. Workflow Overview

1. **Discover** (`factory_a_language_discover(root)`):
   - Read-only, bounded walk (max depth 8, max 10,000 files; skips `node_modules`, `.git`, `.factory-a`, `target`, `dist`, `build`, `.venv`, symlinks/junctions).
   - Requires an explicit absolute `root` path (never inferred from server cwd).
   - Returns all monorepo project scopes, detected languages, official plugin IDs/capabilities, installed tool paths, missing requirements, and the declarative plugin contract.
   - Never runs package scripts, downloads dependencies, or mutates files.

2. **Quality Check** (`factory_a_language_check(root, language, options)`):
   - Executes in a disposable temporary copy; verifies source inventory SHA-256 before and after (`SOURCE_CHANGED` on drift).
   - Uses `argv` lists with `shell=False`, offline Go/Rust env settings, bounded time (1..120s), bounded output (1 MiB), Windows Job Object cleanup, and a bounded secret-pattern scan (redacted: reports only `file`, `line`, `rule`).
   - Returns `scope: "LANGUAGE_QUALITY_ONLY"`. Never admitted directly into Vault.

3. **Prepare Foreign Production Bridge** (`factory_a_language_prepare(module_dir, module_id, language, entry, options)`):
   - Supported bridge languages: `javascript`, `typescript`, `go`, `rust`, `c`, `cpp` (`c++`, `cxx`, `cc`).
   - Foreign source lives inside `<module_dir>/<module_id>/foreign/`.
   - Generates three contract files inside `<module_dir>/<module_id>/` **before** `spec_check`/`job_open`/`job_approve`/`job_submit`:
     - `__init__.py` (exposes `run(dict)`)
     - `_fca_bridge.py` (standalone bundled runtime with no external Runtime imports)
     - `bridge.json` (hash-binds protocol `json-stdio-v1`, adapter version, entry, and exact SHA-256 of every file under `foreign/`)
   - Include those 3 generated files in `module.contract_files` and set `write_scope` to `["<module_id>/foreign/"]`.
   - Each call executes real foreign code in a disposable copy over strict finite JSON stdin/stdout (stderr for logs only). Invalid JSON, `NaN`/`Infinity`, nonzero exit, timeout, missing toolchain, or tampered foreign bytes raise immediately and never pass.

4. **Certify & Wire** (`factory_a_spec_check` -> `factory_a_job_open` -> `factory_a_job_approve` -> `factory_a_job_submit` -> `factory_a_job_status`):
   - Native four-engine AIEL-T, golden tests, Gate C receipt, M8/Stage2/M7, Vault, and 2x `copy_always` wiring replay run unchanged over the hash-bound bridge.

## 2. Official Language Coverage & Honest Scope

| Language | Official Checks | Toolchain / Dependencies | Notes & Limitations |
| --- | --- | --- | --- |
| `javascript` (`js`) | `node --check` + secret scan | `node` | Syntax only (`behavior_verified=false`). `.jsx` returns `UNSUPPORTED_CHECK` (needs compiler/custom plugin). |
| `typescript` (`ts`) | `tsc --noEmit --incremental false` + secret scan | `node` + local/global `tsc` | Typecheck only; pass `options.typescript_compiler` to pin a local compiler script. |
| `go` (`golang`) | `go vet ./...` + `go test -json ./...` + secret scan | `go` + `go.mod` | Runs strictly offline (`GOPROXY=off`, `GOFLAGS=-mod=readonly`). Parses real `go test -json` counts. |
| `rust` | `cargo check --offline --locked` + `cargo test --offline --locked` + secret scan | `cargo` + `Cargo.toml` + `Cargo.lock` | Runs offline with disposable `CARGO_TARGET_DIR`. Parses real test result counts. |
| `c` | `clang`/`gcc -fsyntax-only -Wall -Wextra` or MSVC `cl /nologo /Zs /W4 /TC` + secret scan | `clang` / `gcc` / `cc` / MSVC `cl.exe` | Zero binary execution in quality check; strict `-std` allowlist (`c99..c23`); missing compiler returns `BLOCKED (TOOLCHAIN_MISSING)`. |
| `cpp` (`c++`, `cxx`, `cc`) | `clang++`/`g++ -fsyntax-only -Wall -Wextra` or MSVC `cl /nologo /Zs /W4 /TP /EHsc` + secret scan | `clang++` / `g++` / `c++` / MSVC `cl.exe` | Zero binary execution in quality check; strict `-std` allowlist (`c++14..c++23`); missing compiler returns `BLOCKED (TOOLCHAIN_MISSING)`. |
| `python` (`py`) | `ast.parse` + optional `pytest --junitxml` + secret scan | `python` (+ `pytest` when tests exist) | Quality check only; full certification still uses `factory_a_job_submit`. |
| `sql` | SQLite `EXPLAIN` in isolated `:memory:` DB + secret scan | Python `sqlite3` + explicit `options.dialect="sqlite"` | Missing or non-sqlite dialect returns `UNSUPPORTED_CHECK`; use a custom plugin for Postgres/MySQL/etc. |
| `json` | Strict JSON parse + optional JSON Schema + secret scan | Python stdlib (+ `jsonschema` with `options.schema_path`) | Without `schema_path`, scope is `JSON_SYNTAX_ONLY` (never claims schema-validated). |
| `yaml` (`yml`) | `yaml.safe_load_all` + optional JSON Schema + secret scan | `PyYAML` (+ `jsonschema` with `options.schema_path`) | Without `schema_path`, scope is `YAML_SYNTAX_ONLY` (never claims schema-validated). |

## 3. Canonical Reason Codes

- `OK` — All executed checks passed within their declared scope.
- `INVALID_REQUEST` — Missing/relative root, invalid options, or bad arguments.
- `PATH_OUTSIDE_ROOT` — Traversal (`..`), absolute sub-path, symlink, or Windows junction detected.
- `LIMIT_EXCEEDED` — Depth (>8), file count (>10,000), size, or output (>1 MiB) cap exceeded.
- `TOOLCHAIN_MISSING` — Required compiler/runtime executable not installed (`status: "BLOCKED"`).
- `DEPENDENCY_MISSING` — Required lock/module manifest missing (`go.mod`, `Cargo.toml`/`Cargo.lock`) (`status: "BLOCKED"`).
- `CHECK_FAILED` — Syntax/type/schema/test check failed or test report missing/empty (`status: "FAIL"`).
- `CHECK_TIMEOUT` — Check exceeded bounded wall-clock timeout (`status: "FAIL"`).
- `SOURCE_CHANGED` — Workspace or foreign source bytes mutated during execution (`status: "FAIL"`).
- `SECRET_PATTERN` — Bounded secret-pattern scan matched a rule (value redacted) (`status: "FAIL"`).
- `UNSUPPORTED_CHECK` — Unsupported language, dialect, JSX, or feature (`status: "UNSUPPORTED"`).
- `INVALID_PLUGIN` — Custom plugin manifest failed contract v1 validation (`status: "FAIL"`).
- `INVALID_JSON_PROTOCOL` — Bridge input/output violated finite JSON object stdio protocol.

For authoring custom plugins, see [CREATE_GATE_PLUGIN.md](CREATE_GATE_PLUGIN.md).

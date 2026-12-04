# Creating a Factory-A Gate Plugin (Contract v1)

Factory-A multi-language quality gates accept **declarative JSON plugin manifests** inside the target project workspace. Custom plugins are never imported as arbitrary Python code from search paths, and commands never run through a shell (`shell=False`).

> **Boundary:** Custom and official language plugins return `scope: "LANGUAGE_QUALITY_ONLY"`. A quality `PASS` is **not** Factory-A native `VERIFIED` certification and is never admitted directly into the production Vault. For full module certification, use `factory_a_language_prepare` (for JS/TS/Go/Rust/C/C++ finite JSON-stdio modules) and submit through `factory_a_job_submit`.

## 1. Plugin Contract Schema (`schema_version = 1`)

Every custom plugin manifest is a UTF-8 JSON object (strict JSON: no duplicate keys, no `NaN`/`Infinity`, max 1 MiB) located at a safe relative path inside the explicit workspace root (no `..`, no absolute paths, no symlinks or Windows junctions).

### Top-level fields (all required; unknown keys rejected)

| Field | Type / Rule | Description |
| --- | --- | --- |
| `schema_version` | integer `1` | Contract version. Must be exactly `1`. |
| `id` | string `^[a-z][a-z0-9_.-]{0,63}$` | Unique plugin identity (e.g. `custom.postgres.sqlfluff`). |
| `version` | string `^[0-9]+\.[0-9]+\.[0-9]+$` | Semantic version (`MAJOR.MINOR.PATCH`). |
| `languages` | nonempty list of unique lowercase strings | Languages handled by this plugin (e.g. `["sql"]`, `["javascript"]`). |
| `timeout` | integer `1..120` | Overall per-check upper timeout cap in seconds. |
| `scope` | `"syntax" \| "type" \| "tests" \| "schema" \| "security"` | Primary verification scope. |
| `required` | boolean `true` | Mandatory checks cannot be silently skipped. |
| `checks` | nonempty list of check objects | Ordered checks executed in a disposable copy of the workspace. |

Forbidden keys such as `shell` are rejected with `INVALID_PLUGIN`.

### Check entry fields (unknown keys rejected)

| Field | Required | Rule |
| --- | --- | --- |
| `id` | Yes | Unique within `checks`, pattern `^[a-z][a-z0-9_.-]{0,63}$`. |
| `argv` | Yes | Nonempty list of strings (no NUL). `argv[0]` must be a plain executable name (no `/`, `\`, or drive letters). The only allowed placeholder is `{workspace}` (expanded to the disposable copy path). |
| `timeout` | Yes | Integer `1..120` seconds (effective timeout is `min(check.timeout, plugin.timeout, request.timeout)`). |
| `scope` | Yes | `"syntax" \| "type" \| "tests" \| "schema" \| "security"`. |
| `required` | Yes | Must be `true`. |
| `report_format` | Only when `scope == "tests"` | `"junit"` (JUnit XML `<testcase>`) or `"go-json"` (`go test -json` NDJSON). Forbidden on non-test checks. |
| `report_path` | Only when `scope == "tests"` | Safe relative POSIX path inside `{workspace}` where the test command writes its structured report. Forbidden on non-test checks. |

## 2. Fail-Closed Execution Rules

When `factory_a_language_check(root, language, {"custom_plugin": "<relpath>"})` runs:

1. **Manifest validation:** `gate_plugins.catalog.load_custom_plugin` checks path confinement, strict JSON, and schema. Any violation returns `FAIL` with `INVALID_PLUGIN` (or `BLOCKED` with `PATH_OUTSIDE_ROOT`).
2. **Disposable copy:** The workspace inventory is hashed before execution and copied to a temporary directory. Commands run inside that copy only; caller files and lockfiles are never mutated. If the original workspace changes during execution, the gate returns `FAIL` with `SOURCE_CHANGED`.
3. **Executable resolution:** `argv[0]` is resolved via `PATH` (`shutil.which`). Missing executables return `BLOCKED` with `TOOLCHAIN_MISSING`, never `PASS`.
4. **Structured test evidence:** For `scope == "tests"`, exit code `0` alone is **not** sufficient. The declared `report_path` must exist inside the disposable copy, parse cleanly, record `tests_total > 0`, and have `0` failed and `0` skipped test cases. Zero tests or a missing report returns `FAIL` (`CHECK_FAILED`).
5. **Bounded resources & cleanup:** Combined stdout/stderr is capped at 1 MiB (`LIMIT_EXCEEDED`), wall-clock time is bounded (`CHECK_TIMEOUT`), and Windows child trees are terminated via a kill-on-close Job Object.
6. **Secret scan:** Factory-A also runs its bounded secret-pattern scan across checked files (`SECRET_PATTERN` on match; matched secret values are never echoed).

## 3. Working Example Plugin (Tested)

Save this manifest at `plugins/js-unit-plugin.json` inside your workspace:

```json
{
  "schema_version": 1,
  "id": "custom.js.unit.example",
  "version": "1.0.0",
  "languages": [
    "javascript"
  ],
  "timeout": 30,
  "scope": "tests",
  "required": true,
  "checks": [
    {
      "id": "js-syntax",
      "argv": [
        "node",
        "--check",
        "{workspace}/index.js"
      ],
      "timeout": 15,
      "scope": "syntax",
      "required": true
    },
    {
      "id": "js-junit-tests",
      "argv": [
        "node",
        "{workspace}/run_tests.js",
        "{workspace}/reports/junit.xml"
      ],
      "timeout": 20,
      "scope": "tests",
      "required": true,
      "report_format": "junit",
      "report_path": "reports/junit.xml"
    }
  ]
}
```

## 4. Validate and Run Your Plugin

### Validate contract directly (Python)
```python
import json
from pathlib import Path
from gate_plugins import validate_plugin

manifest = json.loads(Path("plugins/js-unit-plugin.json").read_text(encoding="utf-8"))
normalized = validate_plugin(manifest)
print("VALID:", normalized["id"], normalized["version"])
```

### Execute via Factory-A MCP
```json
{
  "tool": "factory_a_language_check",
  "arguments": {
    "root": "C:/path/to/your/workspace",
    "language": "javascript",
    "options": {
      "custom_plugin": "plugins/js-unit-plugin.json"
    }
  }
}
```

Inspect `status`, `passed`, `reason_code`, `behavior_verified`, `plugin.sha256`, `source_sha256`, and `checks[*].tests_total / tests_passed / tests_failed / log_sha256`.

"""Factory-A multi-language quality gates (M2).

Public API:
    check(root, language, options=None) -> dict

Fail-closed quality verification for JS, TS, Go, Rust, Python, SQL (SQLite),
JSON, YAML, and explicit declarative custom plugins. Quality PASS is strictly
LANGUAGE_QUALITY_ONLY and is never equivalent to Factory-A VERIFIED.
"""

from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import shutil
import signal
import sqlite3
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

import yaml

try:
    import jsonschema
except Exception:  # pragma: no cover
    jsonschema = None  # type: ignore

from . import bridge_runtime, catalog

VERSION = "1.0.0"

MAX_FILES = 10000
MAX_FILE_BYTES = 32 * 1024 * 1024
MAX_TOTAL_BYTES = 100 * 1024 * 1024
MAX_OUTPUT = 1024 * 1024
SECRET_SCAN_BYTES = 2 * 1024 * 1024

DEFAULT_TIMEOUT = 60
MIN_TIMEOUT = 1
MAX_TIMEOUT = 120

ALLOWED_OPTIONS = frozenset({
    "files",
    "dialect",
    "schema_path",
    "custom_plugin",
    "typescript_compiler",
    "timeout",
    "run_tests",
})

LANGUAGE_ALIASES = {
    "js": "javascript",
    "ts": "typescript",
    "golang": "go",
    "yml": "yaml",
    "py": "python",
}

SUPPORTED_LANGUAGES = frozenset({
    "javascript",
    "typescript",
    "go",
    "rust",
    "python",
    "sql",
    "json",
    "yaml",
})

SECRET_RULES: List[Tuple[str, "re.Pattern[str]"]] = [
    ("aws_access_key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("github_token", re.compile(r"gh[pousr]_[A-Za-z0-9_]{36,}")),
    ("generic_sk_key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    (
        "private_key_header",
        re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----"),
    ),
    ("slack_token", re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}")),
    ("google_api_key", re.compile(r"AIza[0-9A-Za-z_-]{35}")),
]

SECRET_LIMITATION = "bounded secret-pattern scan is not a complete security audit"
QUALITY_LIMITATION = (
    "LANGUAGE_QUALITY_ONLY: quality PASS is not Factory-A native VERIFIED certification"
)

ENV_STRIP = (
    "NODE_OPTIONS",
    "NODE_PATH",
    "PYTHONPATH",
    "RUSTC_WRAPPER",
    "RUSTC_WORKSPACE_WRAPPER",
)

_RUST_TEST_RE = re.compile(
    r"test result:\s+(?:ok|FAILED)\.\s+(\d+)\s+passed;\s+(\d+)\s+failed"
)


# ---------------------------------------------------------------------------
# Result builders
# ---------------------------------------------------------------------------


def _empty_result(language: str) -> Dict[str, Any]:
    return {
        "schema_version": 1,
        "scope": "LANGUAGE_QUALITY_ONLY",
        "quality_only_not_certified": True,
        "status": "FAIL",
        "passed": False,
        "reason_code": "CHECK_FAILED",
        "workspace": None,
        "language": language,
        "plugin": {"id": "", "version": "", "sha256": "", "kind": "official"},
        "toolchain": {},
        "source_sha256": None,
        "checked_files": [],
        "behavior_verified": False,
        "checks": [],
        "evidence": {
            "source_sha256": None,
            "log_digests": {},
            "files_checked": 0,
        },
        "limitations": [QUALITY_LIMITATION, SECRET_LIMITATION],
    }


def _add_limitation(result: Dict[str, Any], text: str) -> None:
    if text not in result["limitations"]:
        result["limitations"].append(text)


def _make_check(
    check_id: str,
    scope: str,
    status: str,
    reason_code: str,
    *,
    command: Optional[List[str]] = None,
    exit_code: Optional[int] = None,
    duration_ms: int = 0,
    tests_total: int = 0,
    tests_passed: int = 0,
    tests_failed: int = 0,
    log_sha256: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    return {
        "id": check_id,
        "scope": scope,
        "status": status,
        "reason_code": reason_code,
        "command": command,
        "exit_code": exit_code,
        "duration_ms": int(duration_ms),
        "tests_total": int(tests_total),
        "tests_passed": int(tests_passed),
        "tests_failed": int(tests_failed),
        "log_sha256": log_sha256,
        "details": details or {},
    }


def _finalize(result: Dict[str, Any]) -> Dict[str, Any]:
    checks = result.get("checks") or []
    if checks:
        statuses = [c.get("status") for c in checks]
        if "FAIL" in statuses:
            result["status"] = "FAIL"
        elif "BLOCKED" in statuses:
            result["status"] = "BLOCKED"
        elif "UNSUPPORTED" in statuses:
            result["status"] = "UNSUPPORTED"
        elif all(s == "PASS" for s in statuses):
            result["status"] = "PASS"
        else:
            result["status"] = "FAIL"

    if result["status"] == "PASS":
        result["passed"] = True
        result["reason_code"] = "OK"
    else:
        result["passed"] = False
        # Pick the highest-priority failing reason code matching aggregate status.
        priority = (
            ("SOURCE_CHANGED",),
            ("SECRET_PATTERN",),
            ("CHECK_TIMEOUT",),
        )
        chosen = None
        for group in priority:
            for c in checks:
                if c.get("reason_code") in group:
                    chosen = c["reason_code"]
                    break
            if chosen:
                break
        if chosen is None:
            for c in checks:
                if c.get("status") == result["status"] and c.get("reason_code") not in (None, "OK"):
                    chosen = c["reason_code"]
                    break
        if chosen is None:
            for c in checks:
                if c.get("reason_code") not in (None, "OK"):
                    chosen = c["reason_code"]
                    break
        result["reason_code"] = chosen or (
            result["reason_code"] if result.get("reason_code") not in (None, "OK") else "CHECK_FAILED"
        )

    total = sum(int(c.get("tests_total", 0)) for c in checks)
    passed_tests = sum(int(c.get("tests_passed", 0)) for c in checks)
    failed_tests = sum(int(c.get("tests_failed", 0)) for c in checks)
    result["behavior_verified"] = bool(
        result["status"] == "PASS" and total > 0 and failed_tests == 0 and passed_tests == total
    )

    log_digests: Dict[str, str] = {}
    for c in checks:
        digest = c.get("log_sha256")
        if digest:
            log_digests[c["id"]] = digest
    result["evidence"]["log_digests"] = log_digests
    result["evidence"]["source_sha256"] = result.get("source_sha256")
    result["evidence"]["files_checked"] = len(result.get("checked_files") or [])
    return result


def _early_return(
    result: Dict[str, Any], status: str, reason_code: str, check_id: str = "request", details: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    result["status"] = status
    result["passed"] = False
    result["reason_code"] = reason_code
    result["checks"].append(
        _make_check(check_id, "request", status, reason_code, details=details)
    )
    return _finalize(result)


# ---------------------------------------------------------------------------
# Path, hashing, and bounded inventory helpers
# ---------------------------------------------------------------------------


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _validate_root(root: Any) -> Tuple[Optional[Path], Optional[str]]:
    if not isinstance(root, str) or not root.strip() or "\x00" in root:
        return None, "INVALID_REQUEST"
    if not os.path.isabs(root):
        return None, "INVALID_REQUEST"
    p = Path(root).absolute()
    for ancestor in (p, *p.parents):
        if ancestor.exists() and bridge_runtime.is_reparse(ancestor):
            return None, "PATH_OUTSIDE_ROOT"
    if not p.is_dir():
        return None, "INVALID_REQUEST"
    return p, None


def _resolve_inside(root: Path, rel: str) -> Optional[Path]:
    """Validate relative POSIX path stays inside root with no symlink/reparse hop."""
    try:
        clean = bridge_runtime.relative(rel)
    except ValueError:
        return None
    current = root
    for part in clean.split("/"):
        current = current / part
        if current.exists() and bridge_runtime.is_reparse(current):
            return None
        if current.is_symlink():
            return None
    try:
        resolved_root = root.resolve()
        resolved_target = current.resolve() if current.exists() else (current.parent.resolve() / current.name)
        if not resolved_target.is_relative_to(resolved_root):
            return None
    except OSError:
        return None
    return current


def _build_inventory(root: Path) -> Tuple[Optional[Dict[str, str]], Optional[str]]:
    inventory: Dict[str, str] = {}
    total_bytes = 0
    for base, dirs, files in os.walk(root, followlinks=False):
        base_p = Path(base)
        kept = []
        for d in sorted(dirs):
            if d in catalog.EXCLUDED_DIRS:
                continue
            dp = base_p / d
            if bridge_runtime.is_reparse(dp):
                return None, "PATH_OUTSIDE_ROOT"
            kept.append(d)
        dirs[:] = kept
        for fname in sorted(files):
            fp = base_p / fname
            if bridge_runtime.is_reparse(fp):
                return None, "PATH_OUTSIDE_ROOT"
            try:
                st = fp.lstat()
            except OSError:
                return None, "CHECK_FAILED"
            if not fp.is_file():
                continue
            if st.st_size > MAX_FILE_BYTES:
                return None, "LIMIT_EXCEEDED"
            total_bytes += st.st_size
            if total_bytes > MAX_TOTAL_BYTES or len(inventory) >= MAX_FILES:
                return None, "LIMIT_EXCEEDED"
            rel = fp.relative_to(root).as_posix()
            try:
                bridge_runtime.relative(rel)
            except ValueError:
                return None, "PATH_OUTSIDE_ROOT"
            inventory[rel] = _sha256_file(fp)
    return inventory, None


def _inventory_digest(inventory: Dict[str, str]) -> str:
    payload = json.dumps(inventory, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return _sha256_bytes(payload)


def _copy_inventory(root: Path, inventory: Dict[str, str], dest: Path) -> None:
    for rel in sorted(inventory):
        src = root / rel
        dst = dest / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)


def _checks_sha256() -> str:
    return _sha256_file(Path(__file__).resolve())


def _official_plugin(language: str) -> Dict[str, str]:
    return {
        "id": f"official.{language}.v1",
        "version": VERSION,
        "sha256": _checks_sha256(),
        "kind": "official",
    }


# ---------------------------------------------------------------------------
# Bounded, shell-free subprocess runner with Windows Job Object cleanup
# ---------------------------------------------------------------------------


def _clean_env(target_dir: Optional[Path] = None) -> Dict[str, str]:
    env = dict(os.environ)
    for key in ENV_STRIP:
        env.pop(key, None)
    env.update(
        PYTHONIOENCODING="utf-8",
        PYTHONDONTWRITEBYTECODE="1",
        PYTEST_DISABLE_PLUGIN_AUTOLOAD="1",
        GOPROXY="off",
        GOSUMDB="off",
        GOTOOLCHAIN="local",
        GOWORK="off",
        GOFLAGS="-mod=readonly",
        CARGO_NET_OFFLINE="true",
    )
    if target_dir is not None:
        env["CARGO_TARGET_DIR"] = str(target_dir)
    return env


def _run_bounded(
    argv: List[str],
    cwd: Path,
    timeout: int,
    target_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    started = time.monotonic()
    env = _clean_env(target_dir)
    with tempfile.TemporaryDirectory(prefix="fca-proc-", ignore_cleanup_errors=True) as scratch:
        out_file = Path(scratch) / "stdout"
        err_file = Path(scratch) / "stderr"
        timed_out = False
        output_exceeded = False
        try:
            with out_file.open("wb") as out_fh, err_file.open("wb") as err_fh:
                proc = subprocess.Popen(
                    argv,
                    cwd=str(cwd),
                    env=env,
                    stdin=subprocess.DEVNULL,
                    stdout=out_fh,
                    stderr=err_fh,
                    shell=False,
                    start_new_session=(os.name != "nt"),
                    creationflags=(0x08000000 if os.name == "nt" else 0),
                )
                job = None
                try:
                    if os.name == "nt":
                        try:
                            job = bridge_runtime._job(proc)
                        except ValueError:
                            if proc.poll() is None:
                                raise
                    deadline = time.monotonic() + timeout
                    while proc.poll() is None:
                        if time.monotonic() > deadline:
                            timed_out = True
                            break
                        if out_file.stat().st_size + err_file.stat().st_size > MAX_OUTPUT:
                            output_exceeded = True
                            break
                        time.sleep(0.01)
                finally:
                    if proc.poll() is None:
                        try:
                            proc.kill()
                        except OSError:
                            pass
                    if job is not None:
                        job[0].CloseHandle(job[1])
                    elif os.name != "nt":
                        try:
                            os.killpg(proc.pid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
                    try:
                        proc.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        pass
            if timed_out or output_exceeded:
                time.sleep(0.05)
        except FileNotFoundError:
            return {
                "exit_code": None,
                "stdout": b"",
                "stderr": b"",
                "log_sha256": None,
                "duration_ms": int((time.monotonic() - started) * 1000),
                "timed_out": False,
                "output_exceeded": False,
                "toolchain_missing": True,
            }

        out_bytes = out_file.read_bytes()[:MAX_OUTPUT]
        err_bytes = err_file.read_bytes()[:MAX_OUTPUT]
        if out_file.stat().st_size + err_file.stat().st_size > MAX_OUTPUT:
            output_exceeded = True
        combined = out_bytes + b"\n---STDERR---\n" + err_bytes
        return {
            "exit_code": proc.returncode,
            "stdout": out_bytes,
            "stderr": err_bytes,
            "log_sha256": _sha256_bytes(combined),
            "duration_ms": int((time.monotonic() - started) * 1000),
            "timed_out": timed_out,
            "output_exceeded": output_exceeded,
            "toolchain_missing": False,
        }


# ---------------------------------------------------------------------------
# Secret scanning (never echoes matched secret values)
# ---------------------------------------------------------------------------


def _scan_secrets(root: Path, rel_files: Iterable[str]) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    for rel in sorted(set(rel_files)):
        target = _resolve_inside(root, rel)
        if target is None or not target.is_file():
            continue
        try:
            with target.open("rb") as stream:
                raw = stream.read(SECRET_SCAN_BYTES)
        except OSError:
            continue
        text = raw.decode("utf-8", errors="replace")
        for line_no, line in enumerate(text.splitlines(), start=1):
            for rule_name, pattern in SECRET_RULES:
                if pattern.search(line):
                    findings.append({"file": rel, "line": line_no, "rule": rule_name})
    return findings


def _append_secret_check(root: Path, rel_files: Iterable[str], result: Dict[str, Any]) -> None:
    started = time.monotonic()
    findings = _scan_secrets(root, rel_files)
    duration_ms = int((time.monotonic() - started) * 1000)
    if findings:
        result["checks"].append(
            _make_check(
                "security.secret_scan",
                "security",
                "FAIL",
                "SECRET_PATTERN",
                duration_ms=duration_ms,
                details={
                    "finding_count": len(findings),
                    "findings": findings[:50],
                    "redacted": True,
                },
            )
        )
    else:
        result["checks"].append(
            _make_check(
                "security.secret_scan",
                "security",
                "PASS",
                "OK",
                duration_ms=duration_ms,
                details={"finding_count": 0, "files_scanned": len(list(set(rel_files)))},
            )
        )


# ---------------------------------------------------------------------------
# Report parsers (JUnit XML, Go test JSON, Rust test output)
# ---------------------------------------------------------------------------


def _parse_junit_xml(path: Path) -> Tuple[Optional[int], int, int, int]:
    """Return (total, passed, failed, skipped) or (None, 0, 0, 0) on parse error."""
    try:
        tree = ET.parse(path)
    except Exception:
        return None, 0, 0, 0
    total = passed = failed = skipped = 0
    for case in tree.getroot().iter("testcase"):
        total += 1
        tags = {child.tag.lower() for child in case}
        if "failure" in tags or "error" in tags:
            failed += 1
        elif "skipped" in tags:
            skipped += 1
        else:
            passed += 1
    return total, passed, failed, skipped


def _parse_go_json(raw: bytes) -> Tuple[int, int, int]:
    total = passed = failed = 0
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line.decode("utf-8", errors="replace"))
        except ValueError:
            continue
        if isinstance(obj, dict) and obj.get("Test") and obj.get("Action") in ("pass", "fail"):
            total += 1
            if obj["Action"] == "pass":
                passed += 1
            else:
                failed += 1
    return total, passed, failed


def _parse_rust_tests(raw: bytes) -> Tuple[int, int, int]:
    total = passed = failed = 0
    text = raw.decode("utf-8", errors="replace")
    for match in _RUST_TEST_RE.finditer(text):
        p = int(match.group(1))
        f = int(match.group(2))
        passed += p
        failed += f
        total += p + f
    return total, passed, failed


# ---------------------------------------------------------------------------
# Strict JSON, YAML, and SQLite EXPLAIN helpers
# ---------------------------------------------------------------------------


def _strict_json_loads(raw_text: str) -> Any:
    def _unique(pairs):
        obj = {}
        for k, v in pairs:
            if k in obj:
                raise ValueError("duplicate JSON key: " + str(k))
            obj[k] = v
        return obj

    def _reject_const(token):
        raise ValueError("non-finite JSON constant: " + str(token))

    return json.loads(raw_text, object_pairs_hook=_unique, parse_constant=_reject_const)


def _split_sql_statements(sql_text: str) -> List[str]:
    """Split SQL into statements respecting quotes and -- / /* */ comments."""
    statements: List[str] = []
    buf: List[str] = []
    i = 0
    n = len(sql_text)
    in_single = False
    in_double = False
    in_line_comment = False
    in_block_comment = False
    while i < n:
        ch = sql_text[i]
        nxt = sql_text[i + 1] if i + 1 < n else ""
        if in_line_comment:
            if ch == "\n":
                in_line_comment = False
                buf.append(ch)
            i += 1
            continue
        if in_block_comment:
            if ch == "*" and nxt == "/":
                in_block_comment = False
                i += 2
            else:
                i += 1
            continue
        if in_single:
            buf.append(ch)
            if ch == "'":
                if nxt == "'":
                    buf.append(nxt)
                    i += 2
                    continue
                in_single = False
            i += 1
            continue
        if in_double:
            buf.append(ch)
            if ch == '"':
                if nxt == '"':
                    buf.append(nxt)
                    i += 2
                    continue
                in_double = False
            i += 1
            continue
        if ch == "-" and nxt == "-":
            in_line_comment = True
            i += 2
            continue
        if ch == "/" and nxt == "*":
            in_block_comment = True
            i += 2
            continue
        if ch == "'":
            in_single = True
            buf.append(ch)
            i += 1
            continue
        if ch == '"':
            in_double = True
            buf.append(ch)
            i += 1
            continue
        if ch == ";":
            stmt = "".join(buf).strip()
            if stmt:
                statements.append(stmt)
            buf = []
            i += 1
            continue
        buf.append(ch)
        i += 1
    if in_single or in_double or in_block_comment:
        raise ValueError("unterminated SQL string or comment")
    tail = "".join(buf).strip()
    if tail:
        statements.append(tail)
    return statements


# ---------------------------------------------------------------------------
# Official language checkers
# ---------------------------------------------------------------------------


def _select_targets(
    inventory: Dict[str, str], extensions: Tuple[str, ...], requested_files: Optional[List[str]]
) -> List[str]:
    if requested_files is not None:
        return [f for f in requested_files if f.lower().endswith(extensions)]
    return sorted(rel for rel in inventory if rel.lower().endswith(extensions))


def _check_javascript(
    root: Path,
    inventory: Dict[str, str],
    requested_files: Optional[List[str]],
    timeout: int,
    result: Dict[str, Any],
) -> List[str]:
    targets = _select_targets(inventory, (".js", ".cjs", ".mjs", ".jsx"), requested_files)
    jsx = [f for f in targets if f.lower().endswith(".jsx")]
    if jsx:
        result["checks"].append(
            _make_check(
                "javascript.jsx",
                "syntax",
                "UNSUPPORTED",
                "UNSUPPORTED_CHECK",
                details={"message": "JSX requires a project compiler or custom plugin", "files": jsx[:20]},
            )
        )
        return targets
    if not targets:
        result["checks"].append(
            _make_check(
                "javascript.targets",
                "syntax",
                "FAIL",
                "CHECK_FAILED",
                details={"message": "no javascript target files found"},
            )
        )
        return []
    node = shutil.which("node")
    if not node:
        result["checks"].append(
            _make_check(
                "javascript.toolchain",
                "syntax",
                "BLOCKED",
                "TOOLCHAIN_MISSING",
                details={"missing_executable": "node"},
            )
        )
        return targets
    ver = _run_bounded([node, "--version"], root, min(timeout, 15))
    if ver["exit_code"] == 0:
        result["toolchain"]["node"] = ver["stdout"].decode("utf-8", errors="replace").strip()

    with tempfile.TemporaryDirectory(prefix="fca-check-") as scratch:
        work = Path(scratch) / "work"
        work.mkdir()
        _copy_inventory(root, inventory, work)
        for rel in targets:
            run = _run_bounded([node, "--check", str(work / rel)], work, timeout)
            if run["timed_out"]:
                status, rc = "FAIL", "CHECK_TIMEOUT"
            elif run["output_exceeded"]:
                status, rc = "FAIL", "LIMIT_EXCEEDED"
            elif run["toolchain_missing"]:
                status, rc = "BLOCKED", "TOOLCHAIN_MISSING"
            elif run["exit_code"] == 0:
                status, rc = "PASS", "OK"
            else:
                status, rc = "FAIL", "CHECK_FAILED"
            result["checks"].append(
                _make_check(
                    f"javascript.syntax:{rel}",
                    "syntax",
                    status,
                    rc,
                    command=["node", "--check", rel],
                    exit_code=run["exit_code"],
                    duration_ms=run["duration_ms"],
                    log_sha256=run["log_sha256"],
                    details={"file": rel},
                )
            )
    _add_limitation(result, "JavaScript official check verifies syntax via node --check only; no behavior tests executed")
    return targets


def _resolve_tsc(root: Path, options: Dict[str, Any]) -> Optional[List[str]]:
    node = shutil.which("node")
    explicit = options.get("typescript_compiler")
    if explicit is not None:
        if not isinstance(explicit, str) or not explicit.strip():
            return None
        cand = Path(explicit) if os.path.isabs(explicit) else _resolve_inside(root, explicit)
        if cand is None or not cand.is_file() or bridge_runtime.is_reparse(cand):
            return None
        if not node:
            return None
        return [node, str(cand)]
    local_tsc = root / "node_modules" / "typescript" / "bin" / "tsc"
    if local_tsc.is_file() and not bridge_runtime.is_reparse(local_tsc) and node:
        return [node, str(local_tsc)]
    located = shutil.which("tsc")
    if not located:
        return None
    loc_p = Path(located)
    if loc_p.suffix.lower() in (".cmd", ".bat", ".ps1"):
        sibling = loc_p.parent / "node_modules" / "typescript" / "bin" / "tsc"
        if sibling.is_file() and node:
            return [node, str(sibling)]
        return None
    return [str(loc_p)]


def _check_typescript(
    root: Path,
    inventory: Dict[str, str],
    requested_files: Optional[List[str]],
    timeout: int,
    options: Dict[str, Any],
    result: Dict[str, Any],
) -> List[str]:
    targets = _select_targets(inventory, (".ts", ".tsx"), requested_files)
    if not targets:
        result["checks"].append(
            _make_check(
                "typescript.targets",
                "type",
                "FAIL",
                "CHECK_FAILED",
                details={"message": "no typescript target files found"},
            )
        )
        return []
    tsc = _resolve_tsc(root, options)
    if not tsc:
        result["checks"].append(
            _make_check(
                "typescript.toolchain",
                "type",
                "BLOCKED",
                "TOOLCHAIN_MISSING",
                details={"missing_executable": "tsc"},
            )
        )
        return targets
    ver = _run_bounded(tsc + ["--version"], root, min(timeout, 15))
    if ver["exit_code"] == 0:
        result["toolchain"]["tsc"] = ver["stdout"].decode("utf-8", errors="replace").strip()

    with tempfile.TemporaryDirectory(prefix="fca-check-") as scratch:
        work = Path(scratch) / "work"
        work.mkdir()
        _copy_inventory(root, inventory, work)
        if "tsconfig.json" in inventory:
            argv = tsc + ["--project", str(work / "tsconfig.json"), "--noEmit", "--incremental", "false"]
            display_cmd = ["tsc", "--project", "tsconfig.json", "--noEmit", "--incremental", "false"]
        else:
            argv = tsc + ["--noEmit", "--incremental", "false"] + [str(work / t) for t in targets]
            display_cmd = ["tsc", "--noEmit", "--incremental", "false", *targets]
        run = _run_bounded(argv, work, timeout)
        if run["timed_out"]:
            status, rc = "FAIL", "CHECK_TIMEOUT"
        elif run["output_exceeded"]:
            status, rc = "FAIL", "LIMIT_EXCEEDED"
        elif run["toolchain_missing"]:
            status, rc = "BLOCKED", "TOOLCHAIN_MISSING"
        elif run["exit_code"] == 0:
            status, rc = "PASS", "OK"
        else:
            status, rc = "FAIL", "CHECK_FAILED"
        result["checks"].append(
            _make_check(
                "typescript.typecheck",
                "type",
                status,
                rc,
                command=display_cmd,
                exit_code=run["exit_code"],
                duration_ms=run["duration_ms"],
                log_sha256=run["log_sha256"],
                details={"files": len(targets), "used_tsconfig": "tsconfig.json" in inventory},
            )
        )
    _add_limitation(result, "TypeScript official check verifies types via tsc --noEmit only; no behavior tests executed")
    return targets


def _check_go(
    root: Path,
    inventory: Dict[str, str],
    requested_files: Optional[List[str]],
    timeout: int,
    options: Dict[str, Any],
    result: Dict[str, Any],
) -> List[str]:
    targets = _select_targets(inventory, (".go",), requested_files)
    go = shutil.which("go")
    if not go:
        result["checks"].append(
            _make_check(
                "go.toolchain",
                "type",
                "BLOCKED",
                "TOOLCHAIN_MISSING",
                details={"missing_executable": "go"},
            )
        )
        return targets
    if "go.mod" not in inventory:
        result["checks"].append(
            _make_check(
                "go.dependencies",
                "type",
                "BLOCKED",
                "DEPENDENCY_MISSING",
                details={"missing": "go.mod"},
            )
        )
        return targets
    ver = _run_bounded([go, "version"], root, min(timeout, 15))
    if ver["exit_code"] == 0:
        result["toolchain"]["go"] = ver["stdout"].decode("utf-8", errors="replace").strip()

    with tempfile.TemporaryDirectory(prefix="fca-check-") as scratch:
        work = Path(scratch) / "work"
        work.mkdir()
        _copy_inventory(root, inventory, work)
        vet = _run_bounded([go, "vet", "./..."], work, timeout)
        if vet["timed_out"]:
            status, rc = "FAIL", "CHECK_TIMEOUT"
        elif vet["output_exceeded"]:
            status, rc = "FAIL", "LIMIT_EXCEEDED"
        elif vet["exit_code"] == 0:
            status, rc = "PASS", "OK"
        else:
            status, rc = "FAIL", "CHECK_FAILED"
        result["checks"].append(
            _make_check(
                "go.vet",
                "type",
                status,
                rc,
                command=["go", "vet", "./..."],
                exit_code=vet["exit_code"],
                duration_ms=vet["duration_ms"],
                log_sha256=vet["log_sha256"],
            )
        )
        if options.get("run_tests", True):
            test = _run_bounded([go, "test", "-json", "./..."], work, timeout)
            total, passed, failed = _parse_go_json(test["stdout"])
            if test["timed_out"]:
                t_status, t_rc = "FAIL", "CHECK_TIMEOUT"
            elif test["output_exceeded"]:
                t_status, t_rc = "FAIL", "LIMIT_EXCEEDED"
            elif test["exit_code"] == 0:
                t_status, t_rc = "PASS", "OK"
            else:
                t_status, t_rc = "FAIL", "CHECK_FAILED"
            result["checks"].append(
                _make_check(
                    "go.test",
                    "tests",
                    t_status,
                    t_rc,
                    command=["go", "test", "-json", "./..."],
                    exit_code=test["exit_code"],
                    duration_ms=test["duration_ms"],
                    tests_total=total,
                    tests_passed=passed,
                    tests_failed=failed,
                    log_sha256=test["log_sha256"],
                )
            )
            if total == 0:
                _add_limitation(result, "Go tests executed 0 test cases; behavior not verified")
    return targets


def _check_rust(
    root: Path,
    inventory: Dict[str, str],
    requested_files: Optional[List[str]],
    timeout: int,
    options: Dict[str, Any],
    result: Dict[str, Any],
) -> List[str]:
    targets = _select_targets(inventory, (".rs",), requested_files)
    cargo = shutil.which("cargo")
    if not cargo:
        result["checks"].append(
            _make_check(
                "rust.toolchain",
                "type",
                "BLOCKED",
                "TOOLCHAIN_MISSING",
                details={"missing_executable": "cargo"},
            )
        )
        return targets
    missing = [f for f in ("Cargo.toml", "Cargo.lock") if f not in inventory]
    if missing:
        result["checks"].append(
            _make_check(
                "rust.dependencies",
                "type",
                "BLOCKED",
                "DEPENDENCY_MISSING",
                details={"missing": missing},
            )
        )
        return targets
    ver = _run_bounded([cargo, "--version"], root, min(timeout, 15))
    if ver["exit_code"] == 0:
        result["toolchain"]["cargo"] = ver["stdout"].decode("utf-8", errors="replace").strip()

    with tempfile.TemporaryDirectory(prefix="fca-check-") as scratch:
        work = Path(scratch) / "work"
        work.mkdir()
        target_dir = Path(scratch) / "target"
        _copy_inventory(root, inventory, work)
        chk = _run_bounded(
            [cargo, "check", "--offline", "--locked"], work, timeout, target_dir=target_dir
        )
        if chk["timed_out"]:
            status, rc = "FAIL", "CHECK_TIMEOUT"
        elif chk["output_exceeded"]:
            status, rc = "FAIL", "LIMIT_EXCEEDED"
        elif chk["exit_code"] == 0:
            status, rc = "PASS", "OK"
        else:
            status, rc = "FAIL", "CHECK_FAILED"
        result["checks"].append(
            _make_check(
                "rust.check",
                "type",
                status,
                rc,
                command=["cargo", "check", "--offline", "--locked"],
                exit_code=chk["exit_code"],
                duration_ms=chk["duration_ms"],
                log_sha256=chk["log_sha256"],
            )
        )
        if options.get("run_tests", True):
            tst = _run_bounded(
                [cargo, "test", "--offline", "--locked"], work, timeout, target_dir=target_dir
            )
            total, passed, failed = _parse_rust_tests(tst["stdout"] + b"\n" + tst["stderr"])
            if tst["timed_out"]:
                t_status, t_rc = "FAIL", "CHECK_TIMEOUT"
            elif tst["output_exceeded"]:
                t_status, t_rc = "FAIL", "LIMIT_EXCEEDED"
            elif tst["exit_code"] == 0:
                t_status, t_rc = "PASS", "OK"
            else:
                t_status, t_rc = "FAIL", "CHECK_FAILED"
            result["checks"].append(
                _make_check(
                    "rust.test",
                    "tests",
                    t_status,
                    t_rc,
                    command=["cargo", "test", "--offline", "--locked"],
                    exit_code=tst["exit_code"],
                    duration_ms=tst["duration_ms"],
                    tests_total=total,
                    tests_passed=passed,
                    tests_failed=failed,
                    log_sha256=tst["log_sha256"],
                )
            )
            if total == 0:
                _add_limitation(result, "Rust tests executed 0 test cases; behavior not verified")
    return targets


def _is_python_test(rel: str) -> bool:
    base = rel.rsplit("/", 1)[-1]
    return (
        (base.startswith("test_") and base.endswith(".py"))
        or base.endswith("_test.py")
        or (rel.endswith(".py") and (rel.startswith("tests/") or "/tests/" in rel))
    )


def _check_python(
    root: Path,
    inventory: Dict[str, str],
    requested_files: Optional[List[str]],
    timeout: int,
    options: Dict[str, Any],
    result: Dict[str, Any],
) -> List[str]:
    targets = _select_targets(inventory, (".py",), requested_files)
    result["toolchain"]["python"] = sys.version.split()[0]
    if not targets:
        result["checks"].append(
            _make_check(
                "python.targets",
                "syntax",
                "FAIL",
                "CHECK_FAILED",
                details={"message": "no python target files found"},
            )
        )
        return []
    started = time.monotonic()
    failures = []
    for rel in targets:
        fp = _resolve_inside(root, rel)
        if fp is None:
            failures.append({"file": rel, "error": "PATH_OUTSIDE_ROOT"})
            continue
        try:
            ast.parse(fp.read_bytes(), filename=rel)
        except SyntaxError as exc:
            failures.append({"file": rel, "line": exc.lineno, "error": exc.msg})
        except Exception as exc:
            failures.append({"file": rel, "error": str(exc)})
    duration_ms = int((time.monotonic() - started) * 1000)
    result["checks"].append(
        _make_check(
            "python.syntax",
            "syntax",
            "FAIL" if failures else "PASS",
            "CHECK_FAILED" if failures else "OK",
            duration_ms=duration_ms,
            details={"files_checked": len(targets), "failures": failures[:20]},
        )
    )
    test_files = [rel for rel in targets if _is_python_test(rel)]
    if options.get("run_tests", True) and test_files:
        with tempfile.TemporaryDirectory(prefix="fca-check-") as scratch:
            work = Path(scratch) / "work"
            work.mkdir()
            _copy_inventory(root, inventory, work)
            junit_xml = Path(scratch) / "junit.xml"
            argv = [
                sys.executable,
                "-B",
                "-m",
                "pytest",
                "-q",
                f"--junitxml={junit_xml}",
                *test_files,
            ]
            run = _run_bounded(argv, work, timeout)
            total, passed, failed, skipped = (
                _parse_junit_xml(junit_xml) if junit_xml.is_file() else (None, 0, 0, 0)
            )
            if run["timed_out"]:
                t_status, t_rc = "FAIL", "CHECK_TIMEOUT"
            elif run["output_exceeded"]:
                t_status, t_rc = "FAIL", "LIMIT_EXCEEDED"
            elif total is None or total == 0:
                t_status, t_rc = "FAIL", "CHECK_FAILED"
            elif run["exit_code"] == 0 and failed == 0 and skipped == 0:
                t_status, t_rc = "PASS", "OK"
            else:
                t_status, t_rc = "FAIL", "CHECK_FAILED"
            result["checks"].append(
                _make_check(
                    "python.pytest",
                    "tests",
                    t_status,
                    t_rc,
                    command=["python", "-B", "-m", "pytest", "-q", *test_files],
                    exit_code=run["exit_code"],
                    duration_ms=run["duration_ms"],
                    tests_total=total or 0,
                    tests_passed=passed,
                    tests_failed=failed + skipped,
                    log_sha256=run["log_sha256"],
                    details={"skipped": skipped},
                )
            )
    else:
        _add_limitation(result, "Python quality check ran syntax only; full certification requires factory_a_job_submit")
    return targets


def _check_sql(
    root: Path,
    inventory: Dict[str, str],
    requested_files: Optional[List[str]],
    options: Dict[str, Any],
    result: Dict[str, Any],
) -> List[str]:
    targets = _select_targets(inventory, (".sql",), requested_files)
    dialect = options.get("dialect")
    if dialect != "sqlite":
        result["checks"].append(
            _make_check(
                "sql.dialect",
                "syntax",
                "UNSUPPORTED",
                "UNSUPPORTED_CHECK",
                details={
                    "dialect": dialect,
                    "message": "explicit dialect='sqlite' required for official SQL check; other dialects require a custom plugin",
                },
            )
        )
        return targets
    if not targets:
        result["checks"].append(
            _make_check(
                "sql.targets",
                "syntax",
                "FAIL",
                "CHECK_FAILED",
                details={"message": "no .sql target files found"},
            )
        )
        return []
    result["toolchain"]["sqlite3"] = sqlite3.sqlite_version
    started = time.monotonic()
    failures = []
    stmt_count = 0
    for rel in targets:
        fp = _resolve_inside(root, rel)
        if fp is None:
            failures.append({"file": rel, "error": "PATH_OUTSIDE_ROOT"})
            continue
        try:
            text = fp.read_text(encoding="utf-8", errors="strict")
            stmts = _split_sql_statements(text)
        except Exception as exc:
            failures.append({"file": rel, "error": str(exc)})
            continue
        if not stmts:
            failures.append({"file": rel, "error": "empty SQL file"})
            continue
        conn = sqlite3.connect(":memory:")
        try:
            for idx, stmt in enumerate(stmts, start=1):
                stmt_count += 1
                try:
                    conn.execute("EXPLAIN " + stmt).fetchall()
                except sqlite3.Error as exc:
                    failures.append({"file": rel, "statement": idx, "error": str(exc)})
        finally:
            conn.close()
    duration_ms = int((time.monotonic() - started) * 1000)
    result["checks"].append(
        _make_check(
            "sql.sqlite_explain",
            "syntax",
            "FAIL" if failures else "PASS",
            "CHECK_FAILED" if failures else "OK",
            duration_ms=duration_ms,
            details={
                "dialect": "sqlite",
                "files_checked": len(targets),
                "statements_checked": stmt_count,
                "failures": failures[:20],
            },
        )
    )
    _add_limitation(result, "SQL official check validates SQLite syntax via EXPLAIN in empty :memory: DB only")
    return targets


def _load_json_schema(root: Path, schema_path: Any) -> Tuple[Optional[dict], Optional[str], Optional[str]]:
    if not isinstance(schema_path, str) or not schema_path.strip():
        return None, "INVALID_REQUEST", "schema_path must be a nonempty relative path"
    target = _resolve_inside(root, schema_path)
    if target is None:
        return None, "PATH_OUTSIDE_ROOT", "schema_path outside root or symlink"
    if not target.is_file():
        return None, "CHECK_FAILED", "schema_path file not found"
    try:
        schema = _strict_json_loads(target.read_text(encoding="utf-8", errors="strict"))
        if not isinstance(schema, dict):
            return None, "CHECK_FAILED", "JSON schema root must be an object"
        return schema, None, None
    except Exception as exc:
        return None, "CHECK_FAILED", "invalid JSON schema: " + str(exc)


def _check_json_or_yaml(
    root: Path,
    inventory: Dict[str, str],
    requested_files: Optional[List[str]],
    language: str,
    options: Dict[str, Any],
    result: Dict[str, Any],
) -> List[str]:
    exts = (".json",) if language == "json" else (".yaml", ".yml")
    targets = _select_targets(inventory, exts, requested_files)
    schema_path = options.get("schema_path")
    schema = None
    if schema_path is not None:
        schema, err_code, err_msg = _load_json_schema(root, schema_path)
        if err_code is not None:
            status = "BLOCKED" if err_code == "PATH_OUTSIDE_ROOT" else "FAIL"
            result["checks"].append(
                _make_check(
                    f"{language}.schema_load",
                    "schema",
                    status,
                    err_code,
                    details={"message": err_msg},
                )
            )
            return targets
        if requested_files is None and language == "json":
            norm_schema = bridge_runtime.relative(schema_path)
            targets = [t for t in targets if t != norm_schema]

    if not targets:
        result["checks"].append(
            _make_check(
                f"{language}.targets",
                "syntax",
                "FAIL",
                "CHECK_FAILED",
                details={"message": f"no {language} target files found"},
            )
        )
        return []

    started = time.monotonic()
    parse_failures = []
    parsed_docs: List[Tuple[str, List[Any]]] = []
    for rel in targets:
        fp = _resolve_inside(root, rel)
        if fp is None:
            parse_failures.append({"file": rel, "error": "PATH_OUTSIDE_ROOT"})
            continue
        try:
            text = fp.read_text(encoding="utf-8", errors="strict")
            if language == "json":
                parsed_docs.append((rel, [_strict_json_loads(text)]))
            else:
                docs = list(yaml.safe_load_all(text))
                parsed_docs.append((rel, docs))
        except Exception as exc:
            parse_failures.append({"file": rel, "error": str(exc)})
    parse_ms = int((time.monotonic() - started) * 1000)

    syntax_scope = (
        f"{language.upper()}_SYNTAX_ONLY" if schema is None else "syntax"
    )
    result["checks"].append(
        _make_check(
            f"{language}.syntax",
            syntax_scope,
            "FAIL" if parse_failures else "PASS",
            "CHECK_FAILED" if parse_failures else "OK",
            duration_ms=parse_ms,
            details={"files_checked": len(targets), "failures": parse_failures[:20]},
        )
    )

    if schema is not None:
        if jsonschema is None:
            result["checks"].append(
                _make_check(
                    f"{language}.schema",
                    "schema",
                    "BLOCKED",
                    "TOOLCHAIN_MISSING",
                    details={"missing_python_package": "jsonschema"},
                )
            )
            return targets
        s_start = time.monotonic()
        schema_failures = []
        for rel, docs in parsed_docs:
            for idx, doc in enumerate(docs):
                try:
                    jsonschema.validate(instance=doc, schema=schema)
                except jsonschema.ValidationError as exc:
                    schema_failures.append(
                        {"file": rel, "document": idx, "error": exc.message}
                    )
                except jsonschema.SchemaError as exc:
                    schema_failures.append(
                        {"file": rel, "document": idx, "error": "invalid schema: " + exc.message}
                    )
        result["checks"].append(
            _make_check(
                f"{language}.schema",
                "schema",
                "FAIL" if schema_failures else "PASS",
                "CHECK_FAILED" if schema_failures else "OK",
                duration_ms=int((time.monotonic() - s_start) * 1000),
                details={
                    "schema_path": schema_path,
                    "files_validated": len(parsed_docs),
                    "failures": schema_failures[:20],
                },
            )
        )
    else:
        _add_limitation(
            result,
            f"{language.upper()} check ran syntax-only ({syntax_scope}); no JSON Schema declared",
        )
    return targets


# ---------------------------------------------------------------------------
# Custom declarative plugin runner
# ---------------------------------------------------------------------------


def _run_custom_plugin(
    root: Path,
    inventory: Dict[str, str],
    language: str,
    plugin_path: Any,
    req_timeout: int,
    result: Dict[str, Any],
) -> List[str]:
    try:
        manifest, manifest_sha = catalog.load_custom_plugin(str(root), plugin_path)
    except ValueError as exc:
        msg = str(exc)
        if msg.startswith("PATH_OUTSIDE_ROOT"):
            result["checks"].append(_make_check("plugin.load", "request", "BLOCKED", "PATH_OUTSIDE_ROOT", details={"error": msg}))
        elif msg.startswith("LIMIT_EXCEEDED"):
            result["checks"].append(_make_check("plugin.load", "request", "BLOCKED", "LIMIT_EXCEEDED", details={"error": msg}))
        else:
            result["checks"].append(_make_check("plugin.load", "request", "FAIL", "INVALID_PLUGIN", details={"error": msg}))
        return []

    result["plugin"] = {
        "id": manifest["id"],
        "version": manifest["version"],
        "sha256": manifest_sha,
        "kind": "custom",
    }
    if language not in manifest["languages"]:
        result["checks"].append(
            _make_check(
                "plugin.language",
                "request",
                "UNSUPPORTED",
                "UNSUPPORTED_CHECK",
                details={"language": language, "supported": manifest["languages"]},
            )
        )
        return []

    with tempfile.TemporaryDirectory(prefix="fca-custom-") as scratch:
        work = Path(scratch) / "work"
        work.mkdir()
        _copy_inventory(root, inventory, work)
        for item in manifest["checks"]:
            exe_name = item["argv"][0]
            exe_path = shutil.which(exe_name)
            if not exe_path:
                result["checks"].append(
                    _make_check(
                        item["id"],
                        item["scope"],
                        "BLOCKED",
                        "TOOLCHAIN_MISSING",
                        command=item["argv"],
                        details={"missing_executable": exe_name},
                    )
                )
                continue
            resolved_argv = [exe_path] + [
                arg.replace("{workspace}", str(work)) for arg in item["argv"][1:]
            ]
            eff_timeout = min(item["timeout"], manifest["timeout"], req_timeout)
            run = _run_bounded(resolved_argv, work, eff_timeout, target_dir=Path(scratch) / "target")

            tests_total = tests_passed = tests_failed = 0
            extra: Dict[str, Any] = {}
            if run["timed_out"]:
                status, rc = "FAIL", "CHECK_TIMEOUT"
            elif run["output_exceeded"]:
                status, rc = "FAIL", "LIMIT_EXCEEDED"
            elif run["toolchain_missing"]:
                status, rc = "BLOCKED", "TOOLCHAIN_MISSING"
            elif run["exit_code"] != 0:
                status, rc = "FAIL", "CHECK_FAILED"
            else:
                status, rc = "PASS", "OK"

            if item["scope"] == "tests" and status == "PASS":
                report_file = _resolve_inside(work, item["report_path"])
                if report_file is None or not report_file.is_file():
                    status, rc = "FAIL", "CHECK_FAILED"
                    extra["error"] = "declared test report missing"
                elif item["report_format"] == "junit":
                    total, passed, failed, skipped = _parse_junit_xml(report_file)
                    if total is None or total == 0:
                        status, rc = "FAIL", "CHECK_FAILED"
                        extra["error"] = "no tests recorded in junit report"
                    else:
                        tests_total, tests_passed, tests_failed = total, passed, failed + skipped
                        extra["skipped"] = skipped
                        if tests_failed > 0:
                            status, rc = "FAIL", "CHECK_FAILED"
                elif item["report_format"] == "go-json":
                    total, passed, failed = _parse_go_json(report_file.read_bytes())
                    if total == 0:
                        status, rc = "FAIL", "CHECK_FAILED"
                        extra["error"] = "no tests recorded in go-json report"
                    else:
                        tests_total, tests_passed, tests_failed = total, passed, failed
                        if failed > 0:
                            status, rc = "FAIL", "CHECK_FAILED"

            result["checks"].append(
                _make_check(
                    item["id"],
                    item["scope"],
                    status,
                    rc,
                    command=item["argv"],
                    exit_code=run["exit_code"],
                    duration_ms=run["duration_ms"],
                    tests_total=tests_total,
                    tests_passed=tests_passed,
                    tests_failed=tests_failed,
                    log_sha256=run["log_sha256"],
                    details=extra,
                )
            )
    return sorted(inventory.keys())


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------


def check(root: str, language: str, options: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Run bounded, fail-closed multi-language quality checks on `root`."""
    raw_lang = language if isinstance(language, str) else ""
    norm_lang = LANGUAGE_ALIASES.get(raw_lang.strip().lower(), raw_lang.strip().lower())
    result = _empty_result(norm_lang)

    if not norm_lang:
        return _early_return(result, "FAIL", "INVALID_REQUEST", details={"error": "language required"})

    root_path, root_err = _validate_root(root)
    if root_err is not None or root_path is None:
        return _early_return(result, "BLOCKED", root_err or "INVALID_REQUEST", details={"error": "invalid root"})
    result["workspace"] = str(root_path)

    if options is None:
        opts: Dict[str, Any] = {}
    elif isinstance(options, dict):
        unknown = set(options.keys()) - ALLOWED_OPTIONS
        if unknown:
            return _early_return(
                result,
                "FAIL",
                "INVALID_REQUEST",
                details={"unknown_options": sorted(unknown)},
            )
        opts = dict(options)
    else:
        return _early_return(result, "FAIL", "INVALID_REQUEST", details={"error": "options must be object"})

    timeout = opts.get("timeout", DEFAULT_TIMEOUT)
    if not isinstance(timeout, int) or isinstance(timeout, bool) or not (MIN_TIMEOUT <= timeout <= MAX_TIMEOUT):
        return _early_return(result, "FAIL", "INVALID_REQUEST", details={"error": "timeout must be int 1..120"})

    requested_files: Optional[List[str]] = None
    if "files" in opts:
        raw_files = opts["files"]
        if not isinstance(raw_files, list) or not raw_files:
            return _early_return(result, "FAIL", "INVALID_REQUEST", details={"error": "files must be nonempty list"})
        requested_files = []
        for entry in raw_files:
            if not isinstance(entry, str):
                return _early_return(result, "FAIL", "INVALID_REQUEST", details={"error": "files entries must be strings"})
            resolved = _resolve_inside(root_path, entry)
            if resolved is None:
                return _early_return(result, "BLOCKED", "PATH_OUTSIDE_ROOT", details={"file": entry})
            requested_files.append(bridge_runtime.relative(entry))

    before_inventory, inv_err = _build_inventory(root_path)
    if inv_err is not None or before_inventory is None:
        status = "BLOCKED" if inv_err in ("PATH_OUTSIDE_ROOT", "LIMIT_EXCEEDED") else "FAIL"
        return _early_return(result, status, inv_err or "CHECK_FAILED", check_id="inventory")
    result["source_sha256"] = _inventory_digest(before_inventory)

    if requested_files is not None:
        missing_req = [f for f in requested_files if f not in before_inventory]
        if missing_req:
            return _early_return(
                result,
                "FAIL",
                "CHECK_FAILED",
                details={"missing_files": missing_req[:20]},
            )

    if "custom_plugin" in opts:
        checked_files = _run_custom_plugin(
            root_path, before_inventory, norm_lang, opts["custom_plugin"], timeout, result
        )
    else:
        if norm_lang not in SUPPORTED_LANGUAGES:
            return _early_return(
                result,
                "UNSUPPORTED",
                "UNSUPPORTED_CHECK",
                details={"language": norm_lang, "supported": sorted(SUPPORTED_LANGUAGES)},
            )
        result["plugin"] = _official_plugin(norm_lang)
        if norm_lang == "javascript":
            checked_files = _check_javascript(root_path, before_inventory, requested_files, timeout, result)
        elif norm_lang == "typescript":
            checked_files = _check_typescript(root_path, before_inventory, requested_files, timeout, opts, result)
        elif norm_lang == "go":
            checked_files = _check_go(root_path, before_inventory, requested_files, timeout, opts, result)
        elif norm_lang == "rust":
            checked_files = _check_rust(root_path, before_inventory, requested_files, timeout, opts, result)
        elif norm_lang == "python":
            checked_files = _check_python(root_path, before_inventory, requested_files, timeout, opts, result)
        elif norm_lang == "sql":
            checked_files = _check_sql(root_path, before_inventory, requested_files, opts, result)
        else:
            checked_files = _check_json_or_yaml(root_path, before_inventory, requested_files, norm_lang, opts, result)

    result["checked_files"] = sorted(set(checked_files))

    # Bounded secret-pattern scan always runs when there are checked files (or inventory).
    scan_targets = result["checked_files"] if result["checked_files"] else sorted(before_inventory.keys())
    if scan_targets:
        _append_secret_check(root_path, scan_targets, result)

    # Verify caller workspace was never mutated during checks.
    after_inventory, after_err = _build_inventory(root_path)
    if after_err is not None or after_inventory != before_inventory:
        result["checks"].append(
            _make_check(
                "integrity.source_drift",
                "integrity",
                "FAIL",
                "SOURCE_CHANGED",
                details={"error": after_err or "workspace files changed during quality check"},
            )
        )

    return _finalize(result)

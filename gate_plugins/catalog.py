"""Factory-A language gate catalog (M1).

Read-only, bounded filesystem discovery plus declarative plugin manifest
validation. This module never opens or executes discovered scripts, never
invokes toolchains, and never performs network I/O.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sys

SCHEMA_VERSION = 1

MAX_DEPTH = 8
MAX_FILES = 10000

EXCLUDED_DIRS = frozenset({
    "node_modules",
    ".git",
    ".factory-a",
    "__pycache__",
    ".pytest_cache",
    "target",
    "dist",
    "build",
    ".venv",
    "venv",
})

LANGUAGES = (
    "python",
    "javascript",
    "typescript",
    "go",
    "rust",
    "sql",
    "json",
    "yaml",
)

MARKERS = {
    "pyproject.toml": "python",
    "requirements.txt": "python",
    "package.json": "javascript",
    "tsconfig.json": "typescript",
    "go.mod": "go",
    "Cargo.toml": "rust",
}

EXTENSIONS = {
    ".py": "python",
    ".js": "javascript",
    ".cjs": "javascript",
    ".mjs": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".go": "go",
    ".rs": "rust",
    ".sql": "sql",
    ".json": "json",
    ".yaml": "yaml",
    ".yml": "yaml",
}

PLUGIN_CAPABILITIES = {
    "python": ["syntax", "tests", "security"],
    "javascript": ["syntax", "security"],
    "typescript": ["syntax", "type", "security"],
    "go": ["syntax", "type", "tests", "security"],
    "rust": ["syntax", "type", "tests", "security"],
    "sql": ["syntax", "security"],
    "json": ["syntax", "schema", "security"],
    "yaml": ["syntax", "schema", "security"],
}

LIMITATIONS = [
    "quality checks not full certification",
    "finite JSON stdio bridge supported only js/ts/go/rust",
    "existing native engine Python harness",
    "host tool calling voluntary",
]

SCOPE_VALUES = frozenset({"syntax", "type", "tests", "schema", "security"})
REPORT_FORMATS = frozenset({"junit", "go-json"})

PLUGIN_ID_RE = re.compile(r"^[a-z][a-z0-9_.-]{0,63}$")
SEMVER_RE = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+$")
CHECK_ID_RE = re.compile(r"^[a-z][a-z0-9_.-]{0,63}$")
PLACEHOLDER_RE = re.compile(r"\{([^{}]*)\}")

PLUGIN_KEYS = frozenset({
    "schema_version",
    "id",
    "version",
    "languages",
    "checks",
    "timeout",
    "scope",
    "required",
})

CHECK_KEYS = frozenset({
    "id",
    "argv",
    "timeout",
    "scope",
    "required",
    "report_format",
    "report_path",
})


def _plugin_identity(language):
    return "official.%s.v1" % language


def _toolchain():
    return {
        "node": shutil.which("node"),
        "tsc": shutil.which("tsc"),
        "go": shutil.which("go"),
        "cargo": shutil.which("cargo"),
        "python": sys.executable,
    }


def _missing_requirements(language, toolchain):
    missing = []
    if language == "python":
        if not toolchain.get("python"):
            missing.append("python")
    elif language == "javascript":
        if not toolchain.get("node"):
            missing.append("node")
    elif language == "typescript":
        if not toolchain.get("node"):
            missing.append("node")
        if not toolchain.get("tsc"):
            missing.append("tsc")
    elif language == "go":
        if not toolchain.get("go"):
            missing.append("go")
    elif language == "rust":
        if not toolchain.get("cargo"):
            missing.append("cargo")
    elif language == "sql":
        try:
            import sqlite3  # noqa: F401
        except Exception:
            missing.append("sqlite3")
    elif language in ("json", "yaml"):
        pass
    return missing


def _is_symlink(path):
    try:
        if os.path.islink(path):
            return True
        if os.name == "nt":
            st = os.lstat(path)
            if getattr(st, "st_file_attributes", 0) & 0x400:
                return True
        return False
    except OSError:
        return True


def _safe_isdir(path):
    try:
        return os.path.isdir(path) and not _is_symlink(path)
    except OSError:
        return False


def _safe_isfile(path):
    try:
        return os.path.isfile(path) and not _is_symlink(path)
    except OSError:
        return False


def _blocked(reason):
    return {
        "schema_version": SCHEMA_VERSION,
        "plugin_contract_version": SCHEMA_VERSION,
        "status": "BLOCKED",
        "reason": reason,
        "reason_code": reason,
        "workspace": None,
        "projects": [],
        "scope": "DISCOVERY_ONLY",
        "next_tools": ["factory_a_language_check", "factory_a_language_prepare"],
        "limitations": list(LIMITATIONS),
    }


def _walk(root):
    """Bounded read-only walk. Returns (files, blocked_reason).

    files is a list of (absolute_path, relative_path) tuples.
    """
    files = []
    stack = [(root, "", 0)]
    while stack:
        current, rel, depth = stack.pop()
        if depth > MAX_DEPTH:
            return None, "LIMIT_EXCEEDED"
        try:
            entries = sorted(os.scandir(current), key=lambda e: e.name)
        except OSError:
            continue
        subdirs = []
        for entry in entries:
            try:
                name = entry.name
                entry_path = entry.path
            except OSError:
                continue
            if _is_symlink(entry_path):
                continue
            try:
                is_dir = entry.is_dir(follow_symlinks=False)
                is_file = entry.is_file(follow_symlinks=False)
            except OSError:
                continue
            if is_dir:
                if name in EXCLUDED_DIRS:
                    continue
                child_rel = name if not rel else rel + "/" + name
                subdirs.append((entry_path, child_rel, depth + 1))
            elif is_file:
                if len(files) >= MAX_FILES:
                    return None, "LIMIT_EXCEEDED"
                child_rel = name if not rel else rel + "/" + name
                files.append((entry_path, child_rel))
        for item in reversed(subdirs):
            stack.append(item)
    return files, None


def _marker_dirs(root, files):
    """Map relative directory -> set of languages declared by markers."""
    marker_map = {}
    for abs_path, rel_path in files:
        base = os.path.basename(rel_path)
        language = MARKERS.get(base)
        if language is None:
            continue
        directory = os.path.dirname(rel_path)
        marker_map.setdefault(directory, set()).add(language)
    return marker_map


def _nearest_scope(rel_path, marker_map):
    directory = os.path.dirname(rel_path)
    while True:
        if directory in marker_map:
            return directory
        if directory == "":
            return ""
        parent = os.path.dirname(directory)
        if parent == directory:
            return ""
        directory = parent


def _project_path(scope):
    return scope if scope else "."


def discover(root):
    """Discover projects and languages under root without executing anything."""
    if not isinstance(root, str) or not root.strip():
        return _blocked("INVALID_REQUEST")
    if "\x00" in root or not os.path.isabs(root):
        return _blocked("INVALID_REQUEST")
    try:
        root_abs = os.path.abspath(root)
    except OSError:
        return _blocked("INVALID_REQUEST")
    # Refuse symlinks/junctions anywhere along root path.
    probe = root_abs
    while True:
        if os.path.exists(probe) and _is_symlink(probe):
            return _blocked("PATH_OUTSIDE_ROOT")
        parent = os.path.dirname(probe)
        if parent == probe:
            break
        probe = parent
    if not _safe_isdir(root_abs):
        return _blocked("INVALID_REQUEST")

    files, blocked = _walk(root_abs)
    if blocked is not None:
        return _blocked(blocked)

    marker_map = _marker_dirs(root_abs, files)

    projects = {}
    markers_by_scope = {}
    for scope, langs in marker_map.items():
        projects.setdefault(scope, set()).update(langs)
    for abs_path, rel_path in files:
        base = os.path.basename(rel_path)
        if base in MARKERS:
            scope_dir = os.path.dirname(rel_path)
            markers_by_scope.setdefault(scope_dir, []).append(base)
        ext = os.path.splitext(base)[1].lower()
        language = EXTENSIONS.get(ext)
        if language is None:
            continue
        scope = _nearest_scope(rel_path, marker_map)
        project = projects.setdefault(scope, set())
        project.add(language)

    toolchain = _toolchain()

    project_list = []
    for scope in sorted(projects.keys(), key=lambda s: _project_path(s)):
        languages = sorted(projects[scope])
        language_entries = []
        for language in languages:
            language_entries.append({
                "language": language,
                "plugin": _plugin_identity(language),
                "plugin_version": "1.0.0",
                "capabilities": list(PLUGIN_CAPABILITIES.get(language, [])),
                "missing_requirements": _missing_requirements(language, toolchain),
            })
        project_list.append({
            "path": _project_path(scope),
            "markers": sorted(set(markers_by_scope.get(scope, []))),
            "languages": language_entries,
        })

    return {
        "schema_version": SCHEMA_VERSION,
        "plugin_contract_version": SCHEMA_VERSION,
        "status": "OK",
        "workspace": root_abs,
        "projects": project_list,
        "toolchain": toolchain,
        "scope": "DISCOVERY_ONLY",
        "next_tools": ["factory_a_language_check", "factory_a_language_prepare"],
        "limitations": list(LIMITATIONS),
    }


def _invalid(message):
    return ValueError("INVALID_PLUGIN: " + message)


def _is_plain_executable_name(value):
    if not isinstance(value, str) or not value:
        return False
    if "\x00" in value:
        return False
    if "/" in value or "\\" in value:
        return False
    if value in (".", ".."):
        return False
    if os.path.isabs(value):
        return False
    if re.match(r"^[A-Za-z]:", value):
        return False
    return True


def _validate_argv(argv):
    if not isinstance(argv, list) or not argv:
        raise _invalid("argv must be a nonempty list")
    for item in argv:
        if not isinstance(item, str):
            raise _invalid("argv entries must be strings")
        if "\x00" in item:
            raise _invalid("argv entries must not contain NUL")
        for match in PLACEHOLDER_RE.finditer(item):
            if match.group(1) != "workspace":
                raise _invalid("only {workspace} placeholder allowed")
        stripped = item.replace("{workspace}", "")
        if "{" in stripped or "}" in stripped:
            raise _invalid("malformed placeholder")
    if not _is_plain_executable_name(argv[0]):
        raise _invalid("argv[0] must be a plain executable name")
    return list(argv)


def _validate_report_path(path):
    if not isinstance(path, str) or not path:
        raise _invalid("report_path must be a nonempty string")
    if "\x00" in path:
        raise _invalid("report_path must not contain NUL")
    if os.path.isabs(path):
        raise _invalid("report_path must be relative")
    if re.match(r"^[A-Za-z]:", path):
        raise _invalid("report_path must not contain drive letters")
    if path.startswith("/") or path.startswith("\\"):
        raise _invalid("report_path must be relative")
    parts = re.split(r"[\\/]+", path)
    for part in parts:
        if part in ("", "."):
            continue
        if part == "..":
            raise _invalid("report_path must not traverse")
    return path


def _validate_check(check, index):
    if not isinstance(check, dict):
        raise _invalid("check %d must be an object" % index)
    unknown = set(check.keys()) - CHECK_KEYS
    if unknown:
        raise _invalid("unknown check keys: %s" % ",".join(sorted(unknown)))

    check_id = check.get("id")
    if not isinstance(check_id, str) or not CHECK_ID_RE.match(check_id):
        raise _invalid("check id invalid")

    argv = _validate_argv(check.get("argv"))

    timeout = check.get("timeout")
    if not isinstance(timeout, int) or isinstance(timeout, bool):
        raise _invalid("check timeout must be an integer")
    if timeout < 1 or timeout > 120:
        raise _invalid("check timeout out of range")

    scope = check.get("scope")
    if scope not in SCOPE_VALUES:
        raise _invalid("check scope invalid")

    required = check.get("required")
    if required is not True:
        raise _invalid("check required must be true")

    has_report_format = "report_format" in check
    has_report_path = "report_path" in check

    if scope == "tests":
        if not has_report_format or not has_report_path:
            raise _invalid("test check requires report_format and report_path")
        report_format = check.get("report_format")
        if report_format not in REPORT_FORMATS:
            raise _invalid("test check report_format invalid")
        report_path = _validate_report_path(check.get("report_path"))
    else:
        if has_report_format or has_report_path:
            raise _invalid("non-test check must not declare report fields")
        report_format = None
        report_path = None

    normalized = {
        "id": check_id,
        "argv": argv,
        "timeout": timeout,
        "scope": scope,
        "required": True,
    }
    if scope == "tests":
        normalized["report_format"] = report_format
        normalized["report_path"] = report_path
    return normalized


def validate_plugin(manifest):
    """Validate and normalize a declarative command plugin manifest."""
    if not isinstance(manifest, dict):
        raise _invalid("manifest must be an object")

    unknown = set(manifest.keys()) - PLUGIN_KEYS
    if unknown:
        raise _invalid("unknown manifest keys: %s" % ",".join(sorted(unknown)))

    schema_version = manifest.get("schema_version")
    if not isinstance(schema_version, int) or isinstance(schema_version, bool):
        raise _invalid("schema_version must be integer 1")
    if schema_version != SCHEMA_VERSION:
        raise _invalid("schema_version must be exactly 1")

    plugin_id = manifest.get("id")
    if not isinstance(plugin_id, str) or not PLUGIN_ID_RE.match(plugin_id):
        raise _invalid("id invalid")

    version = manifest.get("version")
    if not isinstance(version, str) or not SEMVER_RE.match(version):
        raise _invalid("version must be semver digits.digits.digits")

    languages = manifest.get("languages")
    if not isinstance(languages, list) or not languages:
        raise _invalid("languages must be a nonempty list")
    seen_languages = set()
    normalized_languages = []
    for language in languages:
        if not isinstance(language, str):
            raise _invalid("languages entries must be strings")
        if language != language.lower():
            raise _invalid("languages entries must be lowercase")
        if language in seen_languages:
            raise _invalid("languages entries must be unique")
        seen_languages.add(language)
        normalized_languages.append(language)

    checks = manifest.get("checks")
    if not isinstance(checks, list) or not checks:
        raise _invalid("checks must be a nonempty list")
    seen_checks = set()
    normalized_checks = []
    for index, check in enumerate(checks):
        normalized = _validate_check(check, index)
        if normalized["id"] in seen_checks:
            raise _invalid("check ids must be unique")
        seen_checks.add(normalized["id"])
        normalized_checks.append(normalized)

    timeout = manifest.get("timeout")
    if not isinstance(timeout, int) or isinstance(timeout, bool):
        raise _invalid("timeout must be an integer")
    if timeout < 1 or timeout > 120:
        raise _invalid("timeout out of range")

    scope = manifest.get("scope")
    if scope not in SCOPE_VALUES:
        raise _invalid("scope invalid")

    required = manifest.get("required")
    if required is not True:
        raise _invalid("required must be true")

    return {
        "schema_version": SCHEMA_VERSION,
        "id": plugin_id,
        "version": version,
        "languages": normalized_languages,
        "checks": normalized_checks,
        "timeout": timeout,
        "scope": scope,
        "required": True,
    }


def plugin_contract():
    """Return the machine-readable declarative plugin contract."""
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": "factory_a_command_plugin",
        "execution": "declarative_only",
        "manifest": {
            "required_keys": sorted(PLUGIN_KEYS),
            "unknown_keys": "rejected",
            "schema_version": {"type": "integer", "value": 1},
            "id": {
                "type": "string",
                "pattern": "^[a-z][a-z0-9_.-]{0,63}$",
            },
            "version": {
                "type": "string",
                "pattern": "^[0-9]+\\.[0-9]+\\.[0-9]+$",
            },
            "languages": {
                "type": "list",
                "nonempty": True,
                "unique": True,
                "lowercase_strings": True,
            },
            "checks": {
                "type": "list",
                "nonempty": True,
                "unique_ids": True,
                "item": {
                    "required_keys": ["id", "argv", "timeout", "scope", "required"],
                    "optional_keys": ["report_format", "report_path"],
                    "unknown_keys": "rejected",
                    "id": {
                        "type": "string",
                        "pattern": "^[a-z][a-z0-9_.-]{0,63}$",
                    },
                    "argv": {
                        "type": "list",
                        "nonempty": True,
                        "strings": True,
                        "no_nul": True,
                        "argv0": "plain_executable_name",
                        "placeholders": ["{workspace}"],
                    },
                    "timeout": {"type": "integer", "min": 1, "max": 120},
                    "scope": sorted(SCOPE_VALUES),
                    "required": {"type": "boolean", "value": True},
                    "report_fields": {
                        "allowed_only_for_scope": "tests",
                        "report_format": sorted(REPORT_FORMATS),
                        "report_path": "safe_relative_no_traversal",
                    },
                },
            },
            "timeout": {"type": "integer", "min": 1, "max": 120},
            "scope": sorted(SCOPE_VALUES),
            "required": {"type": "boolean", "value": True},
            "forbidden_keys": ["shell"],
        },
        "discovery": {
            "scope": "DISCOVERY_ONLY",
            "max_depth": MAX_DEPTH,
            "max_files": MAX_FILES,
            "excluded_dirs": sorted(EXCLUDED_DIRS),
            "symlinks": "skipped",
            "opens_scripts": False,
            "executes_scripts": False,
            "network": False,
        },
        "languages": list(LANGUAGES),
        "plugin_identities": {
            language: _plugin_identity(language) for language in LANGUAGES
        },
        "capabilities": {
            language: list(PLUGIN_CAPABILITIES[language]) for language in LANGUAGES
        },
        "next_tools": ["factory_a_language_check", "factory_a_language_prepare"],
        "limitations": list(LIMITATIONS),
    }


def load_custom_plugin(root, plugin_path):
    """Load and validate an explicit JSON plugin manifest strictly inside root."""
    if not isinstance(root, str) or not root.strip() or not os.path.isabs(root):
        raise ValueError("INVALID_REQUEST: root")
    if not isinstance(plugin_path, str) or not plugin_path.strip():
        raise _invalid("plugin_path must be a nonempty relative path")
    if "\x00" in plugin_path or os.path.isabs(plugin_path) or re.match(r"^[A-Za-z]:", plugin_path):
        raise ValueError("PATH_OUTSIDE_ROOT: plugin_path")
    if "\\" in plugin_path or plugin_path.startswith("/"):
        raise ValueError("PATH_OUTSIDE_ROOT: plugin_path")
    parts = plugin_path.split("/")
    if any(p in ("", ".", "..") for p in parts):
        raise ValueError("PATH_OUTSIDE_ROOT: plugin_path")
    root_abs = os.path.abspath(root)
    if not _safe_isdir(root_abs):
        raise ValueError("INVALID_REQUEST: root")
    current = root_abs
    for part in parts:
        current = os.path.join(current, part)
        if _is_symlink(current):
            raise ValueError("PATH_OUTSIDE_ROOT: symlink plugin_path")
    if not _safe_isfile(current):
        raise _invalid("plugin manifest file not found")
    with open(current, "rb") as stream:
        raw = stream.read(1024 * 1024 + 1)
    if len(raw) > 1024 * 1024:
        raise ValueError("LIMIT_EXCEEDED: plugin manifest too large")
    try:
        text = raw.decode("utf-8", errors="strict")
        def _unique(pairs):
            out = {}
            for k, v in pairs:
                if k in out:
                    raise _invalid("duplicate json key")
                out[k] = v
            return out
        manifest = json.loads(
            text,
            object_pairs_hook=_unique,
            parse_constant=lambda _: (_ for _ in ()).throw(_invalid("non-finite json constant")),
        )
    except ValueError as exc:
        if str(exc).startswith("INVALID_PLUGIN:"):
            raise
        raise _invalid("manifest JSON invalid: " + str(exc))
    normalized = validate_plugin(manifest)
    digest_hex = hashlib.sha256(raw).hexdigest()
    return normalized, digest_hex

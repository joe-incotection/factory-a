"""Author an explicit hash-bound foreign-language bridge before spec approval."""
import hashlib
import json
import os
import re
from pathlib import Path
from . import bridge_runtime


def prepare(module_dir, module_id, language, entry, options=None):
    if not isinstance(module_dir, str) or not module_dir.strip() or "\x00" in module_dir or not os.path.isabs(module_dir):
        raise ValueError("INVALID_REQUEST: module_dir must be an explicit absolute path")
    if not isinstance(module_id, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", module_id):
        raise ValueError("INVALID_REQUEST: module_id")
    aliases = {"js": "javascript", "ts": "typescript", "golang": "go"}
    language = aliases.get(language, language)
    if language not in {"javascript", "typescript", "go", "rust"}:
        raise ValueError("UNSUPPORTED_CHECK")
    if options is None:
        options = {}
    if not isinstance(options, dict) or set(options) - {"typescript_compiler", "compiled_entry"}:
        raise ValueError("INVALID_REQUEST: options")
    options = dict(options)
    if options and language != "typescript":
        raise ValueError("INVALID_REQUEST: TypeScript options only")
    root = Path(module_dir).absolute()
    if not root.is_dir() or any(p.exists() and bridge_runtime.is_reparse(p) for p in (root, *root.parents)):
        raise ValueError("PATH_OUTSIDE_ROOT")
    package = root / module_id
    if not package.is_dir() or bridge_runtime.is_reparse(package):
        raise ValueError("PATH_OUTSIDE_ROOT")
    entry = bridge_runtime.relative(entry)
    files = bridge_runtime.tree(package / "foreign")
    if entry not in files:
        raise ValueError("PATH_OUTSIDE_ROOT: entry")
    if "compiled_entry" in options:
        bridge_runtime.relative(options["compiled_entry"])
    if "typescript_compiler" in options:
        compiler = Path(options["typescript_compiler"]).resolve()
        if not compiler.is_file():
            raise ValueError("TOOLCHAIN_MISSING: typescript compiler")
        options["typescript_compiler"] = str(compiler)
        options["typescript_compiler_sha256"] = hashlib.sha256(compiler.read_bytes()).hexdigest()
    runtime = Path(bridge_runtime.__file__).read_bytes()
    descriptor = {"schema_version": 1, "protocol": "json-stdio-v1", "adapter_version": bridge_runtime.VERSION,
                  "language": language, "entry": entry, "files": files, "options": options,
                  "runtime_sha256": hashlib.sha256(runtime).hexdigest()}
    wrapper = ("from pathlib import Path\nfrom ._fca_bridge import run as _run\n\n"
               "def run(value):\n    return _run(Path(__file__).resolve().parent, value)\n").encode()
    outputs = {"__init__.py": wrapper, "_fca_bridge.py": runtime,
               "bridge.json": (json.dumps(descriptor, sort_keys=True, indent=2) + "\n").encode()}
    # Check all collisions first; never overwrite hand-authored code or old version.
    for name, data in outputs.items():
        path = package / name
        if path.exists() and (path.is_symlink() or not path.is_file() or path.read_bytes() != data):
            raise ValueError("BRIDGE_VERSION_CONFLICT: " + name + "; prepare a new module authoring version")
    for name, data in outputs.items():
        path = package / name
        if not path.exists():
            with path.open("xb") as stream:
                stream.write(data)
    return {"status": "PREPARED", "verification": False, "module_dir": str(root), "module_id": module_id,
            "language": "python", "implementation_language": language, "protocol": "json-stdio-v1",
            "descriptor": str(package / "bridge.json"), "adapter_version": bridge_runtime.VERSION,
            "contract_files": {module_id + "/" + n: hashlib.sha256(b).hexdigest() for n, b in outputs.items()},
            "foreign_files": files, "next": "Include generated files in contract_files before spec_check/job_open/job_approve/job_submit",
            "scope": "finite JSON stdio only; full certification requires existing native Factory-A pipeline"}

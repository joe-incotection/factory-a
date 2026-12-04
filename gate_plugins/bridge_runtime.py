"""Bundled finite JSON bridge v1. No imports from the installed Factory-A Runtime.

This is trusted local code execution, not a security sandbox. It supplies real
foreign observations to the existing Python verification harness.
"""
import hashlib
import json
import math
import os
import re
import shutil
import signal
import subprocess
import tempfile
import time
from pathlib import Path

VERSION = "1.0.0"
MAX_FILES = 10000
MAX_BYTES = 32 * 1024 * 1024
MAX_OUTPUT = 1024 * 1024
EXCLUDED = {"node_modules", "target", "dist", "build", ".git", "__pycache__", ".pytest_cache"}


def fail(reason):
    raise ValueError(reason)


def relative(name):
    if (not isinstance(name, str) or not name or "\\" in name or ":" in name
            or name.startswith("/") or any(p in ("", ".", "..") for p in name.split("/"))):
        fail("PATH_OUTSIDE_ROOT")
    if any(p.rstrip(". ") != p or p.split(".")[0].upper() in
           {"CON", "PRN", "AUX", "NUL", *("COM"+str(i) for i in range(1, 10)),
            *("LPT"+str(i) for i in range(1, 10))} for p in name.split("/")):
        fail("PATH_OUTSIDE_ROOT")
    return name


def is_reparse(path):
    p = Path(path)
    try:
        if p.is_symlink():
            return True
        if hasattr(p, "is_junction") and p.is_junction():
            return True
        if os.name == "nt":
            st = p.lstat()
            if getattr(st, "st_file_attributes", 0) & 0x400:
                return True
        return False
    except OSError:
        return True


def tree(root):
    root = Path(root)
    if not root.is_dir() or is_reparse(root):
        fail("PATH_OUTSIDE_ROOT")
    result = {}
    total = 0
    for base, dirs, files in os.walk(root, followlinks=False):
        base = Path(base)
        for n in dirs + files:
            p = base / n
            if is_reparse(p):
                fail("PATH_OUTSIDE_ROOT")
        dirs[:] = sorted(d for d in dirs if d not in EXCLUDED)
        for name in sorted(files):
            p = base / name
            rel = relative(p.relative_to(root).as_posix())
            if not p.is_file() or p.stat().st_size > MAX_BYTES:
                fail("LIMIT_EXCEEDED")
            total += p.stat().st_size
            if total > 100 * 1024 * 1024 or len(result) >= MAX_FILES:
                fail("LIMIT_EXCEEDED")
            result[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
    if not result:
        fail("EMPTY_FOREIGN_SOURCE")
    return result


def _job(process):
    """Windows kill-on-close Job. Failure refuses execution, never leaks a child."""
    if os.name != "nt":
        return None
    import ctypes
    from ctypes import wintypes
    class BASIC(ctypes.Structure):
        _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64),
                    ("PerJobUserTimeLimit", ctypes.c_int64), ("LimitFlags", wintypes.DWORD),
                    ("MinimumWorkingSetSize", ctypes.c_size_t), ("MaximumWorkingSetSize", ctypes.c_size_t),
                    ("ActiveProcessLimit", wintypes.DWORD), ("Affinity", ctypes.c_size_t),
                    ("PriorityClass", wintypes.DWORD), ("SchedulingClass", wintypes.DWORD)]
    class IO(ctypes.Structure):
        _fields_ = [(n, ctypes.c_uint64) for n in ("ReadOperationCount", "WriteOperationCount",
                    "OtherOperationCount", "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]
    class EXTENDED(ctypes.Structure):
        _fields_ = [("BasicLimitInformation", BASIC), ("IoInfo", IO),
                    ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
                    ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    k.CreateJobObjectW.restype = wintypes.HANDLE
    k.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    k.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = k.CreateJobObjectW(None, None)
    info = EXTENDED()
    info.BasicLimitInformation.LimitFlags = 0x2000
    if not handle or not k.SetInformationJobObject(handle, 9, ctypes.byref(info), ctypes.sizeof(info)):
        if handle:
            k.CloseHandle(handle)
        process.kill()
        process.wait()
        fail("PROCESS_CLEANUP_UNAVAILABLE")
    if not k.AssignProcessToJobObject(handle, wintypes.HANDLE(int(process._handle))):
        k.CloseHandle(handle)
        process.kill()
        process.wait()
        fail("PROCESS_CLEANUP_UNAVAILABLE")
    return k, handle


def command(argv, cwd, env, timeout, data=None):
    """argv only; bounded disk output and deadline; cleanup complete process group."""
    with tempfile.TemporaryDirectory(prefix="fca-command-", ignore_cleanup_errors=True) as scratch:
        scratch = Path(scratch)
        stdin = scratch / "stdin"
        stdin.write_bytes(data if data is not None else b"")
        out, err = scratch / "stdout", scratch / "stderr"
        with stdin.open("rb") as inp, out.open("wb") as stdout, err.open("wb") as stderr:
            process = subprocess.Popen(argv, cwd=str(cwd), env=env, stdin=inp,
                stdout=stdout, stderr=stderr, shell=False,
                start_new_session=(os.name != "nt"), creationflags=(0x08000000 if os.name == "nt" else 0))
            job = None
            try:
                try:
                    job = _job(process)
                except ValueError:
                    if process.poll() is None:
                        raise
                deadline = time.monotonic() + timeout
                while process.poll() is None:
                    if time.monotonic() > deadline:
                        fail("CHECK_TIMEOUT")
                    if out.stat().st_size + err.stat().st_size > MAX_OUTPUT:
                        fail("OUTPUT_LIMIT_EXCEEDED")
                    time.sleep(.01)
            finally:
                if process.poll() is None:
                    try:
                        process.kill()
                    except OSError:
                        pass
                if job:
                    job[0].CloseHandle(job[1])
                elif os.name != "nt":
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                process.wait(timeout=10)
        if out.stat().st_size + err.stat().st_size > MAX_OUTPUT:
            fail("OUTPUT_LIMIT_EXCEEDED")
        if process.returncode:
            # Do not echo arbitrary source/secrets printed by the child.
            fail("CHECK_FAILED: exit=" + str(process.returncode))
        try:
            return out.read_text(encoding="utf-8", errors="strict")
        except UnicodeError:
            fail("INVALID_JSON_PROTOCOL")


def executable(name):
    path = shutil.which(name)
    if not path:
        fail("TOOLCHAIN_MISSING: " + name)
    return path


def strict_json(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                fail("INVALID_JSON_PROTOCOL")
            result[key] = value
        return result
    try:
        value = json.loads(raw, object_pairs_hook=unique,
                           parse_constant=lambda _: fail("INVALID_JSON_PROTOCOL"))
        if type(value) is not dict:
            fail("INVALID_JSON_PROTOCOL")
        json.dumps(value, allow_nan=False)
        return value
    except (ValueError, TypeError, RecursionError):
        fail("INVALID_JSON_PROTOCOL")


def run(package, value):
    package = Path(package)
    if type(value) is not dict:
        fail("INVALID_JSON_PROTOCOL")
    try:
        payload = json.dumps(value, allow_nan=False, separators=(",", ":")).encode("utf-8")
    except (TypeError, ValueError, RecursionError):
        fail("INVALID_JSON_PROTOCOL")
    if len(payload) > MAX_OUTPUT:
        fail("LIMIT_EXCEEDED")
    descriptor = json.loads((package / "bridge.json").read_text(encoding="utf-8"))
    if descriptor.get("protocol") != "json-stdio-v1" or descriptor.get("adapter_version") != VERSION:
        fail("INVALID_PLUGIN")
    source = package / "foreign"
    original = tree(source)
    if original != descriptor.get("files"):
        fail("SOURCE_CHANGED")
    entry = relative(descriptor["entry"])
    if entry not in original:
        fail("PATH_OUTSIDE_ROOT")
    language = descriptor["language"]
    options = descriptor.get("options", {})
    with tempfile.TemporaryDirectory(prefix="fca-foreign-") as scratch:
        temp = Path(scratch)
        work = temp / "source"
        work.mkdir()
        for name in original:
            dest = work / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source / name, dest)
        if tree(work) != original or tree(source) != original:
            fail("SOURCE_CHANGED")
        env = dict(os.environ)
        for name in ("NODE_OPTIONS", "NODE_PATH", "PYTHONPATH", "RUSTC_WRAPPER", "RUSTC_WORKSPACE_WRAPPER"):
            env.pop(name, None)
        env.update(GOPROXY="off", GOSUMDB="off", GOTOOLCHAIN="local", GOWORK="off",
                   GOFLAGS="-mod=readonly", CARGO_NET_OFFLINE="true", CARGO_TARGET_DIR=str(temp / "target"))
        if language == "javascript":
            node = executable("node")
            for name in original:
                if Path(name).suffix in (".js", ".mjs", ".cjs"):
                    command([node, "--check", str(work / name)], work, env, 120)
            invocation = [node, str(work / entry)]
        elif language == "typescript":
            node = executable("node")
            compiler = options.get("typescript_compiler")
            if compiler:
                compiler = Path(compiler)
                if not compiler.is_file() or hashlib.sha256(compiler.read_bytes()).hexdigest() != options.get("typescript_compiler_sha256"):
                    fail("TOOLCHAIN_MISSING: typescript compiler identity")
                tsc = [node, str(compiler)]
            else:
                located = shutil.which("tsc")
                if not located:
                    fail("TOOLCHAIN_MISSING: tsc")
                # Windows .cmd must not be executed through a shell.
                if Path(located).suffix.lower() in (".cmd", ".bat", ".ps1"):
                    compiler = Path(located).parent / "node_modules/typescript/bin/tsc"
                    if not compiler.is_file():
                        fail("TOOLCHAIN_MISSING: typescript compiler script")
                    tsc = [node, str(compiler)]
                else:
                    tsc = [located]
            if "tsconfig.json" in original:
                args = ["--project", str(work / "tsconfig.json")]
            else:
                args = [str(work / entry), "--target", "ES2020", "--module", "commonjs"]
            command(tsc + args + ["--noEmit", "--incremental", "false"], work, env, 120)
            command(tsc + args + ["--noEmit", "false", "--incremental", "false", "--outDir", str(temp / "compiled")], work, env, 120)
            compiled = relative(options.get("compiled_entry", str(Path(entry).with_suffix(".js")).replace("\\", "/")))
            if not (temp / "compiled" / compiled).is_file():
                fail("COMPILED_ENTRY_MISSING")
            invocation = [node, str(temp / "compiled" / compiled)]
        elif language == "go":
            go = executable("go")
            if "go.mod" not in original:
                fail("DEPENDENCY_MISSING: go.mod")
            target = temp / ("module.exe" if os.name == "nt" else "module")
            command([go, "vet", "./..."], work, env, 120)
            command([go, "build", "-o", str(target), "."], work, env, 120)
            invocation = [str(target)]
        elif language == "rust":
            cargo = executable("cargo")
            if not {"Cargo.toml", "Cargo.lock"}.issubset(original):
                fail("DEPENDENCY_MISSING: Cargo.toml/Cargo.lock")
            command([cargo, "check", "--offline", "--locked"], work, env, 120)
            result = command([cargo, "build", "--offline", "--locked", "--message-format=json"], work, env, 120)
            binaries = []
            for line in result.splitlines():
                try:
                    item = json.loads(line)
                except ValueError:
                    continue
                if item.get("reason") == "compiler-artifact" and item.get("executable"):
                    binaries.append(item["executable"])
            if len(binaries) != 1:
                fail("AMBIGUOUS_RUST_BINARY")
            binary = Path(binaries[0]).resolve()
            if not binary.is_relative_to(temp.resolve()) or not binary.is_file():
                fail("PATH_OUTSIDE_ROOT")
            invocation = [str(binary)]
        else:
            fail("UNSUPPORTED_CHECK")
        try:
            output = command(invocation, work, env, 30, payload + b"\n")
            return strict_json(output)
        finally:
            if tree(source) != original:
                fail("SOURCE_CHANGED")

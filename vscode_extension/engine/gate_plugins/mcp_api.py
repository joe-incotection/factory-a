"""Register multi-language gate tools on the canonical Factory-A MCP server."""

from __future__ import annotations

from typing import Optional

from .bridge import prepare
from .catalog import discover, plugin_contract
from .checks import check


def register(mcp) -> None:
    if getattr(mcp, "_factory_language_gates_registered", False):
        return
    mcp._factory_language_gates_registered = True

    @mcp.tool()
    def factory_a_language_discover(root: str) -> dict:
        """Inspect an explicit absolute workspace root (read-only, bounded) to discover
        all project scopes, languages (Python/JS/TS/Go/Rust/SQL/JSON/YAML), installed
        toolchains, missing requirements, and plugin capabilities.

        Call this first on any multi-language project with an explicit absolute path;
        never rely on server cwd. Discovery never executes scripts or fetches packages.
        After discovery, invoke factory_a_language_check for quality gates or
        factory_a_language_prepare before native production submission.
        """
        result = discover(root)
        result["plugin_contract"] = plugin_contract()
        return result

    @mcp.tool()
    def factory_a_language_check(
        root: str, language: str, options: Optional[dict] = None
    ) -> dict:
        """Run bounded, fail-closed multi-language quality checks on an explicit
        absolute workspace root in a disposable copy (no source mutation, no network
        installs, shell=False).

        Returns scope=LANGUAGE_QUALITY_ONLY evidence (syntax/type/tests/schema/secret
        scan + source/log digests). Quality PASS is NOT Factory-A native VERIFIED
        certification. For SQL, pass options={"dialect": "sqlite"} or an explicit
        custom_plugin manifest inside root. For JSON/YAML schema validation, pass
        options={"schema_path": "<relative.json>"}.
        """
        return check(root, language, options=options)

    @mcp.tool()
    def factory_a_language_prepare(
        module_dir: str,
        module_id: str,
        language: str,
        entry: str,
        options: Optional[dict] = None,
    ) -> dict:
        """Prepare an explicit hash-bound finite JSON-stdio Python bridge inside
        <module_dir>/<module_id>/ BEFORE spec_check/job_open/job_approve/job_submit
        for a foreign-language module (javascript, typescript, go, rust) whose source
        lives under <module_dir>/<module_id>/foreign/.

        Generates __init__.py, _fca_bridge.py, and bridge.json and returns their exact
        SHA-256 hashes for module.contract_files. Preparation is NOT verification; full
        certification still requires factory_a_job_submit through the native pipeline.
        """
        try:
            return prepare(module_dir, module_id, language, entry, options=options)
        except ValueError as exc:
            msg = str(exc)
            code = msg.split(":", 1)[0].strip() if ":" in msg else msg.strip()
            return {
                "status": "REJECTED",
                "verification": False,
                "reason_code": code,
                "reason": msg,
            }

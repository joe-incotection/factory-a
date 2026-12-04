"""Factory-A multi-language gate plugins package (M1/M2/M3)."""

from .bridge import prepare
from .catalog import discover, load_custom_plugin, plugin_contract, validate_plugin
from .checks import check

__all__ = [
    "discover",
    "validate_plugin",
    "load_custom_plugin",
    "plugin_contract",
    "check",
    "prepare",
]

"""Core pipeline and plugin infrastructure."""

from board_gc_brief.core.interfaces import (
    PluginType,
    InputParserPlugin,
    BriefGeneratorPlugin,
    RendererPlugin,
    StoragePlugin,
)
from board_gc_brief.core.registry import PluginRegistry, register_plugin

__all__ = [
    "PluginType",
    "InputParserPlugin",
    "BriefGeneratorPlugin",
    "RendererPlugin",
    "StoragePlugin",
    "PluginRegistry",
    "register_plugin",
]

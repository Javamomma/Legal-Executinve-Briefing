from typing import Any, Type
from board_gc_brief.core.interfaces import PluginType


# Global registry for decorator
_registry: dict[tuple[PluginType, str], Type] = {}


class PluginRegistry:
    """Registry for plugin discovery and retrieval."""

    def __init__(self):
        self._plugins: dict[tuple[PluginType, str], Any] = {}
        # Register from global decorator registry
        for key, plugin_class in _registry.items():
            self._plugins[key] = plugin_class()

    def register(self, plugin_type: PluginType, name: str, plugin: Any) -> None:
        """Register a plugin instance."""
        self._plugins[(plugin_type, name)] = plugin

    def get_plugin(self, plugin_type: PluginType, name: str) -> Any:
        """Retrieve a plugin by type and name."""
        key = (plugin_type, name)
        if key not in self._plugins:
            raise KeyError(f"Plugin not found: {plugin_type.value}/{name}")
        return self._plugins[key]

    def list_plugins(self, plugin_type: PluginType) -> list[str]:
        """List all registered plugins of a type."""
        return [
            name for (ptype, name) in self._plugins.keys()
            if ptype == plugin_type
        ]

    def clear(self) -> None:
        """Clear all registered plugins (for testing)."""
        self._plugins.clear()


def register_plugin(plugin_type: PluginType, name: str):
    """Decorator to register a plugin class."""
    def decorator(cls: Type) -> Type:
        _registry[(plugin_type, name)] = cls
        return cls
    return decorator

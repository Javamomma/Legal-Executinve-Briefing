import pytest
from board_gc_brief.core.interfaces import InputParserPlugin, PluginType
from board_gc_brief.core.registry import PluginRegistry, register_plugin


def test_plugin_registration():
    registry = PluginRegistry()

    class TestPlugin(InputParserPlugin):
        async def parse(self):
            return None

        def can_handle(self):
            return True

    plugin = TestPlugin()
    registry.register(PluginType.INPUT, "test", plugin)

    retrieved = registry.get_plugin(PluginType.INPUT, "test")
    assert retrieved is plugin


def test_register_decorator():
    # Reset registry for test
    from board_gc_brief.core.registry import _registry
    _registry.clear()

    @register_plugin(PluginType.INPUT, "decorated")
    class DecoratedPlugin(InputParserPlugin):
        async def parse(self):
            return None

        def can_handle(self):
            return True

    registry = PluginRegistry()
    plugin = registry.get_plugin(PluginType.INPUT, "decorated")
    assert plugin is not None
    assert isinstance(plugin, DecoratedPlugin)


def test_get_nonexistent_plugin():
    registry = PluginRegistry()

    with pytest.raises(KeyError):
        registry.get_plugin(PluginType.INPUT, "nonexistent")

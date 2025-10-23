from abc import ABC, abstractmethod
from pathlib import Path
from enum import Enum
from board_gc_brief.models import BriefInput, Brief


class PluginType(Enum):
    INPUT = "input"
    GENERATOR = "generator"
    RENDERER = "renderer"
    STORAGE = "storage"


class InputParserPlugin(ABC):
    """Parse input from various sources."""

    @abstractmethod
    async def parse(self) -> BriefInput:
        """Parse input from source, return validated BriefInput."""
        pass

    @abstractmethod
    def can_handle(self) -> bool:
        """Return True if this plugin can handle current context."""
        pass


class BriefGeneratorPlugin(ABC):
    """Generate brief content using AI or rules."""

    @abstractmethod
    async def generate(self, input_data: BriefInput) -> Brief:
        """Generate brief from input using AI/rules."""
        pass


class RendererPlugin(ABC):
    """Render brief to various output formats."""

    @abstractmethod
    async def render(self, brief: Brief, output_path: Path) -> Path:
        """Render brief to format, return file path."""
        pass


class StoragePlugin(ABC):
    """Persist briefs and update indices."""

    @abstractmethod
    async def save(self, brief: Brief, files: dict[str, Path]) -> None:
        """Persist brief and update indices."""
        pass

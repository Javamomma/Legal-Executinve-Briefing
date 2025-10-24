"""Stdin input plugin."""
import sys
import yaml
from typing import Optional

from board_gc_brief.models import BriefInput
from board_gc_brief.core.interfaces import InputParserPlugin


class StdinInputPlugin(InputParserPlugin):
    """Stdin input parser for piped content."""

    def __init__(self, use_stdin: bool = False):
        """Initialize stdin input plugin.
        
        Args:
            use_stdin: Whether to read from stdin
        """
        self.use_stdin = use_stdin

    def can_handle(self) -> bool:
        """Can handle if stdin flag is set or stdin is not a TTY."""
        return self.use_stdin or not sys.stdin.isatty()

    async def parse(self) -> BriefInput:
        """Parse brief input from stdin.
        
        Expects YAML or JSON content from stdin.
        
        Returns:
            Validated BriefInput object
            
        Raises:
            ValueError: If stdin content is invalid
        """
        if not self.can_handle():
            raise ValueError("Stdin is not available")
        
        # Read all content from stdin
        content = sys.stdin.read()
        
        if not content.strip():
            raise ValueError("No content provided via stdin")
        
        # Try to parse as YAML/JSON
        try:
            data = yaml.safe_load(content)
        except yaml.YAMLError as e:
            raise ValueError(f"Failed to parse stdin content: {e}")
        
        if not isinstance(data, dict):
            raise ValueError("Stdin content must be a dictionary/object")
        
        # Validate and create BriefInput
        return BriefInput(**data)

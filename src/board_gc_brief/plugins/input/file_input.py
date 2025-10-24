"""File input plugin for YAML/JSON."""
import yaml
import json
from pathlib import Path
from typing import Optional

from board_gc_brief.models import BriefInput
from board_gc_brief.core.interfaces import InputParserPlugin


class FileInputPlugin(InputParserPlugin):
    """File input parser for YAML and JSON files."""

    def __init__(self, file_path: Optional[Path] = None):
        """Initialize file input plugin.
        
        Args:
            file_path: Path to YAML or JSON file
        """
        self.file_path = file_path

    def can_handle(self) -> bool:
        """Can handle if a file path is provided."""
        return self.file_path is not None and self.file_path.exists()

    async def parse(self) -> BriefInput:
        """Parse brief input from YAML or JSON file.
        
        Returns:
            Validated BriefInput object
            
        Raises:
            ValueError: If file format is invalid
        """
        if not self.can_handle():
            raise ValueError("No valid file path provided")
        
        content = self.file_path.read_text()
        
        # Try YAML first (also handles JSON since YAML is a superset)
        try:
            data = yaml.safe_load(content)
        except yaml.YAMLError as e:
            raise ValueError(f"Failed to parse file: {e}")
        
        if not isinstance(data, dict):
            raise ValueError("File must contain a dictionary/object")
        
        # Validate and create BriefInput
        return BriefInput(**data)

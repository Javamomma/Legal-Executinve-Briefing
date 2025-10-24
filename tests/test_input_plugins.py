"""Tests for input plugins."""
import pytest
import yaml
from pathlib import Path
from unittest.mock import patch, MagicMock
from io import StringIO

from board_gc_brief.models import BriefInput
from board_gc_brief.plugins.input.cli_input import CLIInputPlugin
from board_gc_brief.plugins.input.file_input import FileInputPlugin
from board_gc_brief.plugins.input.stdin_input import StdinInputPlugin


# CLI Input Plugin Tests

@pytest.mark.asyncio
async def test_cli_input_with_pretopic():
    """Test CLI input when topic is pre-provided."""
    plugin = CLIInputPlugin(
        topic="Pre-set Topic",
        author="Test Author",
        include_irac=False
    )
    
    assert plugin.can_handle() is True
    
    # Mock the prompts
    with patch('board_gc_brief.plugins.input.cli_input.Prompt.ask') as mock_prompt, \
         patch('board_gc_brief.plugins.input.cli_input.Confirm.ask') as mock_confirm:
        
        # Mock bullet point entry (3 bullets then empty string)
        mock_prompt.side_effect = ["Bullet 1", "Bullet 2", "Bullet 3", ""]
        mock_confirm.return_value = True
        
        result = await plugin.parse()
    
    assert isinstance(result, BriefInput)
    assert result.topic == "Pre-set Topic"
    assert result.author == "Test Author"
    assert len(result.bullets) == 3
    assert result.bullets[0] == "Bullet 1"
    assert result.include_irac is False


@pytest.mark.asyncio
async def test_cli_input_interactive():
    """Test fully interactive CLI input."""
    plugin = CLIInputPlugin()
    
    with patch('board_gc_brief.plugins.input.cli_input.Prompt.ask') as mock_prompt, \
         patch('board_gc_brief.plugins.input.cli_input.Confirm.ask') as mock_confirm:
        
        # Mock: topic, bullets (2 + empty), author
        mock_prompt.side_effect = [
            "Interactive Topic",  # topic
            "First bullet",       # bullet 1
            "Second bullet",      # bullet 2
            "",                   # empty (finish bullets)
            "Jane Doe"            # author
        ]
        mock_confirm.return_value = False  # no counterarguments
        
        result = await plugin.parse()
    
    assert result.topic == "Interactive Topic"
    assert result.author == "Jane Doe"
    assert len(result.bullets) == 2
    assert result.include_counterarguments is False


# File Input Plugin Tests

@pytest.mark.asyncio
async def test_file_input_yaml(tmp_path):
    """Test file input with YAML file."""
    yaml_content = """
topic: "Test Topic from YAML"
bullets:
  - First point
  - Second point
  - Third point
author: "YAML Author"
tags:
  - test
  - yaml
include_counterarguments: true
"""
    
    yaml_file = tmp_path / "test_input.yaml"
    yaml_file.write_text(yaml_content)
    
    plugin = FileInputPlugin(file_path=yaml_file)
    assert plugin.can_handle() is True
    
    result = await plugin.parse()
    
    assert isinstance(result, BriefInput)
    assert result.topic == "Test Topic from YAML"
    assert len(result.bullets) == 3
    assert result.author == "YAML Author"
    assert result.tags == ["test", "yaml"]


@pytest.mark.asyncio
async def test_file_input_json(tmp_path):
    """Test file input with JSON file."""
    json_content = """{
  "topic": "Test Topic from JSON",
  "bullets": ["Point A", "Point B"],
  "author": "JSON Author"
}"""
    
    json_file = tmp_path / "test_input.json"
    json_file.write_text(json_content)
    
    plugin = FileInputPlugin(file_path=json_file)
    assert plugin.can_handle() is True
    
    result = await plugin.parse()
    
    assert result.topic == "Test Topic from JSON"
    assert len(result.bullets) == 2
    assert result.author == "JSON Author"


@pytest.mark.asyncio
async def test_file_input_no_file():
    """Test file input with no file provided."""
    plugin = FileInputPlugin(file_path=None)
    assert plugin.can_handle() is False
    
    with pytest.raises(ValueError, match="No valid file path"):
        await plugin.parse()


@pytest.mark.asyncio
async def test_file_input_invalid_yaml(tmp_path):
    """Test file input with invalid YAML."""
    bad_file = tmp_path / "bad.yaml"
    bad_file.write_text("{ invalid yaml content [[")
    
    plugin = FileInputPlugin(file_path=bad_file)
    
    with pytest.raises(ValueError, match="Failed to parse"):
        await plugin.parse()


@pytest.mark.asyncio
async def test_file_input_missing_required_fields(tmp_path):
    """Test file input with missing required fields."""
    incomplete_file = tmp_path / "incomplete.yaml"
    incomplete_file.write_text("author: Someone")  # missing topic and bullets
    
    plugin = FileInputPlugin(file_path=incomplete_file)
    
    with pytest.raises(Exception):  # Pydantic ValidationError
        await plugin.parse()


# Stdin Input Plugin Tests

@pytest.mark.asyncio
async def test_stdin_input_with_yaml():
    """Test stdin input with YAML content."""
    yaml_content = """
topic: "Stdin Topic"
bullets:
  - Stdin bullet 1
  - Stdin bullet 2
author: "Stdin Author"
"""
    
    plugin = StdinInputPlugin(use_stdin=True)
    
    with patch('sys.stdin', StringIO(yaml_content)):
        result = await plugin.parse()
    
    assert isinstance(result, BriefInput)
    assert result.topic == "Stdin Topic"
    assert len(result.bullets) == 2
    assert result.author == "Stdin Author"


@pytest.mark.asyncio
async def test_stdin_input_with_json():
    """Test stdin input with JSON content."""
    json_content = '{"topic": "JSON via stdin", "bullets": ["A", "B", "C"]}'
    
    plugin = StdinInputPlugin(use_stdin=True)
    
    with patch('sys.stdin', StringIO(json_content)):
        result = await plugin.parse()
    
    assert result.topic == "JSON via stdin"
    assert len(result.bullets) == 3


@pytest.mark.asyncio
async def test_stdin_input_empty():
    """Test stdin input with empty content."""
    plugin = StdinInputPlugin(use_stdin=True)
    
    with patch('sys.stdin', StringIO("")):
        with pytest.raises(ValueError, match="No content provided"):
            await plugin.parse()


@pytest.mark.asyncio
async def test_stdin_input_invalid_format():
    """Test stdin input with invalid YAML/JSON."""
    plugin = StdinInputPlugin(use_stdin=True)
    
    with patch('sys.stdin', StringIO("{ invalid content [[")):
        with pytest.raises(ValueError, match="Failed to parse"):
            await plugin.parse()


@pytest.mark.asyncio
async def test_stdin_can_handle_non_tty():
    """Test stdin detection when not a TTY."""
    plugin = StdinInputPlugin(use_stdin=False)
    
    # Mock stdin.isatty() to return False (piped input)
    with patch('sys.stdin.isatty', return_value=False):
        assert plugin.can_handle() is True
    
    # Mock stdin.isatty() to return True (interactive terminal)
    with patch('sys.stdin.isatty', return_value=True):
        assert plugin.can_handle() is False

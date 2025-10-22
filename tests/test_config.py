import pytest
from pathlib import Path
from board_gc_brief.config import Config, load_config

def test_load_config_from_yaml(tmp_path, monkeypatch):
    # Set env var for required OPENAI_API_KEY
    monkeypatch.setenv("OPENAI_API_KEY", "test-key-123")

    config_file = tmp_path / "config.yaml"
    config_file.write_text("""
obsidian:
  vault_path: "/test/vault"
  briefs_root: "Briefs"
generation:
  model: "gpt-4o"
  temperature: 0.2
  max_tokens: 3000
ppt:
  theme: "light"
  slide_title_size: 28
  body_font_size: 18
defaults:
  author: "Test Author"
  tags: ["test"]
""")

    config = load_config(config_file)
    assert config.obsidian.vault_path == Path("/test/vault")
    assert config.generation.model == "gpt-4o"
    assert config.generation.temperature == 0.2

def test_config_with_env_override(tmp_path, monkeypatch):
    config_file = tmp_path / "config.yaml"
    config_file.write_text("""
obsidian:
  vault_path: '/test/vault'
generation:
  model: "gpt-4o"
ppt:
  theme: "light"
defaults:
  author: "Test"
""")

    monkeypatch.setenv("OPENAI_API_KEY", "test-key-123")
    config = load_config(config_file)
    assert config.openai_api_key == "test-key-123"

def test_yaml_env_var_expansion(tmp_path, monkeypatch):
    """Test that environment variables in YAML are expanded."""
    monkeypatch.setenv("OPENAI_API_KEY", "test-key-123")
    monkeypatch.setenv("HOME", "/home/testuser")
    monkeypatch.setenv("TEST_VAR", "test_value")

    config_file = tmp_path / "config.yaml"
    config_file.write_text("""
obsidian:
  vault_path: "${HOME}/Documents/Obsidian"
  briefs_root: "Briefs"
generation:
  model: "gpt-4o"
ppt:
  theme: "light"
defaults:
  author: "${TEST_VAR}"
""")

    config = load_config(config_file)
    assert config.obsidian.vault_path == Path("/home/testuser/Documents/Obsidian")
    assert config.defaults.author == "test_value"

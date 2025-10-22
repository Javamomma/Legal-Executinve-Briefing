import pytest
from pathlib import Path


@pytest.fixture
def tmp_config_file(tmp_path):
    """Create a temporary config file."""
    config = tmp_path / "config.yaml"
    config.write_text("""
obsidian:
  vault_path: "/tmp/test_vault"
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
    return config


@pytest.fixture
def tmp_env_file(tmp_path):
    """Create a temporary .env file."""
    env = tmp_path / ".env"
    env.write_text("OPENAI_API_KEY=test-key-123")
    return env

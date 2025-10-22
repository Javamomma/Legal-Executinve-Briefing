from pathlib import Path
from typing import Optional
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict
import yaml
import os


class ObsidianConfig(BaseModel):
    vault_path: Path
    briefs_root: str = "Briefs"
    running_summary_path: str = "Briefs/_Running_Summary.md"
    registry_path: str = "Briefs/_Registry.md"


class GenerationConfig(BaseModel):
    model: str = "gpt-4o"
    temperature: float = Field(default=0.2, ge=0.0, le=2.0)
    max_tokens: int = Field(default=3000, gt=0)
    include_irac_by_default: bool = True
    include_counterarguments: bool = True


class PPTConfig(BaseModel):
    theme: str = "light"
    slide_title_size: int = 28
    body_font_size: int = 18


class DefaultsConfig(BaseModel):
    author: str = "Arshia"
    tags: list[str] = Field(default_factory=lambda: ["board-brief", "gc-brief"])


class Config(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    openai_api_key: str
    openai_base_url: Optional[str] = None

    obsidian: ObsidianConfig
    generation: GenerationConfig
    ppt: PPTConfig
    defaults: DefaultsConfig


def load_config(config_path: Path) -> Config:
    """Load configuration from YAML file and environment variables."""
    with open(config_path) as f:
        yaml_content = f.read()
        # Expand environment variables in YAML
        yaml_content = os.path.expandvars(yaml_content)
        config_dict = yaml.safe_load(yaml_content)

    return Config(**config_dict)

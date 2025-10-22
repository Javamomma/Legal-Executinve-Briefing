# Board GC Brief Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a production-ready Python CLI that converts bullet-point inputs into executive briefs (Markdown + PowerPoint) and maintains running summaries in an Obsidian vault.

**Architecture:** Plugin-based pipeline with core orchestration engine. Input plugins (CLI/file/stdin) → Generation plugin (OpenAI) → Rendering plugins (Markdown/PPT) → Storage plugins (Obsidian/SQLite). All async, Pydantic validation throughout.

**Tech Stack:** Python 3.11+, Typer, Rich, Pydantic, OpenAI API, python-pptx, Jinja2, aiosqlite, PyYAML

---

## Task 1: Project Foundation & Configuration

**Files:**
- Create: `pyproject.toml`
- Create: `.env.example`
- Create: `config.yaml`
- Create: `src/board_gc_brief/__init__.py`
- Create: `src/board_gc_brief/config.py`
- Create: `tests/conftest.py`

**Step 1: Write failing test for config loading**

Create `tests/test_config.py`:

```python
import pytest
from pathlib import Path
from board_gc_brief.config import Config, load_config

def test_load_config_from_yaml(tmp_path):
    config_file = tmp_path / "config.yaml"
    config_file.write_text("""
obsidian:
  vault_path: "/test/vault"
  briefs_root: "Briefs"
generation:
  model: "gpt-4o"
  temperature: 0.2
""")

    config = load_config(config_file, env_file=None)
    assert config.obsidian.vault_path == Path("/test/vault")
    assert config.generation.model == "gpt-4o"
    assert config.generation.temperature == 0.2

def test_config_with_env_override(tmp_path, monkeypatch):
    config_file = tmp_path / "config.yaml"
    config_file.write_text("obsidian:\n  vault_path: '/test/vault'")

    monkeypatch.setenv("OPENAI_API_KEY", "test-key-123")
    config = load_config(config_file, env_file=None)
    assert config.openai_api_key == "test-key-123"
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/test_config.py -v
```
Expected: FAIL with import errors

**Step 3: Create pyproject.toml**

```toml
[build-system]
requires = ["setuptools>=68.0", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "board-gc-brief"
version = "0.1.0"
description = "Generate executive briefs and PPT decks from bullet points"
requires-python = ">=3.11"
dependencies = [
    "typer>=0.12.0",
    "rich>=13.7.0",
    "pydantic>=2.6.0",
    "pydantic-settings>=2.2.0",
    "openai>=1.12.0",
    "python-pptx>=0.6.23",
    "jinja2>=3.1.3",
    "aiosqlite>=0.19.0",
    "pyyaml>=6.0.1",
    "python-dotenv>=1.0.0",
    "python-slugify>=8.0.4",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0.0",
    "pytest-asyncio>=0.23.0",
    "pytest-mock>=3.12.0",
]

[project.scripts]
board-gc-brief = "board_gc_brief.cli:app"

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
```

**Step 4: Create config.yaml template**

```yaml
obsidian:
  vault_path: "${HOME}/ObsidianVault"
  briefs_root: "Briefs"
  running_summary_path: "Briefs/_Running_Summary.md"
  registry_path: "Briefs/_Registry.md"

generation:
  model: "gpt-4o"
  temperature: 0.2
  max_tokens: 3000
  include_irac_by_default: true
  include_counterarguments: true

ppt:
  theme: "light"
  slide_title_size: 28
  body_font_size: 18

defaults:
  author: "Arshia"
  tags:
    - "board-brief"
    - "gc-brief"
```

**Step 5: Create .env.example**

```
OPENAI_API_KEY=your_openai_api_key_here
# OPENAI_BASE_URL=https://api.openai.com/v1  # Optional override
```

**Step 6: Implement config.py with Pydantic**

Create `src/board_gc_brief/config.py`:

```python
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


def load_config(config_path: Path, env_file: Optional[Path] = None) -> Config:
    """Load configuration from YAML file and environment variables."""
    with open(config_path) as f:
        yaml_content = f.read()
        # Expand environment variables in YAML
        yaml_content = os.path.expandvars(yaml_content)
        config_dict = yaml.safe_load(yaml_content)

    # Override env_file if provided
    if env_file:
        return Config(**config_dict, _env_file=str(env_file))

    return Config(**config_dict)
```

**Step 7: Create package __init__.py**

```python
"""Board GC Brief - Executive brief and PPT generator."""

__version__ = "0.1.0"
```

**Step 8: Create tests/conftest.py for shared fixtures**

```python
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
```

**Step 9: Run tests to verify they pass**

```bash
pip install -e ".[dev]"
pytest tests/test_config.py -v
```
Expected: PASS

**Step 10: Commit**

```bash
git init
git add .
git commit -m "feat: project foundation with config loading

- Add pyproject.toml with dependencies
- Implement Pydantic config with YAML + env support
- Add config.yaml template and .env.example
- Add tests for config loading"
```

---

## Task 2: Domain Models

**Files:**
- Create: `src/board_gc_brief/models.py`
- Create: `tests/test_models.py`

**Step 1: Write failing tests for domain models**

Create `tests/test_models.py`:

```python
import pytest
from datetime import datetime
from board_gc_brief.models import BriefInput, Brief, Option, Risk, IRACAnalysis


def test_brief_input_validation():
    # Valid input
    input_data = BriefInput(
        topic="Budget Reallocation",
        bullets=["Point 1", "Point 2"],
        author="Test"
    )
    assert input_data.topic == "Budget Reallocation"
    assert len(input_data.bullets) == 2

    # Invalid: topic too short
    with pytest.raises(ValueError):
        BriefInput(topic="Hi", bullets=["Point"])

    # Invalid: no bullets
    with pytest.raises(ValueError):
        BriefInput(topic="Valid Topic", bullets=[])


def test_option_model():
    opt = Option(
        title="Option A",
        description="Do this thing",
        pros=["Pro 1", "Pro 2"],
        cons=["Con 1"]
    )
    assert opt.title == "Option A"
    assert len(opt.pros) == 2


def test_risk_model():
    risk = Risk(
        description="Market volatility",
        mitigation="Hedge positions",
        severity="high"
    )
    assert risk.severity == "high"

    # Invalid severity
    with pytest.raises(ValueError):
        Risk(description="Test", mitigation="Test", severity="critical")


def test_irac_analysis():
    irac = IRACAnalysis(
        issue="Contract validity",
        rule="UCC Article 2",
        application="Facts show...",
        conclusion="Contract is enforceable"
    )
    assert irac.issue == "Contract validity"


def test_brief_model():
    brief = Brief(
        topic="Test Topic",
        bluf="Bottom line up front",
        options=[
            Option(title="A", description="Desc", pros=["P1"], cons=["C1"])
        ],
        risks=[
            Risk(description="R1", mitigation="M1", severity="low")
        ],
        suggested_ask="Approve option A",
        author="Test",
        tags=["test"],
        created_at=datetime.now(),
        version=1,
        brief_id="test-123"
    )
    assert brief.topic == "Test Topic"
    assert len(brief.options) == 1
    assert brief.irac is None  # Optional field
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/test_models.py -v
```
Expected: FAIL with import errors

**Step 3: Implement domain models**

Create `src/board_gc_brief/models.py`:

```python
from datetime import datetime
from typing import Optional, Literal
from pydantic import BaseModel, Field
from uuid import uuid4


class BriefInput(BaseModel):
    """Validated input from any source."""
    topic: str = Field(..., min_length=5, max_length=500)
    bullets: list[str] = Field(..., min_length=1)
    author: str = "Arshia"
    tags: list[str] = Field(default_factory=lambda: ["board-brief", "gc-brief"])
    include_irac: Optional[bool] = None  # None = AI decides
    include_counterarguments: bool = True
    metadata: dict = Field(default_factory=dict)


class Option(BaseModel):
    """A decision option with pros/cons."""
    title: str
    description: str
    pros: list[str]
    cons: list[str]


class Risk(BaseModel):
    """Risk with mitigation."""
    description: str
    mitigation: str
    severity: Literal["low", "medium", "high"]


class IRACAnalysis(BaseModel):
    """Legal analysis structure."""
    issue: str
    rule: str
    application: str
    conclusion: str


class Brief(BaseModel):
    """Generated brief content."""
    topic: str
    bluf: str  # Bottom Line Up Front
    options: list[Option]
    risks: list[Risk]
    suggested_ask: str
    irac: Optional[IRACAnalysis] = None

    # Metadata
    author: str
    tags: list[str]
    created_at: datetime
    version: int = 1
    brief_id: str = Field(default_factory=lambda: str(uuid4()))
```

**Step 4: Run tests to verify they pass**

```bash
pytest tests/test_models.py -v
```
Expected: PASS

**Step 5: Commit**

```bash
git add src/board_gc_brief/models.py tests/test_models.py
git commit -m "feat: add domain models with Pydantic validation

- BriefInput with validation
- Brief, Option, Risk, IRACAnalysis models
- Comprehensive tests for all models"
```

---

## Task 3: Plugin Interfaces & Registry

**Files:**
- Create: `src/board_gc_brief/core/__init__.py`
- Create: `src/board_gc_brief/core/interfaces.py`
- Create: `src/board_gc_brief/core/registry.py`
- Create: `tests/test_registry.py`

**Step 1: Write failing test for plugin registry**

Create `tests/test_registry.py`:

```python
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
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/test_registry.py -v
```
Expected: FAIL with import errors

**Step 3: Implement plugin interfaces**

Create `src/board_gc_brief/core/interfaces.py`:

```python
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
```

**Step 4: Implement plugin registry**

Create `src/board_gc_brief/core/registry.py`:

```python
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
```

Create `src/board_gc_brief/core/__init__.py`:

```python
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
```

**Step 5: Run tests to verify they pass**

```bash
pytest tests/test_registry.py -v
```
Expected: PASS

**Step 6: Commit**

```bash
git add src/board_gc_brief/core/ tests/test_registry.py
git commit -m "feat: add plugin interfaces and registry system

- Define ABC interfaces for all plugin types
- Implement PluginRegistry with decorator support
- Add tests for registration and retrieval"
```

---

## Task 4: Timezone Utilities

**Files:**
- Create: `src/board_gc_brief/utils/__init__.py`
- Create: `src/board_gc_brief/utils/timezone.py`
- Create: `tests/test_timezone.py`

**Step 1: Write failing test for timezone utilities**

Create `tests/test_timezone.py`:

```python
import pytest
from datetime import datetime
from zoneinfo import ZoneInfo
from board_gc_brief.utils.timezone import (
    get_chicago_time,
    format_date,
    format_iso_timestamp,
    parse_iso_timestamp,
)


def test_get_chicago_time():
    now = get_chicago_time()
    assert now.tzinfo == ZoneInfo("America/Chicago")


def test_format_date():
    dt = datetime(2025, 10, 22, 15, 30, tzinfo=ZoneInfo("America/Chicago"))
    assert format_date(dt) == "2025-10-22"


def test_format_iso_timestamp():
    dt = datetime(2025, 10, 22, 15, 30, 45, tzinfo=ZoneInfo("America/Chicago"))
    iso = format_iso_timestamp(dt)
    assert iso.startswith("2025-10-22T15:30:45")
    assert "-05:00" in iso or "-06:00" in iso  # CST or CDT


def test_parse_iso_timestamp():
    iso = "2025-10-22T15:30:45-05:00"
    dt = parse_iso_timestamp(iso)
    assert dt.year == 2025
    assert dt.month == 10
    assert dt.day == 22
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/test_timezone.py -v
```
Expected: FAIL with import errors

**Step 3: Implement timezone utilities**

Create `src/board_gc_brief/utils/timezone.py`:

```python
from datetime import datetime
from zoneinfo import ZoneInfo

CHICAGO_TZ = ZoneInfo("America/Chicago")


def get_chicago_time() -> datetime:
    """Get current time in America/Chicago timezone."""
    return datetime.now(CHICAGO_TZ)


def format_date(dt: datetime) -> str:
    """Format datetime as YYYY-MM-DD."""
    return dt.strftime("%Y-%m-%d")


def format_iso_timestamp(dt: datetime) -> str:
    """Format datetime as ISO8601 string."""
    return dt.isoformat()


def parse_iso_timestamp(iso_string: str) -> datetime:
    """Parse ISO8601 string to datetime."""
    return datetime.fromisoformat(iso_string)
```

Create `src/board_gc_brief/utils/__init__.py`:

```python
"""Utility functions for the application."""

from board_gc_brief.utils.timezone import (
    get_chicago_time,
    format_date,
    format_iso_timestamp,
    parse_iso_timestamp,
    CHICAGO_TZ,
)

__all__ = [
    "get_chicago_time",
    "format_date",
    "format_iso_timestamp",
    "parse_iso_timestamp",
    "CHICAGO_TZ",
]
```

**Step 4: Run tests to verify they pass**

```bash
pytest tests/test_timezone.py -v
```
Expected: PASS

**Step 5: Commit**

```bash
git add src/board_gc_brief/utils/ tests/test_timezone.py
git commit -m "feat: add timezone utilities for America/Chicago

- get_chicago_time() for current time
- format_date() and format_iso_timestamp()
- parse_iso_timestamp() for deserialization"
```

---

## Task 5: SQLite Storage Plugin

**Files:**
- Create: `src/board_gc_brief/plugins/__init__.py`
- Create: `src/board_gc_brief/plugins/storage/__init__.py`
- Create: `src/board_gc_brief/plugins/storage/sqlite_tracker.py`
- Create: `tests/test_sqlite_tracker.py`

**Step 1: Write failing test for SQLite tracker**

Create `tests/test_sqlite_tracker.py`:

```python
import pytest
from pathlib import Path
from datetime import datetime
from board_gc_brief.plugins.storage.sqlite_tracker import SQLiteTracker
from board_gc_brief.models import Brief, Option, Risk
from board_gc_brief.utils import get_chicago_time


@pytest.fixture
async def tracker(tmp_path):
    db_path = tmp_path / "test.db"
    tracker = SQLiteTracker(db_path)
    await tracker.initialize()
    yield tracker
    await tracker.close()


@pytest.mark.asyncio
async def test_initialize_creates_tables(tracker):
    # Should not raise, tables should exist
    result = await tracker._execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    )
    table_names = [row[0] for row in result]
    assert "briefs" in table_names
    assert "brief_versions" in table_names
    assert "generation_metrics" in table_names


@pytest.mark.asyncio
async def test_check_duplicate_topic(tracker):
    # No duplicate initially
    duplicate = await tracker.check_duplicate_topic("New Topic")
    assert duplicate is None

    # Create a brief
    await tracker.save_brief(
        brief_id="test-123",
        topic="Existing Topic",
        author="Test",
        markdown_path="/path/to/brief.md",
        pptx_path="/path/to/brief.pptx",
        tags=["test"],
        version=1,
    )

    # Now it's a duplicate
    duplicate = await tracker.check_duplicate_topic("Existing Topic")
    assert duplicate is not None
    assert duplicate["topic"] == "Existing Topic"


@pytest.mark.asyncio
async def test_save_and_retrieve_brief(tracker):
    brief_id = "test-456"
    await tracker.save_brief(
        brief_id=brief_id,
        topic="Test Topic",
        author="Arshia",
        markdown_path="/vault/brief.md",
        pptx_path="/vault/brief.pptx",
        tags=["board-brief"],
        version=1,
    )

    brief = await tracker.get_brief(brief_id)
    assert brief["brief_id"] == brief_id
    assert brief["topic"] == "Test Topic"
    assert brief["author"] == "Arshia"


@pytest.mark.asyncio
async def test_log_generation_metrics(tracker):
    metrics = {
        "brief_id": "test-789",
        "model": "gpt-4o",
        "prompt_tokens": 500,
        "completion_tokens": 1500,
        "total_tokens": 2000,
        "cost_estimate": 0.05,
        "generation_time_seconds": 3.5,
        "irac_included": True,
    }

    await tracker.log_metrics(**metrics)

    # Verify metrics were saved
    result = await tracker._execute(
        "SELECT * FROM generation_metrics WHERE brief_id = ?",
        ("test-789",)
    )
    assert len(result) == 1
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/test_sqlite_tracker.py -v
```
Expected: FAIL with import errors

**Step 3: Implement SQLite tracker**

Create `src/board_gc_brief/plugins/storage/sqlite_tracker.py`:

```python
import aiosqlite
import json
from pathlib import Path
from typing import Optional
from board_gc_brief.utils import get_chicago_time, format_iso_timestamp


class SQLiteTracker:
    """Track brief metadata and generation metrics in SQLite."""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self._conn: Optional[aiosqlite.Connection] = None

    async def initialize(self) -> None:
        """Initialize database and create tables."""
        self._conn = await aiosqlite.connect(self.db_path)
        await self._create_tables()

    async def close(self) -> None:
        """Close database connection."""
        if self._conn:
            await self._conn.close()

    async def _create_tables(self) -> None:
        """Create database schema."""
        await self._conn.executescript("""
            CREATE TABLE IF NOT EXISTS briefs (
                brief_id TEXT PRIMARY KEY,
                topic TEXT NOT NULL,
                author TEXT NOT NULL,
                created_at TEXT NOT NULL,
                version INTEGER NOT NULL DEFAULT 1,
                status TEXT DEFAULT 'active',
                markdown_path TEXT NOT NULL,
                pptx_path TEXT NOT NULL,
                tags TEXT,
                UNIQUE(topic, version)
            );

            CREATE TABLE IF NOT EXISTS brief_versions (
                version_id INTEGER PRIMARY KEY AUTOINCREMENT,
                brief_id TEXT NOT NULL,
                topic TEXT NOT NULL,
                version INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                author TEXT NOT NULL,
                input_bullets TEXT,
                markdown_path TEXT,
                pptx_path TEXT,
                parent_version_id INTEGER,
                FOREIGN KEY(brief_id) REFERENCES briefs(brief_id),
                FOREIGN KEY(parent_version_id) REFERENCES brief_versions(version_id)
            );

            CREATE TABLE IF NOT EXISTS generation_metrics (
                metric_id INTEGER PRIMARY KEY AUTOINCREMENT,
                brief_id TEXT NOT NULL,
                model TEXT NOT NULL,
                prompt_tokens INTEGER,
                completion_tokens INTEGER,
                total_tokens INTEGER,
                cost_estimate REAL,
                generation_time_seconds REAL,
                irac_included BOOLEAN,
                created_at TEXT NOT NULL,
                FOREIGN KEY(brief_id) REFERENCES briefs(brief_id)
            );

            CREATE INDEX IF NOT EXISTS idx_briefs_topic ON briefs(topic);
            CREATE INDEX IF NOT EXISTS idx_briefs_created ON briefs(created_at DESC);
            CREATE INDEX IF NOT EXISTS idx_versions_brief ON brief_versions(brief_id);
            CREATE INDEX IF NOT EXISTS idx_metrics_brief ON generation_metrics(brief_id);
        """)
        await self._conn.commit()

    async def check_duplicate_topic(self, topic: str) -> Optional[dict]:
        """Check if topic already exists. Returns brief metadata if found."""
        cursor = await self._conn.execute(
            "SELECT * FROM briefs WHERE topic = ? AND status = 'active'",
            (topic,)
        )
        row = await cursor.fetchone()
        if row:
            return {
                "brief_id": row[0],
                "topic": row[1],
                "author": row[2],
                "created_at": row[3],
                "version": row[4],
                "status": row[5],
            }
        return None

    async def save_brief(
        self,
        brief_id: str,
        topic: str,
        author: str,
        markdown_path: str,
        pptx_path: str,
        tags: list[str],
        version: int = 1,
    ) -> None:
        """Save brief metadata."""
        created_at = format_iso_timestamp(get_chicago_time())
        await self._conn.execute(
            """INSERT INTO briefs
               (brief_id, topic, author, created_at, version, markdown_path, pptx_path, tags)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (brief_id, topic, author, created_at, version, markdown_path, pptx_path, json.dumps(tags))
        )
        await self._conn.commit()

    async def get_brief(self, brief_id: str) -> Optional[dict]:
        """Retrieve brief by ID."""
        cursor = await self._conn.execute(
            "SELECT * FROM briefs WHERE brief_id = ?",
            (brief_id,)
        )
        row = await cursor.fetchone()
        if row:
            return {
                "brief_id": row[0],
                "topic": row[1],
                "author": row[2],
                "created_at": row[3],
                "version": row[4],
                "status": row[5],
                "markdown_path": row[6],
                "pptx_path": row[7],
                "tags": json.loads(row[8]) if row[8] else [],
            }
        return None

    async def log_metrics(
        self,
        brief_id: str,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        total_tokens: int,
        cost_estimate: float,
        generation_time_seconds: float,
        irac_included: bool,
    ) -> None:
        """Log generation metrics."""
        created_at = format_iso_timestamp(get_chicago_time())
        await self._conn.execute(
            """INSERT INTO generation_metrics
               (brief_id, model, prompt_tokens, completion_tokens, total_tokens,
                cost_estimate, generation_time_seconds, irac_included, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (brief_id, model, prompt_tokens, completion_tokens, total_tokens,
             cost_estimate, generation_time_seconds, irac_included, created_at)
        )
        await self._conn.commit()

    async def _execute(self, query: str, params: tuple = ()) -> list:
        """Execute query and return all results."""
        cursor = await self._conn.execute(query, params)
        return await cursor.fetchall()
```

Create `src/board_gc_brief/plugins/storage/__init__.py`:

```python
"""Storage plugins for persisting briefs."""
```

Create `src/board_gc_brief/plugins/__init__.py`:

```python
"""Plugins for input, generation, rendering, and storage."""
```

**Step 4: Run tests to verify they pass**

```bash
pytest tests/test_sqlite_tracker.py -v
```
Expected: PASS

**Step 5: Commit**

```bash
git add src/board_gc_brief/plugins/ tests/test_sqlite_tracker.py
git commit -m "feat: add SQLite tracker for brief metadata

- Create schema with briefs, brief_versions, generation_metrics
- Implement check_duplicate_topic for conflict detection
- Add save_brief and log_metrics methods
- Comprehensive async tests"
```

---

## Task 6: Jinja2 Templates

**Files:**
- Create: `src/board_gc_brief/templates/brief_prompt.jinja2`
- Create: `src/board_gc_brief/templates/markdown.jinja2`
- Create: `src/board_gc_brief/templates/irac_detection.jinja2`

**Step 1: Create OpenAI prompt template**

Create `src/board_gc_brief/templates/brief_prompt.jinja2`:

```jinja2
You are an executive brief writer for board-level decision makers. Your output must be clear, balanced, and decision-enabling.

TOPIC: {{ topic }}

INPUT BULLETS:
{% for bullet in bullets %}
- {{ bullet }}
{% endfor %}

Generate an executive brief with the following structure:

1. **BLUF (Bottom Line Up Front)**: 2-3 sentences summarizing the key issue and recommended action.

2. **Options**: Provide 2-4 actionable options. For each option:
   - Title: Clear, concise name
   - Description: 1-2 sentences explaining the approach
   - Pros: 2-4 advantages
   - Cons: 2-4 disadvantages{% if include_counterarguments %} (include counterarguments to show balanced analysis){% endif %}

3. **Risks**: Identify 2-5 key risks. For each risk:
   - Description: What could go wrong
   - Mitigation: How to address or reduce the risk
   - Severity: low, medium, or high

4. **Suggested Ask**: A specific, actionable recommendation (1-2 sentences).

{% if include_irac %}
5. **IRAC Legal Analysis**:
   - Issue: The legal question at stake
   - Rule: The applicable legal principle or statute
   - Application: How the rule applies to these facts
   - Conclusion: The legal outcome or recommendation
{% endif %}

**Tone**: Board-ready, balanced, decision-enabling. Avoid jargon. Use concrete language.

Return your response as valid JSON matching this exact structure:
{
  "bluf": "string",
  "options": [
    {
      "title": "string",
      "description": "string",
      "pros": ["string"],
      "cons": ["string"]
    }
  ],
  "risks": [
    {
      "description": "string",
      "mitigation": "string",
      "severity": "low|medium|high"
    }
  ],
  "suggested_ask": "string"{% if include_irac %},
  "irac": {
    "issue": "string",
    "rule": "string",
    "application": "string",
    "conclusion": "string"
  }{% endif %}
}
```

**Step 2: Create IRAC detection prompt**

Create `src/board_gc_brief/templates/irac_detection.jinja2`:

```jinja2
Analyze the following topic and bullet points. Determine if this brief requires legal analysis (IRAC format).

TOPIC: {{ topic }}

BULLETS:
{% for bullet in bullets %}
- {{ bullet }}
{% endfor %}

Does this topic involve legal issues such as contracts, liability, compliance, regulations, intellectual property, employment law, or other legal matters that would benefit from IRAC analysis?

Respond with ONLY "YES" or "NO".
```

**Step 3: Create markdown output template**

Create `src/board_gc_brief/templates/markdown.jinja2`:

```markdown
---
title: "{{ brief.topic }}"
brief_id: "{{ brief.brief_id }}"
author: "{{ brief.author }}"
created: "{{ brief.created_at.isoformat() }}"
tags: {{ brief.tags | tojson }}
version: {{ brief.version }}
status: "active"
---

# {{ brief.topic }}

## BLUF (Bottom Line Up Front)

{{ brief.bluf }}

## Options

{% for option in brief.options %}
### {{ loop.index }}. {{ option.title }}

{{ option.description }}

**Pros:**
{% for pro in option.pros %}
- {{ pro }}
{% endfor %}

**Cons:**
{% for con in option.cons %}
- {{ con }}
{% endfor %}

{% endfor %}

## Risks & Mitigations

{% for risk in brief.risks %}
### {{ loop.index }}. {{ risk.description }}

- **Severity**: {{ risk.severity | upper }}
- **Mitigation**: {{ risk.mitigation }}

{% endfor %}

## Suggested Ask

{{ brief.suggested_ask }}

{% if brief.irac %}

## Legal Analysis (IRAC)

### Issue
{{ brief.irac.issue }}

### Rule
{{ brief.irac.rule }}

### Application
{{ brief.irac.application }}

### Conclusion
{{ brief.irac.conclusion }}

{% endif %}

---

*Generated by board-gc-brief on {{ brief.created_at.strftime('%Y-%m-%d at %H:%M %Z') }}*
```

**Step 4: Commit**

```bash
git add src/board_gc_brief/templates/
git commit -m "feat: add Jinja2 templates for prompts and markdown

- brief_prompt.jinja2 for OpenAI system prompt
- irac_detection.jinja2 for auto-detecting legal analysis need
- markdown.jinja2 for rendering brief to Obsidian format"
```

---

## Task 7: OpenAI Generator Plugin

**Files:**
- Create: `src/board_gc_brief/plugins/generation/__init__.py`
- Create: `src/board_gc_brief/plugins/generation/openai_generator.py`
- Create: `tests/test_openai_generator.py`

**Step 1: Write failing test for OpenAI generator**

Create `tests/test_openai_generator.py`:

```python
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from pathlib import Path
from board_gc_brief.plugins.generation.openai_generator import OpenAIGeneratorPlugin
from board_gc_brief.models import BriefInput, Brief
from board_gc_brief.config import Config


@pytest.fixture
def mock_config(tmp_path):
    """Create a mock config for testing."""
    config_data = {
        "openai_api_key": "test-key",
        "openai_base_url": None,
        "obsidian": {"vault_path": tmp_path},
        "generation": {
            "model": "gpt-4o",
            "temperature": 0.2,
            "max_tokens": 3000,
            "include_irac_by_default": False,
            "include_counterarguments": True,
        },
        "ppt": {"theme": "light", "slide_title_size": 28, "body_font_size": 18},
        "defaults": {"author": "Test", "tags": ["test"]},
    }
    return Config(**config_data)


@pytest.mark.asyncio
async def test_should_include_irac_auto_detect(mock_config):
    generator = OpenAIGeneratorPlugin(mock_config)

    brief_input = BriefInput(
        topic="Contract Review for Vendor Agreement",
        bullets=["Review terms", "Assess liability"],
        include_irac=None,  # Let AI decide
    )

    # Mock the OpenAI API call for IRAC detection
    with patch.object(generator.client.chat.completions, "create", new_callable=AsyncMock) as mock_create:
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="YES"))]
        mock_create.return_value = mock_response

        result = await generator._should_include_irac(brief_input)
        assert result is True


@pytest.mark.asyncio
async def test_generate_brief(mock_config):
    generator = OpenAIGeneratorPlugin(mock_config)

    brief_input = BriefInput(
        topic="Test Topic",
        bullets=["Bullet 1", "Bullet 2"],
        include_irac=False,
    )

    # Mock OpenAI response
    mock_brief_json = {
        "bluf": "Test BLUF",
        "options": [
            {
                "title": "Option A",
                "description": "Do this",
                "pros": ["Pro 1"],
                "cons": ["Con 1"]
            }
        ],
        "risks": [
            {
                "description": "Risk 1",
                "mitigation": "Mitigate 1",
                "severity": "low"
            }
        ],
        "suggested_ask": "Approve option A"
    }

    with patch.object(generator.client.chat.completions, "create", new_callable=AsyncMock) as mock_create:
        import json
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content=json.dumps(mock_brief_json)))]
        mock_response.usage = MagicMock(
            prompt_tokens=500,
            completion_tokens=1500,
            total_tokens=2000
        )
        mock_create.return_value = mock_response

        brief = await generator.generate(brief_input)

        assert brief.topic == "Test Topic"
        assert brief.bluf == "Test BLUF"
        assert len(brief.options) == 1
        assert brief.author == brief_input.author
        assert brief.brief_id is not None
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/test_openai_generator.py -v
```
Expected: FAIL with import errors

**Step 3: Implement OpenAI generator plugin**

Create `src/board_gc_brief/plugins/generation/openai_generator.py`:

```python
import json
import time
from pathlib import Path
from openai import AsyncOpenAI
from jinja2 import Environment, FileSystemLoader
from board_gc_brief.core.interfaces import BriefGeneratorPlugin
from board_gc_brief.core.registry import register_plugin, PluginType
from board_gc_brief.models import BriefInput, Brief
from board_gc_brief.config import Config
from board_gc_brief.utils import get_chicago_time


@register_plugin(PluginType.GENERATOR, "openai")
class OpenAIGeneratorPlugin(BriefGeneratorPlugin):
    """Generate briefs using OpenAI API."""

    def __init__(self, config: Config):
        self.config = config
        self.client = AsyncOpenAI(
            api_key=config.openai_api_key,
            base_url=config.openai_base_url,
        )

        # Load Jinja2 templates
        template_dir = Path(__file__).parent.parent.parent / "templates"
        self.jinja_env = Environment(loader=FileSystemLoader(template_dir))
        self.metrics = {}

    async def generate(self, input_data: BriefInput) -> Brief:
        """Generate brief from input using OpenAI."""
        start_time = time.time()

        # Step 1: Determine if IRAC needed
        if input_data.include_irac is None:
            input_data.include_irac = await self._should_include_irac(input_data)

        # Step 2: Build prompt
        prompt = self._build_prompt(input_data)

        # Step 3: Call OpenAI
        response = await self.client.chat.completions.create(
            model=self.config.generation.model,
            temperature=self.config.generation.temperature,
            max_tokens=self.config.generation.max_tokens,
            messages=[
                {"role": "system", "content": "You are an executive brief writer for board-level decision makers."},
                {"role": "user", "content": prompt}
            ],
        )

        # Step 4: Parse response
        brief_data = json.loads(response.choices[0].message.content)

        # Step 5: Create Brief model with metadata
        brief = Brief(
            topic=input_data.topic,
            author=input_data.author,
            tags=input_data.tags,
            created_at=get_chicago_time(),
            **brief_data
        )

        # Step 6: Store metrics
        generation_time = time.time() - start_time
        self.metrics = {
            "prompt_tokens": response.usage.prompt_tokens,
            "completion_tokens": response.usage.completion_tokens,
            "total_tokens": response.usage.total_tokens,
            "generation_time_seconds": generation_time,
            "irac_included": brief.irac is not None,
            "model": self.config.generation.model,
        }

        return brief

    async def _should_include_irac(self, input_data: BriefInput) -> bool:
        """Auto-detect if IRAC analysis is needed."""
        try:
            template = self.jinja_env.get_template("irac_detection.jinja2")
            prompt = template.render(
                topic=input_data.topic,
                bullets=input_data.bullets
            )

            response = await self.client.chat.completions.create(
                model=self.config.generation.model,
                temperature=0.0,
                max_tokens=10,
                messages=[
                    {"role": "system", "content": "You are a legal analysis classifier."},
                    {"role": "user", "content": prompt}
                ],
            )

            answer = response.choices[0].message.content.strip().upper()
            return answer == "YES"

        except Exception:
            # Fall back to config default
            return self.config.generation.include_irac_by_default

    def _build_prompt(self, input_data: BriefInput) -> str:
        """Build prompt from template."""
        template = self.jinja_env.get_template("brief_prompt.jinja2")
        return template.render(
            topic=input_data.topic,
            bullets=input_data.bullets,
            include_irac=input_data.include_irac,
            include_counterarguments=input_data.include_counterarguments,
        )

    def get_last_metrics(self) -> dict:
        """Get metrics from last generation."""
        return self.metrics
```

Create `src/board_gc_brief/plugins/generation/__init__.py`:

```python
"""Generation plugins for creating brief content."""
```

**Step 4: Run tests to verify they pass**

```bash
pytest tests/test_openai_generator.py -v
```
Expected: PASS

**Step 5: Commit**

```bash
git add src/board_gc_brief/plugins/generation/ tests/test_openai_generator.py
git commit -m "feat: add OpenAI generator plugin with IRAC auto-detection

- Implement BriefGeneratorPlugin with OpenAI API
- Auto-detect IRAC necessity with lightweight API call
- Use Jinja2 templates for prompt generation
- Track generation metrics (tokens, time, cost)"
```

---

## Task 8: Input Plugins (CLI, File, Stdin)

**Files:**
- Create: `src/board_gc_brief/plugins/input/__init__.py`
- Create: `src/board_gc_brief/plugins/input/cli_input.py`
- Create: `src/board_gc_brief/plugins/input/file_input.py`
- Create: `src/board_gc_brief/plugins/input/stdin_input.py`
- Create: `tests/test_input_plugins.py`

**Step 1: Write failing tests for input plugins**

Create `tests/test_input_plugins.py`:

```python
import pytest
import sys
from io import StringIO
from pathlib import Path
from unittest.mock import patch
from board_gc_brief.plugins.input.cli_input import CLIInputPlugin
from board_gc_brief.plugins.input.file_input import FileInputPlugin
from board_gc_brief.plugins.input.stdin_input import StdinInputPlugin
from board_gc_brief.config import Config


@pytest.fixture
def mock_config(tmp_path):
    return Config(
        openai_api_key="test",
        obsidian={"vault_path": tmp_path},
        generation={"model": "gpt-4o", "temperature": 0.2},
        ppt={"theme": "light", "slide_title_size": 28, "body_font_size": 18},
        defaults={"author": "Test", "tags": ["test"]},
    )


@pytest.mark.asyncio
async def test_file_input_yaml(tmp_path, mock_config):
    input_file = tmp_path / "input.yaml"
    input_file.write_text("""
topic: Test Topic
bullets:
  - Bullet 1
  - Bullet 2
author: TestAuthor
""")

    plugin = FileInputPlugin(mock_config, input_file)
    assert plugin.can_handle() is True

    brief_input = await plugin.parse()
    assert brief_input.topic == "Test Topic"
    assert len(brief_input.bullets) == 2
    assert brief_input.author == "TestAuthor"


@pytest.mark.asyncio
async def test_stdin_input(mock_config):
    yaml_content = """
topic: Stdin Topic
bullets:
  - Point A
  - Point B
"""

    with patch('sys.stdin', StringIO(yaml_content)):
        plugin = StdinInputPlugin(mock_config)
        brief_input = await plugin.parse()

        assert brief_input.topic == "Stdin Topic"
        assert len(brief_input.bullets) == 2
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/test_input_plugins.py -v
```
Expected: FAIL with import errors

**Step 3: Implement file input plugin**

Create `src/board_gc_brief/plugins/input/file_input.py`:

```python
import yaml
import json
from pathlib import Path
from board_gc_brief.core.interfaces import InputParserPlugin
from board_gc_brief.core.registry import register_plugin, PluginType
from board_gc_brief.models import BriefInput
from board_gc_brief.config import Config


@register_plugin(PluginType.INPUT, "file")
class FileInputPlugin(InputParserPlugin):
    """Parse input from YAML or JSON file."""

    def __init__(self, config: Config, file_path: Path):
        self.config = config
        self.file_path = Path(file_path)

    def can_handle(self) -> bool:
        """Check if file exists and has valid extension."""
        return (
            self.file_path.exists()
            and self.file_path.suffix in ['.yaml', '.yml', '.json']
        )

    async def parse(self) -> BriefInput:
        """Parse file and return BriefInput."""
        content = self.file_path.read_text()

        if self.file_path.suffix == '.json':
            data = json.loads(content)
        else:  # YAML
            data = yaml.safe_load(content)

        # Apply defaults from config if not specified
        if 'author' not in data:
            data['author'] = self.config.defaults.author
        if 'tags' not in data:
            data['tags'] = self.config.defaults.tags

        return BriefInput(**data)
```

**Step 4: Implement stdin input plugin**

Create `src/board_gc_brief/plugins/input/stdin_input.py`:

```python
import sys
import yaml
from board_gc_brief.core.interfaces import InputParserPlugin
from board_gc_brief.core.registry import register_plugin, PluginType
from board_gc_brief.models import BriefInput
from board_gc_brief.config import Config


@register_plugin(PluginType.INPUT, "stdin")
class StdinInputPlugin(InputParserPlugin):
    """Parse input from stdin (YAML format)."""

    def __init__(self, config: Config):
        self.config = config

    def can_handle(self) -> bool:
        """Always can handle stdin."""
        return True

    async def parse(self) -> BriefInput:
        """Read from stdin and parse as YAML."""
        content = sys.stdin.read()
        data = yaml.safe_load(content)

        # Apply defaults
        if 'author' not in data:
            data['author'] = self.config.defaults.author
        if 'tags' not in data:
            data['tags'] = self.config.defaults.tags

        return BriefInput(**data)
```

**Step 5: Implement CLI input plugin**

Create `src/board_gc_brief/plugins/input/cli_input.py`:

```python
from typing import Optional
from rich.console import Console
from rich.prompt import Prompt, Confirm
from board_gc_brief.core.interfaces import InputParserPlugin
from board_gc_brief.core.registry import register_plugin, PluginType
from board_gc_brief.models import BriefInput
from board_gc_brief.config import Config


@register_plugin(PluginType.INPUT, "cli")
class CLIInputPlugin(InputParserPlugin):
    """Parse input interactively from CLI prompts."""

    def __init__(self, config: Config, topic: Optional[str] = None):
        self.config = config
        self.topic = topic
        self.console = Console()

    def can_handle(self) -> bool:
        """Always can handle CLI input."""
        return True

    async def parse(self) -> BriefInput:
        """Prompt user for input interactively."""
        self.console.print("\n[bold]Create New Brief[/bold]\n")

        # Get topic
        if not self.topic:
            self.topic = Prompt.ask("Topic")

        # Get bullets
        self.console.print("\n[dim]Enter bullet points (empty line to finish):[/dim]")
        bullets = []
        while True:
            bullet = Prompt.ask(f"  Bullet {len(bullets) + 1}", default="")
            if not bullet:
                break
            bullets.append(bullet)

        # Get optional overrides
        author = Prompt.ask("Author", default=self.config.defaults.author)

        # Ask about IRAC
        self.console.print("\n[dim]Let AI auto-detect if legal analysis is needed? (or specify now)[/dim]")
        irac_choice = Prompt.ask(
            "Include legal analysis (IRAC)?",
            choices=["auto", "yes", "no"],
            default="auto"
        )

        include_irac = None if irac_choice == "auto" else (irac_choice == "yes")

        return BriefInput(
            topic=self.topic,
            bullets=bullets,
            author=author,
            tags=self.config.defaults.tags.copy(),
            include_irac=include_irac,
        )
```

Create `src/board_gc_brief/plugins/input/__init__.py`:

```python
"""Input parser plugins."""
```

**Step 6: Run tests to verify they pass**

```bash
pytest tests/test_input_plugins.py -v
```
Expected: PASS

**Step 7: Commit**

```bash
git add src/board_gc_brief/plugins/input/ tests/test_input_plugins.py
git commit -m "feat: add input plugins for CLI, file, and stdin

- FileInputPlugin supports YAML and JSON
- StdinInputPlugin reads YAML from stdin
- CLIInputPlugin with Rich prompts for interactive input
- Apply config defaults when not specified"
```

---

## Task 9: Markdown Renderer Plugin

**Files:**
- Create: `src/board_gc_brief/plugins/rendering/__init__.py`
- Create: `src/board_gc_brief/plugins/rendering/markdown_renderer.py`
- Create: `tests/test_markdown_renderer.py`

**Step 1: Write failing test**

Create `tests/test_markdown_renderer.py`:

```python
import pytest
from pathlib import Path
from datetime import datetime
from board_gc_brief.plugins.rendering.markdown_renderer import MarkdownRendererPlugin
from board_gc_brief.models import Brief, Option, Risk
from board_gc_brief.config import Config


@pytest.fixture
def mock_config(tmp_path):
    return Config(
        openai_api_key="test",
        obsidian={"vault_path": tmp_path, "briefs_root": "Briefs"},
        generation={"model": "gpt-4o", "temperature": 0.2},
        ppt={"theme": "light", "slide_title_size": 28, "body_font_size": 18},
        defaults={"author": "Test", "tags": ["test"]},
    )


@pytest.fixture
def sample_brief():
    return Brief(
        topic="Test Brief",
        bluf="This is a test BLUF",
        options=[
            Option(
                title="Option A",
                description="First option",
                pros=["Pro 1", "Pro 2"],
                cons=["Con 1"]
            )
        ],
        risks=[
            Risk(description="Risk 1", mitigation="Mitigation 1", severity="medium")
        ],
        suggested_ask="Approve this",
        author="Test",
        tags=["test"],
        created_at=datetime(2025, 10, 22, 15, 30),
        version=1,
        brief_id="test-123"
    )


@pytest.mark.asyncio
async def test_render_markdown(mock_config, sample_brief, tmp_path):
    renderer = MarkdownRendererPlugin(mock_config)
    output_path = tmp_path / "output.md"

    result_path = await renderer.render(sample_brief, output_path)

    assert result_path.exists()
    content = result_path.read_text()

    # Check YAML frontmatter
    assert 'title: "Test Brief"' in content
    assert 'brief_id: "test-123"' in content

    # Check sections
    assert "## BLUF" in content
    assert "This is a test BLUF" in content
    assert "## Options" in content
    assert "Option A" in content
    assert "## Risks" in content
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/test_markdown_renderer.py -v
```
Expected: FAIL

**Step 3: Implement markdown renderer**

Create `src/board_gc_brief/plugins/rendering/markdown_renderer.py`:

```python
from pathlib import Path
from jinja2 import Environment, FileSystemLoader
from slugify import slugify
from board_gc_brief.core.interfaces import RendererPlugin
from board_gc_brief.core.registry import register_plugin, PluginType
from board_gc_brief.models import Brief
from board_gc_brief.config import Config
from board_gc_brief.utils import format_date


@register_plugin(PluginType.RENDERER, "markdown")
class MarkdownRendererPlugin(RendererPlugin):
    """Render brief to Markdown with YAML frontmatter."""

    def __init__(self, config: Config):
        self.config = config
        template_dir = Path(__file__).parent.parent.parent / "templates"
        self.jinja_env = Environment(loader=FileSystemLoader(template_dir))

    async def render(self, brief: Brief, output_path: Path) -> Path:
        """Render brief to markdown file."""
        # If output_path is just a filename, determine full path
        if not output_path.is_absolute():
            output_path = self._get_output_path(brief)

        # Ensure parent directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Render template
        template = self.jinja_env.get_template("markdown.jinja2")
        content = template.render(brief=brief)

        # Write file
        output_path.write_text(content, encoding="utf-8")

        return output_path

    def _get_output_path(self, brief: Brief) -> Path:
        """Generate output path: <vault>/Briefs/YYYY/YYYY-MM-DD-slug.md"""
        date_str = format_date(brief.created_at)
        year = brief.created_at.year
        slug = slugify(brief.topic)

        filename = f"{date_str}-{slug}.md"

        return (
            self.config.obsidian.vault_path
            / self.config.obsidian.briefs_root
            / str(year)
            / filename
        )
```

Create `src/board_gc_brief/plugins/rendering/__init__.py`:

```python
"""Rendering plugins for output formats."""
```

**Step 4: Run tests to verify they pass**

```bash
pytest tests/test_markdown_renderer.py -v
```
Expected: PASS

**Step 5: Commit**

```bash
git add src/board_gc_brief/plugins/rendering/ tests/test_markdown_renderer.py
git commit -m "feat: add markdown renderer with Jinja2 templates

- Render Brief to Markdown with YAML frontmatter
- Auto-generate file paths: <vault>/Briefs/YYYY/YYYY-MM-DD-slug.md
- Use slugify for URL-safe filenames"
```

---

## Task 10: PowerPoint Renderer Plugin

**Files:**
- Create: `src/board_gc_brief/plugins/rendering/ppt_renderer.py`
- Create: `tests/test_ppt_renderer.py`

**Step 1: Write failing test**

Create `tests/test_ppt_renderer.py`:

```python
import pytest
from pathlib import Path
from datetime import datetime
from pptx import Presentation
from board_gc_brief.plugins.rendering.ppt_renderer import PPTRendererPlugin
from board_gc_brief.models import Brief, Option, Risk
from board_gc_brief.config import Config


@pytest.fixture
def mock_config(tmp_path):
    return Config(
        openai_api_key="test",
        obsidian={"vault_path": tmp_path},
        generation={"model": "gpt-4o", "temperature": 0.2},
        ppt={"theme": "light", "slide_title_size": 28, "body_font_size": 18},
        defaults={"author": "Test", "tags": ["test"]},
    )


@pytest.fixture
def sample_brief():
    return Brief(
        topic="Test Brief",
        bluf="This is a test BLUF",
        options=[
            Option(
                title="Option A",
                description="First option",
                pros=["Pro 1"],
                cons=["Con 1"]
            )
        ],
        risks=[
            Risk(description="Risk 1", mitigation="Mitigation 1", severity="medium")
        ],
        suggested_ask="Approve this",
        author="Test",
        tags=["test"],
        created_at=datetime.now(),
        version=1,
        brief_id="test-123"
    )


@pytest.mark.asyncio
async def test_render_ppt(mock_config, sample_brief, tmp_path):
    renderer = PPTRendererPlugin(mock_config)
    output_path = tmp_path / "output.pptx"

    result_path = await renderer.render(sample_brief, output_path)

    assert result_path.exists()
    assert result_path.suffix == ".pptx"

    # Verify PowerPoint structure
    prs = Presentation(str(result_path))
    assert len(prs.slides) >= 3  # Title, Options, Risks at minimum
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/test_ppt_renderer.py -v
```
Expected: FAIL

**Step 3: Implement PowerPoint renderer**

Create `src/board_gc_brief/plugins/rendering/ppt_renderer.py`:

```python
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN
from board_gc_brief.core.interfaces import RendererPlugin
from board_gc_brief.core.registry import register_plugin, PluginType
from board_gc_brief.models import Brief
from board_gc_brief.config import Config


@register_plugin(PluginType.RENDERER, "ppt")
class PPTRendererPlugin(RendererPlugin):
    """Render brief to PowerPoint (executive summary style)."""

    def __init__(self, config: Config):
        self.config = config

    async def render(self, brief: Brief, output_path: Path) -> Path:
        """Render brief to PowerPoint file."""
        # Change extension to .pptx if needed
        if output_path.suffix != ".pptx":
            output_path = output_path.with_suffix(".pptx")

        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Create presentation
        prs = Presentation()
        prs.slide_width = Inches(10)
        prs.slide_height = Inches(7.5)

        # Slide 1: Title + BLUF + Suggested Ask
        self._add_title_slide(prs, brief)

        # Slide 2: Options Comparison
        self._add_options_slide(prs, brief)

        # Slide 3: Risks & Mitigations
        self._add_risks_slide(prs, brief)

        # Optional Slide 4: IRAC
        if brief.irac:
            self._add_irac_slide(prs, brief)

        # Save
        prs.save(str(output_path))
        return output_path

    def _add_title_slide(self, prs: Presentation, brief: Brief):
        """Slide 1: Title, BLUF, Suggested Ask."""
        slide = prs.slides.add_slide(prs.slide_layouts[6])  # Blank layout

        # Title
        title_box = slide.shapes.add_textbox(
            Inches(0.5), Inches(0.5), Inches(9), Inches(1)
        )
        title_frame = title_box.text_frame
        title_frame.text = brief.topic
        title_frame.paragraphs[0].font.size = Pt(self.config.ppt.slide_title_size)
        title_frame.paragraphs[0].font.bold = True

        # BLUF
        bluf_box = slide.shapes.add_textbox(
            Inches(0.5), Inches(2), Inches(9), Inches(2)
        )
        bluf_frame = bluf_box.text_frame
        p = bluf_frame.paragraphs[0]
        p.text = "BLUF"
        p.font.bold = True
        p.font.size = Pt(self.config.ppt.body_font_size)

        p2 = bluf_frame.add_paragraph()
        p2.text = brief.bluf
        p2.font.size = Pt(self.config.ppt.body_font_size)

        # Suggested Ask
        ask_box = slide.shapes.add_textbox(
            Inches(0.5), Inches(5), Inches(9), Inches(2)
        )
        ask_frame = ask_box.text_frame
        p = ask_frame.paragraphs[0]
        p.text = "Suggested Ask"
        p.font.bold = True
        p.font.size = Pt(self.config.ppt.body_font_size)

        p2 = ask_frame.add_paragraph()
        p2.text = brief.suggested_ask
        p2.font.size = Pt(self.config.ppt.body_font_size)

    def _add_options_slide(self, prs: Presentation, brief: Brief):
        """Slide 2: Options comparison."""
        slide = prs.slides.add_slide(prs.slide_layouts[6])

        # Title
        title_box = slide.shapes.add_textbox(
            Inches(0.5), Inches(0.5), Inches(9), Inches(0.8)
        )
        title_frame = title_box.text_frame
        title_frame.text = "Options"
        title_frame.paragraphs[0].font.size = Pt(self.config.ppt.slide_title_size)
        title_frame.paragraphs[0].font.bold = True

        # Add each option
        y_pos = 1.5
        for idx, option in enumerate(brief.options, 1):
            box = slide.shapes.add_textbox(
                Inches(0.5), Inches(y_pos), Inches(9), Inches(1.5)
            )
            frame = box.text_frame

            # Option title
            p = frame.paragraphs[0]
            p.text = f"{idx}. {option.title}"
            p.font.bold = True
            p.font.size = Pt(self.config.ppt.body_font_size)

            # Pros
            p = frame.add_paragraph()
            p.text = f"Pros: {', '.join(option.pros[:2])}"  # First 2 pros
            p.font.size = Pt(self.config.ppt.body_font_size - 2)

            # Cons
            p = frame.add_paragraph()
            p.text = f"Cons: {', '.join(option.cons[:2])}"  # First 2 cons
            p.font.size = Pt(self.config.ppt.body_font_size - 2)

            y_pos += 1.8

    def _add_risks_slide(self, prs: Presentation, brief: Brief):
        """Slide 3: Risks and mitigations."""
        slide = prs.slides.add_slide(prs.slide_layouts[6])

        # Title
        title_box = slide.shapes.add_textbox(
            Inches(0.5), Inches(0.5), Inches(9), Inches(0.8)
        )
        title_frame = title_box.text_frame
        title_frame.text = "Risks & Mitigations"
        title_frame.paragraphs[0].font.size = Pt(self.config.ppt.slide_title_size)
        title_frame.paragraphs[0].font.bold = True

        # Add risks
        y_pos = 1.5
        for risk in brief.risks:
            box = slide.shapes.add_textbox(
                Inches(0.5), Inches(y_pos), Inches(9), Inches(1.2)
            )
            frame = box.text_frame

            p = frame.paragraphs[0]
            p.text = f"[{risk.severity.upper()}] {risk.description}"
            p.font.bold = True
            p.font.size = Pt(self.config.ppt.body_font_size)

            p = frame.add_paragraph()
            p.text = f"Mitigation: {risk.mitigation}"
            p.font.size = Pt(self.config.ppt.body_font_size - 2)

            y_pos += 1.5

    def _add_irac_slide(self, prs: Presentation, brief: Brief):
        """Slide 4: IRAC legal analysis."""
        slide = prs.slides.add_slide(prs.slide_layouts[6])

        title_box = slide.shapes.add_textbox(
            Inches(0.5), Inches(0.5), Inches(9), Inches(0.8)
        )
        title_frame = title_box.text_frame
        title_frame.text = "Legal Analysis (IRAC)"
        title_frame.paragraphs[0].font.size = Pt(self.config.ppt.slide_title_size)
        title_frame.paragraphs[0].font.bold = True

        # IRAC sections
        sections = [
            ("Issue", brief.irac.issue),
            ("Rule", brief.irac.rule),
            ("Application", brief.irac.application),
            ("Conclusion", brief.irac.conclusion),
        ]

        y_pos = 1.5
        for label, text in sections:
            box = slide.shapes.add_textbox(
                Inches(0.5), Inches(y_pos), Inches(9), Inches(1)
            )
            frame = box.text_frame

            p = frame.paragraphs[0]
            p.text = label
            p.font.bold = True
            p.font.size = Pt(self.config.ppt.body_font_size)

            p = frame.add_paragraph()
            p.text = text[:200]  # Truncate for slide readability
            p.font.size = Pt(self.config.ppt.body_font_size - 2)

            y_pos += 1.3
```

**Step 4: Run tests to verify they pass**

```bash
pytest tests/test_ppt_renderer.py -v
```
Expected: PASS

**Step 5: Commit**

```bash
git add src/board_gc_brief/plugins/rendering/ppt_renderer.py tests/test_ppt_renderer.py
git commit -m "feat: add PowerPoint renderer for executive summaries

- Executive summary style: Title+BLUF, Options, Risks, optional IRAC
- Configurable font sizes from config
- Clean minimal layout with python-pptx"
```

---

## Task 11: Obsidian Storage Plugin

**Files:**
- Create: `src/board_gc_brief/plugins/storage/obsidian_writer.py`
- Create: `tests/test_obsidian_writer.py`

**Step 1: Write failing test**

Create `tests/test_obsidian_writer.py`:

```python
import pytest
from pathlib import Path
from datetime import datetime
from board_gc_brief.plugins.storage.obsidian_writer import ObsidianWriterPlugin
from board_gc_brief.models import Brief, Option, Risk
from board_gc_brief.config import Config


@pytest.fixture
def mock_config(tmp_path):
    return Config(
        openai_api_key="test",
        obsidian={
            "vault_path": tmp_path,
            "briefs_root": "Briefs",
            "registry_path": "Briefs/_Registry.md",
            "running_summary_path": "Briefs/_Running_Summary.md",
        },
        generation={"model": "gpt-4o", "temperature": 0.2},
        ppt={"theme": "light", "slide_title_size": 28, "body_font_size": 18},
        defaults={"author": "Test", "tags": ["test"]},
    )


@pytest.fixture
def sample_brief():
    return Brief(
        topic="Test Brief",
        bluf="This is a test BLUF",
        options=[Option(title="A", description="D", pros=["P"], cons=["C"])],
        risks=[Risk(description="R", mitigation="M", severity="low")],
        suggested_ask="Approve",
        author="Test",
        tags=["test"],
        created_at=datetime(2025, 10, 22, 15, 30),
        version=1,
        brief_id="test-123"
    )


@pytest.mark.asyncio
async def test_obsidian_writer_creates_files(mock_config, sample_brief, tmp_path):
    writer = ObsidianWriterPlugin(mock_config)

    files = {
        "markdown": tmp_path / "Briefs/2025/2025-10-22-test-brief.md",
        "pptx": tmp_path / "Briefs/2025/2025-10-22-test-brief.pptx",
    }

    await writer.save(sample_brief, files)

    # Check registry was created/updated
    registry_path = tmp_path / "Briefs/_Registry.md"
    assert registry_path.exists()
    content = registry_path.read_text()
    assert "Test Brief" in content

    # Check running summary was updated
    summary_path = tmp_path / "Briefs/_Running_Summary.md"
    assert summary_path.exists()
    content = summary_path.read_text()
    assert "Test Brief" in content
    assert "This is a test BLUF" in content
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/test_obsidian_writer.py -v
```
Expected: FAIL

**Step 3: Implement Obsidian storage plugin**

Create `src/board_gc_brief/plugins/storage/obsidian_writer.py`:

```python
from pathlib import Path
from slugify import slugify
from board_gc_brief.core.interfaces import StoragePlugin
from board_gc_brief.core.registry import register_plugin, PluginType
from board_gc_brief.models import Brief
from board_gc_brief.config import Config
from board_gc_brief.utils import format_date


@register_plugin(PluginType.STORAGE, "obsidian")
class ObsidianWriterPlugin(StoragePlugin):
    """Store briefs in Obsidian vault and maintain indices."""

    def __init__(self, config: Config):
        self.config = config

    async def save(self, brief: Brief, files: dict[str, Path]) -> None:
        """Save brief and update Obsidian indices."""
        # Ensure paths are relative to vault for wikilinks
        md_rel = files["markdown"].relative_to(self.config.obsidian.vault_path)
        ppt_rel = files["pptx"].relative_to(self.config.obsidian.vault_path)

        # Update registry
        await self._update_registry(brief, md_rel, ppt_rel)

        # Update running summary
        await self._update_running_summary(brief)

    async def _update_registry(self, brief: Brief, md_path: Path, ppt_path: Path):
        """Update or create the briefs registry index."""
        registry_path = self.config.obsidian.vault_path / self.config.obsidian.registry_path
        registry_path.parent.mkdir(parents=True, exist_ok=True)

        # Create header if file doesn't exist
        if not registry_path.exists():
            registry_path.write_text(
                "# Briefs Registry\n\n"
                "| Topic | Author | Created | Status | Version | Files |\n"
                "|-------|--------|---------|--------|---------|-------|\n"
            )

        # Create wikilink for the brief
        slug = slugify(brief.topic)
        date_str = format_date(brief.created_at)
        wikilink = f"[[{date_str}-{slug}|{brief.topic}]]"

        # Create file links
        md_link = f"[MD]({md_path})"
        ppt_link = f"[PPT]({ppt_path})"

        # Add row
        new_row = (
            f"| {wikilink} | {brief.author} | {date_str} | "
            f"active | {brief.version} | {md_link} {ppt_link} |\n"
        )

        # Append to registry
        with open(registry_path, 'a') as f:
            f.write(new_row)

    async def _update_running_summary(self, brief: Brief):
        """Append to running summary (newest first)."""
        summary_path = self.config.obsidian.vault_path / self.config.obsidian.running_summary_path
        summary_path.parent.mkdir(parents=True, exist_ok=True)

        # Create header if file doesn't exist
        if not summary_path.exists():
            summary_path.write_text("# Running Summary\n\n")

        # Create new entry
        date_str = format_date(brief.created_at)
        entry = (
            f"## {date_str}: {brief.topic}\n\n"
            f"**BLUF:** {brief.bluf}\n\n"
            f"**Suggested Ask:** {brief.suggested_ask}\n\n"
            f"---\n\n"
        )

        # Read existing content
        existing = summary_path.read_text()

        # Insert after header (newest first)
        header = "# Running Summary\n\n"
        if existing.startswith(header):
            new_content = header + entry + existing[len(header):]
        else:
            new_content = entry + existing

        summary_path.write_text(new_content)
```

**Step 4: Run tests to verify they pass**

```bash
pytest tests/test_obsidian_writer.py -v
```
Expected: PASS

**Step 5: Commit**

```bash
git add src/board_gc_brief/plugins/storage/obsidian_writer.py tests/test_obsidian_writer.py
git commit -m "feat: add Obsidian storage plugin with indices

- Update _Registry.md with wikilinks and file paths
- Update _Running_Summary.md with BLUF and asks (newest first)
- Create directory structure as needed"
```

---

## Task 12: Pipeline Orchestration

**Files:**
- Create: `src/board_gc_brief/core/pipeline.py`
- Create: `tests/test_pipeline.py`

**Step 1: Write failing test**

Create `tests/test_pipeline.py`:

```python
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from pathlib import Path
from board_gc_brief.core.pipeline import BriefPipeline
from board_gc_brief.models import BriefInput, Brief, Option, Risk
from board_gc_brief.config import Config


@pytest.fixture
def mock_config(tmp_path):
    return Config(
        openai_api_key="test",
        obsidian={"vault_path": tmp_path, "briefs_root": "Briefs"},
        generation={"model": "gpt-4o", "temperature": 0.2},
        ppt={"theme": "light", "slide_title_size": 28, "body_font_size": 18},
        defaults={"author": "Test", "tags": ["test"]},
    )


@pytest.mark.asyncio
async def test_pipeline_end_to_end(mock_config, tmp_path):
    pipeline = BriefPipeline(mock_config, db_path=tmp_path / "test.db")
    await pipeline.initialize()

    # Mock the generator
    mock_brief = Brief(
        topic="Test Topic",
        bluf="Test BLUF",
        options=[Option(title="A", description="D", pros=["P"], cons=["C"])],
        risks=[Risk(description="R", mitigation="M", severity="low")],
        suggested_ask="Approve",
        author="Test",
        tags=["test"],
        created_at=MagicMock(),
        brief_id="test-123"
    )

    with patch('board_gc_brief.plugins.generation.openai_generator.OpenAIGeneratorPlugin.generate', new_callable=AsyncMock) as mock_gen:
        mock_gen.return_value = mock_brief

        brief_input = BriefInput(
            topic="Test Topic",
            bullets=["Bullet 1", "Bullet 2"]
        )

        brief, files = await pipeline.execute(brief_input)

        assert brief.topic == "Test Topic"
        assert "markdown" in files
        assert "pptx" in files

    await pipeline.close()
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/test_pipeline.py -v
```
Expected: FAIL

**Step 3: Implement pipeline orchestration**

Create `src/board_gc_brief/core/pipeline.py`:

```python
import asyncio
from pathlib import Path
from typing import Optional
from rich.console import Console
from rich.prompt import Prompt
from board_gc_brief.config import Config
from board_gc_brief.models import BriefInput, Brief
from board_gc_brief.core.registry import PluginRegistry
from board_gc_brief.core.interfaces import PluginType
from board_gc_brief.plugins.storage.sqlite_tracker import SQLiteTracker
from board_gc_brief.plugins.generation.openai_generator import OpenAIGeneratorPlugin
from board_gc_brief.plugins.rendering.markdown_renderer import MarkdownRendererPlugin
from board_gc_brief.plugins.rendering.ppt_renderer import PPTRendererPlugin
from board_gc_brief.plugins.storage.obsidian_writer import ObsidianWriterPlugin


class BriefPipeline:
    """Orchestrate the brief generation pipeline."""

    def __init__(self, config: Config, db_path: Optional[Path] = None):
        self.config = config
        self.console = Console()

        # Initialize SQLite tracker
        if db_path is None:
            db_path = config.obsidian.vault_path / ".board_gc_brief.db"
        self.db = SQLiteTracker(db_path)

        # Initialize plugins
        self.generator = OpenAIGeneratorPlugin(config)
        self.md_renderer = MarkdownRendererPlugin(config)
        self.ppt_renderer = PPTRendererPlugin(config)
        self.obsidian = ObsidianWriterPlugin(config)

    async def initialize(self):
        """Initialize async resources."""
        await self.db.initialize()

    async def close(self):
        """Close async resources."""
        await self.db.close()

    async def execute(self, brief_input: BriefInput) -> tuple[Brief, dict[str, Path]]:
        """Execute the full pipeline."""
        # Step 1: Check for duplicate topic
        duplicate = await self.db.check_duplicate_topic(brief_input.topic)
        if duplicate:
            brief_input = await self._handle_conflict(brief_input, duplicate)
            if brief_input is None:
                raise RuntimeError("User cancelled operation")

        # Step 2: Generate brief
        self.console.print("[bold green]Generating brief...[/bold green]")
        brief = await self.generator.generate(brief_input)

        # Step 3: Render outputs in parallel
        self.console.print("[bold green]Rendering outputs...[/bold green]")
        files = await self._render_parallel(brief)

        # Step 4: Save to Obsidian and SQLite
        self.console.print("[bold green]Saving to vault...[/bold green]")
        await self.obsidian.save(brief, files)

        await self.db.save_brief(
            brief_id=brief.brief_id,
            topic=brief.topic,
            author=brief.author,
            markdown_path=str(files["markdown"]),
            pptx_path=str(files["pptx"]),
            tags=brief.tags,
            version=brief.version,
        )

        # Step 5: Log metrics
        metrics = self.generator.get_last_metrics()
        if metrics:
            # Calculate cost (example rates for gpt-4o)
            cost = (
                metrics["prompt_tokens"] * 0.005 / 1000 +
                metrics["completion_tokens"] * 0.015 / 1000
            )

            await self.db.log_metrics(
                brief_id=brief.brief_id,
                model=metrics["model"],
                prompt_tokens=metrics["prompt_tokens"],
                completion_tokens=metrics["completion_tokens"],
                total_tokens=metrics["total_tokens"],
                cost_estimate=cost,
                generation_time_seconds=metrics["generation_time_seconds"],
                irac_included=metrics["irac_included"],
            )

        self.console.print("[bold green]✓ Brief generated successfully![/bold green]")
        return brief, files

    async def _render_parallel(self, brief: Brief) -> dict[str, Path]:
        """Render markdown and PPT in parallel."""
        md_path = Path("temp.md")  # Plugin determines actual path
        ppt_path = Path("temp.pptx")

        results = await asyncio.gather(
            self.md_renderer.render(brief, md_path),
            self.ppt_renderer.render(brief, ppt_path),
            return_exceptions=True
        )

        files = {}
        if not isinstance(results[0], Exception):
            files["markdown"] = results[0]
        if not isinstance(results[1], Exception):
            files["pptx"] = results[1]

        return files

    async def _handle_conflict(
        self,
        brief_input: BriefInput,
        existing: dict
    ) -> Optional[BriefInput]:
        """Handle duplicate topic conflict."""
        self.console.print(f"\n[yellow]⚠ Topic already exists:[/yellow]")
        self.console.print(f"  Created: {existing['created_at']}")
        self.console.print(f"  Version: {existing['version']}")
        self.console.print(f"  Author: {existing['author']}\n")

        choice = Prompt.ask(
            "What would you like to do?",
            choices=["version", "overwrite", "rename", "cancel"],
            default="cancel"
        )

        if choice == "cancel":
            return None
        elif choice == "version":
            brief_input.metadata["version"] = existing["version"] + 1
            return brief_input
        elif choice == "overwrite":
            # Archive old version
            await self.db._execute(
                "UPDATE briefs SET status = 'archived' WHERE topic = ?",
                (brief_input.topic,)
            )
            return brief_input
        elif choice == "rename":
            new_topic = Prompt.ask("Enter new topic name")
            brief_input.topic = new_topic
            return brief_input
```

**Step 4: Run tests to verify they pass**

```bash
pytest tests/test_pipeline.py -v
```
Expected: PASS

**Step 5: Commit**

```bash
git add src/board_gc_brief/core/pipeline.py tests/test_pipeline.py
git commit -m "feat: add pipeline orchestration with conflict handling

- Orchestrate full pipeline: input → generate → render → save
- Handle duplicate topics with user prompts
- Parallel rendering for markdown and PPT
- Log metrics and costs to SQLite"
```

---

## Task 13: CLI Interface

**Files:**
- Create: `src/board_gc_brief/cli.py`
- Create: `src/board_gc_brief/__main__.py`

**Step 1: Implement CLI with Typer**

Create `src/board_gc_brief/cli.py`:

```python
import asyncio
from pathlib import Path
from typing import Optional
import typer
from rich.console import Console
from rich.table import Table
from board_gc_brief import __version__
from board_gc_brief.config import load_config
from board_gc_brief.core.pipeline import BriefPipeline
from board_gc_brief.plugins.input.cli_input import CLIInputPlugin
from board_gc_brief.plugins.input.file_input import FileInputPlugin
from board_gc_brief.plugins.input.stdin_input import StdinInputPlugin

app = typer.Typer(
    name="board-gc-brief",
    help="Generate executive briefs and PPT decks from bullet points",
    add_completion=False,
)
console = Console()


@app.command()
def generate(
    # Input methods
    input_file: Optional[Path] = typer.Option(None, "--file", "-f", help="YAML/JSON input file"),
    stdin: bool = typer.Option(False, "--stdin", help="Read from stdin"),
    topic: Optional[str] = typer.Option(None, "--topic", "-t", help="Brief topic"),

    # Overrides
    author: Optional[str] = typer.Option(None, "--author", "-a", help="Override author"),
    model: Optional[str] = typer.Option(None, "--model", "-m", help="Override AI model"),
    config_file: Path = typer.Option("config.yaml", "--config", "-c", help="Config file path"),

    # Flags
    dry_run: bool = typer.Option(False, "--dry-run", help="Generate but don't save"),
):
    """Generate a board-ready executive brief and PPT deck."""
    asyncio.run(_generate(input_file, stdin, topic, author, model, config_file, dry_run))


async def _generate(
    input_file, stdin_flag, topic, author, model, config_file, dry_run
):
    """Async generation logic."""
    # Load config
    try:
        config = load_config(config_file)
    except FileNotFoundError:
        console.print(f"[red]Error: Config file not found: {config_file}[/red]")
        raise typer.Exit(1)

    # Override config if flags provided
    if model:
        config.generation.model = model

    # Select input method
    if input_file:
        plugin = FileInputPlugin(config, input_file)
        if not plugin.can_handle():
            console.print("[red]Error: Invalid input file[/red]")
            raise typer.Exit(1)
    elif stdin_flag:
        plugin = StdinInputPlugin(config)
    else:
        plugin = CLIInputPlugin(config, topic=topic)

    # Parse input
    brief_input = await plugin.parse()

    # Override author if provided
    if author:
        brief_input.author = author

    # Execute pipeline
    pipeline = BriefPipeline(config)
    await pipeline.initialize()

    try:
        brief, files = await pipeline.execute(brief_input)

        console.print(f"\n[green]✓[/green] Brief generated: {brief.topic}")
        console.print(f"  Markdown: {files['markdown']}")
        console.print(f"  PowerPoint: {files['pptx']}")
        console.print(f"  Brief ID: {brief.brief_id}")

    finally:
        await pipeline.close()


@app.command()
def version():
    """Show version information."""
    console.print(f"board-gc-brief version {__version__}")


if __name__ == "__main__":
    app()
```

Create `src/board_gc_brief/__main__.py`:

```python
"""CLI entry point."""
from board_gc_brief.cli import app

if __name__ == "__main__":
    app()
```

**Step 2: Test CLI manually**

```bash
python -m board_gc_brief --help
python -m board_gc_brief version
```

**Step 3: Commit**

```bash
git add src/board_gc_brief/cli.py src/board_gc_brief/__main__.py
git commit -m "feat: add CLI interface with Typer and Rich

- Main 'generate' command with multiple input methods
- Support for --file, --stdin, and interactive modes
- Override flags for author and model
- Version command
- Rich console output with colors and formatting"
```

---

## Task 14: Integration Tests

**Files:**
- Create: `tests/integration/test_e2e.py`

**Step 1: Write end-to-end integration test**

Create `tests/integration/test_e2e.py`:

```python
import pytest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch
from board_gc_brief.config import load_config
from board_gc_brief.core.pipeline import BriefPipeline
from board_gc_brief.models import BriefInput


@pytest.mark.asyncio
async def test_full_pipeline_integration(tmp_path):
    """Test complete pipeline from input to output."""
    # Create config
    config_file = tmp_path / "config.yaml"
    config_file.write_text(f"""
obsidian:
  vault_path: "{tmp_path}/vault"
  briefs_root: "Briefs"
generation:
  model: "gpt-4o"
  temperature: 0.2
ppt:
  theme: "light"
  slide_title_size: 28
  body_font_size: 18
defaults:
  author: "Test"
  tags: ["test"]
""")

    env_file = tmp_path / ".env"
    env_file.write_text("OPENAI_API_KEY=test-key")

    config = load_config(config_file, env_file)

    # Create pipeline
    pipeline = BriefPipeline(config, db_path=tmp_path / "test.db")
    await pipeline.initialize()

    # Mock OpenAI API
    mock_response_json = {
        "bluf": "This is the bottom line",
        "options": [
            {
                "title": "Option A",
                "description": "First approach",
                "pros": ["Pro 1", "Pro 2"],
                "cons": ["Con 1"]
            }
        ],
        "risks": [
            {
                "description": "Market risk",
                "mitigation": "Diversify",
                "severity": "medium"
            }
        ],
        "suggested_ask": "Approve option A"
    }

    with patch('board_gc_brief.plugins.generation.openai_generator.OpenAIGeneratorPlugin.generate') as mock_gen:
        import json
        from datetime import datetime
        from board_gc_brief.models import Brief, Option, Risk

        mock_brief = Brief(
            topic="Integration Test Topic",
            bluf=mock_response_json["bluf"],
            options=[Option(**opt) for opt in mock_response_json["options"]],
            risks=[Risk(**risk) for risk in mock_response_json["risks"]],
            suggested_ask=mock_response_json["suggested_ask"],
            author="Test",
            tags=["test"],
            created_at=datetime.now(),
            version=1,
            brief_id="test-e2e"
        )

        mock_gen.return_value = mock_brief

        # Execute
        brief_input = BriefInput(
            topic="Integration Test Topic",
            bullets=["Bullet 1", "Bullet 2", "Bullet 3"]
        )

        brief, files = await pipeline.execute(brief_input)

        # Verify outputs
        assert brief.topic == "Integration Test Topic"
        assert files["markdown"].exists()
        assert files["pptx"].exists()

        # Verify markdown content
        md_content = files["markdown"].read_text()
        assert "Integration Test Topic" in md_content
        assert "This is the bottom line" in md_content

        # Verify registry was updated
        registry = tmp_path / "vault/Briefs/_Registry.md"
        assert registry.exists()
        assert "Integration Test Topic" in registry.read_text()

        # Verify running summary
        summary = tmp_path / "vault/Briefs/_Running_Summary.md"
        assert summary.exists()
        assert "This is the bottom line" in summary.read_text()

    await pipeline.close()
```

**Step 2: Run integration test**

```bash
pytest tests/integration/test_e2e.py -v
```
Expected: PASS

**Step 3: Commit**

```bash
git add tests/integration/
git commit -m "test: add end-to-end integration test

- Test full pipeline from input to Obsidian output
- Verify markdown, PPT, registry, and summary generation
- Mock OpenAI API for reproducible testing"
```

---

## Task 15: Documentation and Final Touches

**Files:**
- Create: `README.md`
- Update: `pyproject.toml` (add package data for templates)

**Step 1: Create README**

Create `README.md`:

```markdown
# Board GC Brief

Generate executive 1-page briefs and PowerPoint decks from bullet-point inputs, with automatic Obsidian vault integration.

## Features

- **Multiple Input Methods**: Interactive CLI, YAML/JSON files, or stdin
- **AI-Powered Generation**: Uses OpenAI GPT-4o to create board-ready briefs
- **Dual Outputs**: Markdown (with YAML frontmatter) + PowerPoint presentations
- **Legal Analysis**: Auto-detects when IRAC analysis is needed
- **Obsidian Integration**: Maintains registry and running summary in your vault
- **Conflict Handling**: Smart duplicate detection with versioning options
- **Metrics Tracking**: Logs token usage, costs, and generation times

## Installation

```bash
pip install -e .
```

## Quick Start

1. Copy config template and set your Obsidian vault path:

```bash
cp config.yaml.example config.yaml
# Edit config.yaml - set vault_path
```

2. Set your OpenAI API key:

```bash
cp .env.example .env
# Edit .env - add your OPENAI_API_KEY
```

3. Generate your first brief:

```bash
board-gc-brief generate
```

## Usage

### Interactive Mode

```bash
board-gc-brief generate
```

### From YAML File

```bash
board-gc-brief generate --file input.yaml
```

Example `input.yaml`:

```yaml
topic: "Q4 Budget Reallocation Decision"
bullets:
  - Current budget shows 15% underutilization in marketing
  - Engineering requesting additional $200K for infrastructure
  - Sales needs $100K for new CRM implementation
author: "Your Name"
tags:
  - board-brief
  - finance
```

### From Stdin

```bash
cat input.yaml | board-gc-brief generate --stdin
```

### With Overrides

```bash
board-gc-brief generate --topic "Contract Review" --author "Legal Team" --model gpt-4o-mini
```

## Configuration

Edit `config.yaml` to customize:

- **obsidian.vault_path**: Path to your Obsidian vault
- **generation.model**: AI model (gpt-4o, gpt-4o-mini, etc.)
- **generation.temperature**: Creativity level (0.0-2.0)
- **ppt.slide_title_size**: PowerPoint title font size
- **defaults.author**: Default author name
- **defaults.tags**: Default tags for briefs

## Output Structure

```
<vault>/
└── Briefs/
    ├── _Registry.md          # Index of all briefs
    ├── _Running_Summary.md   # Quick-scan summary
    ├── 2025/
    │   ├── 2025-10-22-topic-slug.md
    │   └── 2025-10-22-topic-slug.pptx
    └── .board_gc_brief.db    # SQLite metadata
```

## Brief Structure

Each generated brief includes:

1. **BLUF** (Bottom Line Up Front): 2-3 sentence summary
2. **Options**: 2-4 options with pros/cons
3. **Risks**: Key risks with mitigations and severity
4. **Suggested Ask**: Specific recommendation
5. **IRAC** (optional): Legal analysis when applicable

## Development

```bash
# Install with dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Run tests with coverage
pytest --cov=board_gc_brief
```

## Architecture

Plugin-based pipeline:
- **Input Plugins**: CLI, file, stdin
- **Generation Plugin**: OpenAI with IRAC auto-detection
- **Rendering Plugins**: Markdown, PowerPoint
- **Storage Plugins**: Obsidian writer, SQLite tracker

## License

MIT
```

**Step 2: Update pyproject.toml to include templates**

Edit `pyproject.toml` and add:

```toml
[tool.setuptools]
packages = ["board_gc_brief"]
package-dir = {"" = "src"}

[tool.setuptools.package-data]
board_gc_brief = ["templates/*.jinja2"]
```

**Step 3: Create example files**

```bash
cp config.yaml config.yaml.example
```

**Step 4: Final commit**

```bash
git add README.md pyproject.toml config.yaml.example
git commit -m "docs: add README and package configuration

- Comprehensive README with usage examples
- Include templates in package data
- Add config.yaml.example for easy setup"
```

---

## Summary

This implementation plan provides 15 comprehensive tasks covering:

1. ✅ Project foundation & configuration
2. ✅ Domain models with Pydantic
3. ✅ Plugin interfaces & registry
4. ✅ Timezone utilities
5. ✅ SQLite storage
6. ✅ Jinja2 templates
7. ✅ OpenAI generator with IRAC detection
8. ✅ Input plugins (CLI, file, stdin)
9. ✅ Markdown renderer
10. ✅ PowerPoint renderer
11. ✅ Obsidian storage with indices
12. ✅ Pipeline orchestration
13. ✅ CLI interface with Typer
14. ✅ Integration tests
15. ✅ Documentation

Each task follows TDD (RED-GREEN-REFACTOR) with:
- Exact file paths
- Complete code implementations
- Explicit test cases
- Clear commit messages

**Total estimated time**: 8-12 hours for experienced developer

**Next Steps**: Use `superpowers:executing-plans` or `superpowers:subagent-driven-development` to implement this plan task-by-task.
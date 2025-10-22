# Board GC Brief - Design Document

**Date:** 2025-10-22
**Author:** Arshia
**Status:** Approved

## Purpose

The `board_gc_brief` application converts structured bullet-point inputs into executive 1-page briefs and PowerPoint decks, then maintains a running summary in an Obsidian vault. The system targets board-level decision makers who need concise, actionable recommendations.

## Architecture

We use a plugin-based pipeline architecture. The core engine orchestrates plugins that handle input parsing, brief generation, output rendering, and storage. Each plugin implements a standard interface, enabling future extensions without modifying core code.

### Directory Structure

```
board_gc_brief/
├── src/board_gc_brief/
│   ├── cli.py                   # Typer CLI interface
│   ├── config.py                # Pydantic config loader
│   ├── models.py                # Domain models
│   ├── core/
│   │   ├── pipeline.py          # Pipeline orchestration
│   │   ├── registry.py          # Plugin discovery
│   │   └── interfaces.py        # Plugin ABCs
│   ├── plugins/
│   │   ├── input/               # CLI, file, stdin parsers
│   │   ├── generation/          # OpenAI generator
│   │   ├── rendering/           # Markdown, PPT renderers
│   │   └── storage/             # Obsidian, SQLite writers
│   ├── templates/               # Jinja2 templates
│   └── utils/                   # Timezone, validation helpers
├── tests/
├── docs/plans/
├── config.yaml
└── .env.example
```

## Data Models

All models use Pydantic for validation and type safety.

### BriefInput

Represents validated input from any source:
- `topic`: Brief subject (5-500 chars)
- `bullets`: List of bullet points
- `author`: Default "Arshia"
- `tags`: Default ["board-brief", "gc-brief"]
- `include_irac`: Optional bool (None means AI decides)
- `include_counterarguments`: Default true
- `metadata`: Extensible dict

### Brief

Generated brief content:
- `topic`, `bluf`, `suggested_ask`: Core strings
- `options`: List of Option objects (title, description, pros, cons)
- `risks`: List of Risk objects (description, mitigation, severity)
- `irac`: Optional IRACAnalysis (issue, rule, application, conclusion)
- `author`, `tags`, `created_at`, `version`, `brief_id`: Metadata

## Pipeline Flow

1. **Input Parsing**: Plugin selected based on context (CLI prompts, file path, or stdin). Parser returns validated `BriefInput`.

2. **Conflict Detection**: Check SQLite for duplicate topics. If found, prompt user: create version, overwrite with archive, cancel, or rename.

3. **Brief Generation**: OpenAI plugin builds Jinja2 prompt, calls API with JSON schema enforcement, parses response into `Brief` model. AI auto-detects if IRAC analysis applies.

4. **Parallel Rendering**: Markdown and PPT renderers run concurrently via `asyncio.gather()`. Failures in one don't block the other.

5. **Storage**: Obsidian plugin saves files, updates registry index and running summary. SQLite plugin logs metadata and generation metrics.

## Input Methods

The CLI supports three input methods:

**Interactive Mode** (default): User runs command, gets prompted for topic and bullets. Uses Rich for colored prompts.

**File Input** (`--file`): User provides YAML/JSON with topic, bullets, and optional overrides.

**Stdin** (`--stdin`): User pipes content from another tool or script.

## AI Generation

The OpenAI generator uses structured outputs to guarantee valid JSON matching our Brief schema. No retry logic needed for malformed responses.

**IRAC Auto-Detection**: Lightweight API call asks "Does this topic require legal analysis?" Falls back to config default if API fails.

**Prompt Strategy**: Jinja2 templates render system and user prompts. Template includes topic, bullets, and flags for IRAC and counterarguments. Model: `gpt-4o`, temperature 0.2, max tokens 3000.

## Output Formats

### Markdown

YAML frontmatter contains title, brief_id, author, created date, tags, version, status. Body sections: BLUF, Options, Risks, Suggested Ask, optional IRAC. Uses Jinja2 template for consistent formatting.

Saved to: `<vault>/Briefs/YYYY/YYYY-MM-DD-topic-slug.md`

### PowerPoint

Executive summary style, 3-4 slides:
1. Title + BLUF + Suggested Ask
2. Options comparison table
3. Risks with mitigations
4. IRAC (if present)

Uses `python-pptx` with minimal theme, configurable font sizes.

Saved to: `<vault>/Briefs/YYYY/YYYY-MM-DD-topic-slug.pptx`

## Obsidian Integration

The Obsidian storage plugin maintains three components:

**Brief Files**: Saved in year-based folders under `<vault>/Briefs/YYYY/`.

**Registry** (`Briefs/_Registry.md`): Markdown table with columns: Topic (wikilink), Author, Created, Status, Version, Files. Append new rows or update existing.

**Running Summary** (`Briefs/_Running_Summary.md`): Append-only log with newest first. Each entry: date/topic header, BLUF, Suggested Ask, separator. Enables quick scanning of recent briefs.

## Database Schema

SQLite tracks three tables:

**briefs**: Latest version of each topic. Columns: brief_id (PK), topic, author, created_at (ISO8601 in Chicago TZ), version, status, markdown_path, pptx_path, tags (JSON).

**brief_versions**: Full version history. Links to parent version via foreign key. Stores input bullets as JSON.

**generation_metrics**: Token usage, cost estimates, generation time, model used. Enables cost analytics and performance monitoring.

## Conflict Resolution

When duplicate topic detected:
1. Query SQLite for existing brief metadata
2. Show user: created date, version, author
3. Prompt with Rich menu:
   - Create new version (increment version number)
   - Overwrite (archive old to `Briefs/_Archive/YYYY/`)
   - Cancel operation
   - Rename topic (prompt for new name)

## CLI Interface

Built with Typer and Rich for colored output and interactive prompts.

**Main Command**: `board-gc-brief generate`

**Options**:
- `--file PATH`: Load from YAML/JSON
- `--stdin`: Read from stdin
- `--topic TEXT`: Provide topic (triggers interactive bullet entry)
- `--author TEXT`: Override default author
- `--legal/--no-legal`: Force IRAC on/off
- `--model TEXT`: Override AI model
- `--output PATH`: Override vault path
- `--dry-run`: Generate without saving

**Additional Commands**:
- `list`: Show recent briefs from database
- `stats`: Display generation metrics
- `export BRIEF_ID`: Export brief data as JSON/YAML

## Configuration

**Environment Variables** (`.env`):
- `OPENAI_API_KEY`: Required
- `OPENAI_BASE_URL`: Optional override

**Config File** (`config.yaml`):
```yaml
obsidian:
  vault_path: "/path/to/vault"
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
  tags: ["board-brief", "gc-brief"]
```

## Timezone Handling

All timestamps use `America/Chicago` timezone. Dates stored as YYYY-MM-DD in file paths. Full timestamps stored as ISO8601 strings in SQLite and YAML frontmatter.

## Error Handling

Custom exceptions: `BriefGenerationError`, `StorageError`, `ConfigError`. All errors displayed with Rich formatting (colors, boxes). Validation errors from Pydantic show exact field and constraint violated.

## Plugin Registry

Plugins register via decorator at import time:

```python
@register_plugin(PluginType.INPUT, "cli")
class CLIInputPlugin(InputParserPlugin):
    ...
```

Runtime selection based on `can_handle()` method or explicit CLI flags. All plugin methods are async for I/O operations.

## Dependencies

- `python-pptx`: PowerPoint generation
- `Jinja2`: Template rendering
- `pydantic`: Data validation
- `typer`: CLI framework
- `python-dotenv`: Config loading
- `rich`: Terminal formatting
- `openai`: API client
- `pyyaml`: YAML parsing
- `aiosqlite`: Async SQLite

## Testing Strategy

- **Unit tests**: Test each plugin in isolation with mocks
- **Integration tests**: Test pipeline end-to-end with test vault
- **Fixtures**: Sample inputs, expected outputs, mock API responses

## Future Extensions

The plugin architecture enables future additions:
- Slack integration (post briefs to channels)
- Google Slides output renderer
- Email distribution plugin
- Custom template support
- Multi-language generation

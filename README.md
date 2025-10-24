# Board GC Brief Generator

Generate executive 1-page briefs and PowerPoint presentations from bullet points using AI, with automatic Obsidian vault integration.

## Features

- **AI-Powered Generation**: Uses OpenAI GPT-4o to convert bullet points into structured executive briefs
- **Multiple Output Formats**: Markdown (with YAML frontmatter) + PowerPoint presentations
- **Obsidian Integration**: Maintains registry and running summary in your Obsidian vault
- **IRAC Legal Analysis**: Automatic detection and optional inclusion of legal analysis
- **Version Tracking**: SQLite database tracks brief versions and generation metrics
- **Flexible Input**: Interactive CLI, YAML/JSON files, or stdin piping
- **Board-Ready**: Executive summary style optimized for board-level decision makers

## Installation

```bash
# Clone the repository
git clone <repository-url>
cd board_gc_brief

# Install dependencies
pip install -e .

# Set up environment
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY
```

## Quick Start

1. **Configure your vault path** in `config.yaml`:
```yaml
obsidian:
  vault_path: "/path/to/your/vault"
```

2. **Run interactive mode**:
```bash
export OPENAI_API_KEY="your-api-key"
board-gc-brief generate
```

3. **Follow the prompts** to enter your topic and bullet points

## Usage Examples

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
topic: "Product Launch Strategy Q2 2025"
bullets:
  - Launch new product in Q2
  - Target enterprise customers
  - Budget: $2M marketing spend
author: "Product Team"
tags:
  - product
  - board-brief
```

### From Stdin
```bash
echo '{"topic": "Quick Brief", "bullets": ["Point 1", "Point 2"]}' | board-gc-brief generate --stdin
```

### CLI Options
```bash
board-gc-brief generate \
  --topic "My Topic" \
  --author "Jane Doe" \
  --legal \  # Force IRAC analysis
  --model gpt-4o \
  --config custom-config.yaml
```

## Configuration

Edit `config.yaml` to customize:

```yaml
obsidian:
  vault_path: "${HOME}/ObsidianVault"  # Supports env var expansion
  briefs_root: "Briefs"
  registry_path: "Briefs/_Registry.md"
  running_summary_path: "Briefs/_Running_Summary.md"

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
    - board-brief
    - gc-brief
```

## Output Structure

### Markdown Brief
- **Location**: `<vault>/Briefs/YYYY/YYYY-MM-DD-topic-slug.md`
- **Format**: YAML frontmatter + structured markdown
- **Sections**: BLUF, Options (with pros/cons), Risks (with mitigations), Suggested Ask, optional IRAC

### PowerPoint Deck
- **Location**: `<vault>/Briefs/YYYY/YYYY-MM-DD-topic-slug.pptx`
- **Slides**:
  1. Title + BLUF + Suggested Ask
  2. Options comparison
  3. Risks with mitigations
  4. IRAC legal analysis (if applicable)

### Obsidian Registry
- **Location**: `<vault>/Briefs/_Registry.md`
- **Content**: Markdown table with wikilinks, authors, dates, versions, file links

### Running Summary
- **Location**: `<vault>/Briefs/_Running_Summary.md`
- **Content**: Newest-first summary of all briefs (BLUF + Suggested Ask)

## Architecture

Plugin-based pipeline:
1. **Input Plugins**: CLI, File, Stdin
2. **Generator Plugin**: OpenAI with structured outputs
3. **Renderer Plugins**: Markdown, PowerPoint
4. **Storage Plugins**: SQLite, Obsidian

## Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=board_gc_brief --cov-report=html

# Run specific test file
pytest tests/test_pipeline.py -v
```

Current test coverage: **75 passing tests** across all components.

## Development

### Project Structure
```
board_gc_brief/
├── src/board_gc_brief/
│   ├── cli.py                   # Typer CLI interface
│   ├── config.py                # Pydantic configuration
│   ├── models.py                # Domain models
│   ├── core/
│   │   ├── pipeline.py          # Pipeline orchestration
│   │   ├── registry.py          # Plugin discovery
│   │   └── interfaces.py        # Plugin interfaces
│   ├── plugins/
│   │   ├── input/               # CLI, File, Stdin parsers
│   │   ├── generation/          # OpenAI generator
│   │   ├── rendering/           # Markdown, PPT renderers
│   │   └── storage/             # SQLite, Obsidian storage
│   ├── templates/               # Jinja2 templates
│   └── utils/                   # Timezone utilities
├── tests/                       # 75 tests
├── docs/plans/                  # Design documents
├── config.yaml                  # Configuration
└── .env.example                 # Environment template
```

### Adding New Plugins

1. Implement the plugin interface (e.g., `RendererPlugin`)
2. Register with `@register_plugin(PluginType.RENDERER, "name")`
3. Add tests in `tests/`

## Timezone

All timestamps use **America/Chicago** timezone. Dates stored as YYYY-MM-DD in file paths, ISO8601 in database/frontmatter.

## License

[Your License]

## Author

Created with assistance from Claude Code.

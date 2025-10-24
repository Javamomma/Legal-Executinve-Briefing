"""Markdown renderer plugin."""
from pathlib import Path
from jinja2 import Environment, FileSystemLoader

from board_gc_brief.models import Brief
from board_gc_brief.core.interfaces import RendererPlugin
from board_gc_brief.utils.timezone import format_date, format_iso_timestamp


class MarkdownRendererPlugin(RendererPlugin):
    """Renders briefs as markdown files with YAML frontmatter."""

    def __init__(self):
        """Initialize markdown renderer with Jinja2 template."""
        templates_dir = Path(__file__).parent.parent.parent / "templates"
        self.env = Environment(loader=FileSystemLoader(templates_dir))

    async def render(self, brief: Brief, output_path: Path) -> Path:
        """Render brief as markdown file.
        
        Args:
            brief: Brief object to render
            output_path: Path where markdown file should be saved
            
        Returns:
            Path to the created markdown file
        """
        # Ensure parent directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Load and render template
        template = self.env.get_template("brief_markdown.j2")
        
        content = template.render(
            topic=brief.topic,
            brief_id=brief.brief_id,
            author=brief.author,
            created_at=format_iso_timestamp(brief.created_at),
            tags=brief.tags,
            version=brief.version,
            bluf=brief.bluf,
            options=brief.options,
            risks=brief.risks,
            suggested_ask=brief.suggested_ask,
            irac=brief.irac
        )
        
        # Write to file
        output_path.write_text(content)
        
        return output_path

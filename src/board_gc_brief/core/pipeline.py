"""Pipeline orchestration for brief generation."""
import asyncio
from pathlib import Path
from typing import Optional

from board_gc_brief.models import BriefInput, Brief
from board_gc_brief.core.interfaces import (
    InputParserPlugin,
    BriefGeneratorPlugin,
    RendererPlugin,
    StoragePlugin
)
from board_gc_brief.utils.timezone import format_date
from slugify import slugify


class BriefPipeline:
    """Orchestrates the brief generation pipeline."""

    def __init__(
        self,
        input_parser: InputParserPlugin,
        generator: BriefGeneratorPlugin,
        markdown_renderer: RendererPlugin,
        ppt_renderer: RendererPlugin,
        sqlite_storage: StoragePlugin,
        obsidian_storage: StoragePlugin,
        output_dir: Path
    ):
        """Initialize pipeline with plugins.
        
        Args:
            input_parser: Input parsing plugin
            generator: Brief generation plugin
            markdown_renderer: Markdown rendering plugin
            ppt_renderer: PowerPoint rendering plugin
            sqlite_storage: SQLite storage plugin
            obsidian_storage: Obsidian storage plugin
            output_dir: Base output directory for files
        """
        self.input_parser = input_parser
        self.generator = generator
        self.markdown_renderer = markdown_renderer
        self.ppt_renderer = ppt_renderer
        self.sqlite_storage = sqlite_storage
        self.obsidian_storage = obsidian_storage
        self.output_dir = Path(output_dir)

    async def run(self) -> Brief:
        """Execute the complete brief generation pipeline.
        
        Returns:
            Generated Brief object
        """
        # Step 1: Parse input
        input_data = await self.input_parser.parse()
        
        # Step 2: Generate brief using AI
        brief = await self.generator.generate(input_data)
        
        # Step 3: Determine output paths
        date_str = format_date(brief.created_at)
        year = brief.created_at.strftime("%Y")
        topic_slug = slugify(brief.topic)
        
        output_year_dir = self.output_dir / year
        markdown_path = output_year_dir / f"{date_str}-{topic_slug}.md"
        pptx_path = output_year_dir / f"{date_str}-{topic_slug}.pptx"
        
        # Step 4: Render outputs in parallel
        markdown_task = self.markdown_renderer.render(brief, markdown_path)
        ppt_task = self.ppt_renderer.render(brief, pptx_path)
        
        # Wait for both renderers to complete
        rendered_markdown, rendered_pptx = await asyncio.gather(
            markdown_task,
            ppt_task,
            return_exceptions=True
        )
        
        # Check for rendering errors (but don't fail the whole pipeline)
        files = {}
        if not isinstance(rendered_markdown, Exception):
            files["markdown"] = rendered_markdown
        if not isinstance(rendered_pptx, Exception):
            files["pptx"] = rendered_pptx
        
        # Step 5: Save to storage systems
        await self.sqlite_storage.save(brief, files)
        await self.obsidian_storage.save(brief, files)
        
        return brief

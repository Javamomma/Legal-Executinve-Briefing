"""CLI interface for board GC brief generator."""
import os
import sys
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from dotenv import load_dotenv

from board_gc_brief.config import load_config
from board_gc_brief.core.pipeline import BriefPipeline
from board_gc_brief.plugins.input.cli_input import CLIInputPlugin
from board_gc_brief.plugins.input.file_input import FileInputPlugin
from board_gc_brief.plugins.input.stdin_input import StdinInputPlugin
from board_gc_brief.plugins.generation.openai_generator import OpenAIGeneratorPlugin
from board_gc_brief.plugins.rendering.markdown_renderer import MarkdownRendererPlugin
from board_gc_brief.plugins.rendering.ppt_renderer import PowerPointRendererPlugin
from board_gc_brief.plugins.storage.sqlite_tracker import SQLiteTrackerPlugin
from board_gc_brief.plugins.storage.obsidian_storage import ObsidianStoragePlugin

# Load environment variables
load_dotenv()

app = typer.Typer(
    name="board-gc-brief",
    help="Generate executive briefs from bullet points",
    add_completion=False
)
console = Console()


@app.command()
def generate(
    file: Optional[Path] = typer.Option(
        None,
        "--file", "-f",
        help="Load input from YAML/JSON file",
        exists=True
    ),
    stdin: bool = typer.Option(
        False,
        "--stdin",
        help="Read input from stdin"
    ),
    topic: Optional[str] = typer.Option(
        None,
        "--topic", "-t",
        help="Brief topic (triggers interactive mode)"
    ),
    author: Optional[str] = typer.Option(
        None,
        "--author", "-a",
        help="Override default author"
    ),
    legal: Optional[bool] = typer.Option(
        None,
        "--legal/--no-legal",
        help="Force IRAC analysis on/off (default: AI decides)"
    ),
    model: Optional[str] = typer.Option(
        None,
        "--model", "-m",
        help="Override AI model (default: from config)"
    ),
    config_path: Path = typer.Option(
        Path("config.yaml"),
        "--config", "-c",
        help="Path to config file"
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Generate without saving"
    )
):
    """Generate an executive brief from bullet points."""
    try:
        # Load configuration
        if not config_path.exists():
            console.print(f"[red]Error: Config file not found: {config_path}[/red]")
            raise typer.Exit(1)
        
        config = load_config(config_path)
        
        # Check for OpenAI API key
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            console.print("[red]Error: OPENAI_API_KEY environment variable not set[/red]")
            raise typer.Exit(1)
        
        # Determine input plugin
        if file:
            input_plugin = FileInputPlugin(file_path=file)
        elif stdin or not sys.stdin.isatty():
            input_plugin = StdinInputPlugin(use_stdin=True)
        else:
            input_plugin = CLIInputPlugin(
                topic=topic,
                author=author or config.defaults.author,
                include_irac=legal
            )
        
        # Create generator plugin
        generator = OpenAIGeneratorPlugin(
            api_key=api_key,
            model=model or config.generation.model,
            temperature=config.generation.temperature,
            max_tokens=config.generation.max_tokens,
            base_url=os.getenv("OPENAI_BASE_URL")
        )
        
        # Create renderer plugins
        markdown_renderer = MarkdownRendererPlugin()
        ppt_renderer = PowerPointRendererPlugin(
            slide_title_size=config.ppt.slide_title_size,
            body_font_size=config.ppt.body_font_size
        )
        
        # Create storage plugins
        vault_path = Path(config.obsidian.vault_path).expanduser()
        briefs_output_dir = vault_path / config.obsidian.briefs_root
        
        db_path = vault_path / "briefs.db"
        sqlite_storage = SQLiteTrackerPlugin(db_path=db_path)
        
        obsidian_storage = ObsidianStoragePlugin(
            vault_path=vault_path,
            briefs_root=config.obsidian.briefs_root,
            registry_path=config.obsidian.registry_path,
            running_summary_path=config.obsidian.running_summary_path
        )
        
        # Create pipeline
        pipeline = BriefPipeline(
            input_parser=input_plugin,
            generator=generator,
            markdown_renderer=markdown_renderer,
            ppt_renderer=ppt_renderer,
            sqlite_storage=sqlite_storage,
            obsidian_storage=obsidian_storage,
            output_dir=briefs_output_dir
        )
        
        # Initialize SQLite database
        import asyncio
        asyncio.run(sqlite_storage.initialize())
        
        # Run pipeline
        console.print("\n[cyan]Generating brief...[/cyan]\n")
        
        brief = asyncio.run(pipeline.run())
        
        console.print(f"[green]✓[/green] Brief generated: [bold]{brief.topic}[/bold]")
        console.print(f"  [dim]Brief ID: {brief.brief_id}[/dim]")
        console.print(f"  [dim]Version: {brief.version}[/dim]")
        console.print(f"  [dim]Author: {brief.author}[/dim]")
        
        if not dry_run:
            console.print(f"\n[green]✓[/green] Files saved to: [bold]{briefs_output_dir}[/bold]")
        else:
            console.print("\n[yellow]Dry run - no files saved[/yellow]")
        
        console.print()
        
    except KeyboardInterrupt:
        console.print("\n[yellow]Aborted by user[/yellow]")
        raise typer.Exit(130)
    except Exception as e:
        console.print(f"\n[red]Error: {e}[/red]")
        raise typer.Exit(1)


def main():
    """Entry point for the CLI."""
    app()


if __name__ == "__main__":
    main()

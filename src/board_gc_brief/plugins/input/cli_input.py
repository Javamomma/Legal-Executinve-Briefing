"""CLI interactive input plugin."""
from typing import Optional
from rich.console import Console
from rich.prompt import Prompt, Confirm

from board_gc_brief.models import BriefInput
from board_gc_brief.core.interfaces import InputParserPlugin


class CLIInputPlugin(InputParserPlugin):
    """Interactive CLI input parser using Rich for prompts."""

    def __init__(
        self,
        topic: Optional[str] = None,
        author: Optional[str] = None,
        include_irac: Optional[bool] = None
    ):
        """Initialize CLI input plugin.
        
        Args:
            topic: Pre-provided topic (skips prompt if set)
            author: Override default author
            include_irac: Force IRAC on/off (None = auto-detect)
        """
        self.topic = topic
        self.author = author
        self.include_irac = include_irac
        self.console = Console()

    def can_handle(self) -> bool:
        """CLI input can always handle if no file/stdin is provided."""
        return True

    async def parse(self) -> BriefInput:
        """Prompt user for brief input interactively.
        
        Returns:
            Validated BriefInput object
        """
        # Get topic
        if self.topic is None:
            self.console.print("\n[bold cyan]Board GC Brief Generator[/bold cyan]")
            self.console.print("[dim]Create executive briefs from bullet points[/dim]\n")
            
            topic = Prompt.ask(
                "[yellow]Brief Topic[/yellow]",
                console=self.console
            )
        else:
            topic = self.topic
        
        # Get bullets
        self.console.print("\n[yellow]Enter bullet points[/yellow] [dim](one per line, empty line to finish)[/dim]")
        bullets = []
        index = 1
        
        while True:
            bullet = Prompt.ask(
                f"  [{index}]",
                console=self.console,
                default=""
            )
            
            if not bullet.strip():
                if len(bullets) == 0:
                    self.console.print("[red]Please enter at least one bullet point[/red]")
                    continue
                break
            
            bullets.append(bullet.strip())
            index += 1
        
        # Get author if not provided
        author = self.author
        if author is None:
            author = Prompt.ask(
                "\n[yellow]Author[/yellow]",
                console=self.console,
                default="Arshia"
            )
        
        # Ask about counterarguments
        include_counterarguments = Confirm.ask(
            "\n[yellow]Include counterarguments?[/yellow]",
            console=self.console,
            default=True
        )
        
        self.console.print("\n[green]✓[/green] Input collected\n")
        
        return BriefInput(
            topic=topic,
            bullets=bullets,
            author=author,
            include_irac=self.include_irac,
            include_counterarguments=include_counterarguments
        )

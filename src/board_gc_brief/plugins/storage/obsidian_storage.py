"""Obsidian vault storage plugin."""
from pathlib import Path
from typing import Dict

from board_gc_brief.models import Brief
from board_gc_brief.core.interfaces import StoragePlugin
from board_gc_brief.utils.timezone import format_date, format_iso_timestamp


class ObsidianStoragePlugin(StoragePlugin):
    """Storage plugin for Obsidian vault integration."""

    def __init__(
        self,
        vault_path: Path,
        briefs_root: str = "Briefs",
        registry_path: str = "Briefs/_Registry.md",
        running_summary_path: str = "Briefs/_Running_Summary.md"
    ):
        """Initialize Obsidian storage plugin.
        
        Args:
            vault_path: Path to Obsidian vault root
            briefs_root: Subdirectory for briefs (default: "Briefs")
            registry_path: Path to registry file (default: "Briefs/_Registry.md")
            running_summary_path: Path to running summary (default: "Briefs/_Running_Summary.md")
        """
        self.vault_path = Path(vault_path)
        self.briefs_root = briefs_root
        self.registry_path = self.vault_path / registry_path
        self.running_summary_path = self.vault_path / running_summary_path
        
        # Ensure directories exist
        self.registry_path.parent.mkdir(parents=True, exist_ok=True)
        self.running_summary_path.parent.mkdir(parents=True, exist_ok=True)

    async def save(self, brief: Brief, files: Dict[str, Path]) -> None:
        """Save brief metadata to Obsidian vault.
        
        Updates the registry and running summary files.
        
        Args:
            brief: Brief object to save
            files: Dictionary of output files (markdown, pptx)
        """
        # Update registry
        await self._update_registry(brief, files)
        
        # Update running summary
        await self._update_running_summary(brief)

    async def _update_registry(self, brief: Brief, files: Dict[str, Path]):
        """Update the registry markdown table."""
        markdown_path = files.get("markdown")
        pptx_path = files.get("pptx")

        # Create wikilink for the brief
        brief_name = markdown_path.stem if markdown_path else brief.topic
        wikilink = f"[[{brief_name}]]"

        # Format file links as relative paths from vault root
        md_link = f"[MD]({markdown_path.relative_to(self.vault_path)})" if markdown_path and markdown_path != Path("") else ""
        pptx_link = f"[PPT]({pptx_path.relative_to(self.vault_path)})" if pptx_path and pptx_path != Path("") else ""
        files_column = f"{md_link} {pptx_link}".strip()
        
        # Create registry entry
        new_entry = f"| {wikilink} | {brief.author} | {format_date(brief.created_at)} | active | {brief.version} | {files_column} |\n"
        
        # Read existing registry or create header
        if self.registry_path.exists():
            content = self.registry_path.read_text()
            lines = content.split('\n')
            
            # Check if entry already exists (update it)
            updated = False
            for i, line in enumerate(lines):
                if wikilink in line:
                    lines[i] = new_entry.rstrip()
                    updated = True
                    break
            
            if not updated:
                # Append new entry (skip header and separator lines)
                if len(lines) >= 2:
                    lines.insert(2, new_entry.rstrip())
                else:
                    lines.append(new_entry.rstrip())
            
            content = '\n'.join(lines)
        else:
            # Create new registry with header
            content = f"""# Brief Registry

| Topic | Author | Created | Status | Version | Files |
|-------|--------|---------|--------|---------|-------|
{new_entry.rstrip()}
"""
        
        self.registry_path.write_text(content)

    async def _update_running_summary(self, brief: Brief):
        """Update the running summary (newest first)."""
        # Create summary entry
        date_header = format_date(brief.created_at)
        summary_entry = f"""## {date_header} - {brief.topic}

**BLUF:** {brief.bluf}

**Suggested Ask:** {brief.suggested_ask}

---

"""
        
        # Read existing summary or create new
        if self.running_summary_path.exists():
            existing_content = self.running_summary_path.read_text()
            
            # Check if this brief already has an entry (update it)
            header_marker = f"## {date_header} - {brief.topic}"
            if header_marker in existing_content:
                # Replace existing entry
                lines = existing_content.split('\n')
                start_idx = None
                end_idx = None
                
                for i, line in enumerate(lines):
                    if line.startswith(header_marker):
                        start_idx = i
                    elif start_idx is not None and line.startswith('---'):
                        end_idx = i + 1
                        break
                
                if start_idx is not None and end_idx is not None:
                    # Remove old entry and insert new one
                    del lines[start_idx:end_idx]
                    content = '\n'.join(lines[:start_idx]) + '\n' + summary_entry + '\n'.join(lines[start_idx:])
                else:
                    # Couldn't find end, just prepend
                    content = summary_entry + existing_content
            else:
                # Prepend new entry (newest first)
                content = summary_entry + existing_content
        else:
            # Create new running summary
            content = f"""# Running Summary

{summary_entry}"""
        
        self.running_summary_path.write_text(content)

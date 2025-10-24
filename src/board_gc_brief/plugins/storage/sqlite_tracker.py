"""SQLite storage plugin for brief metadata and version tracking."""
import json
import aiosqlite
from pathlib import Path
from typing import Optional

from board_gc_brief.models import Brief
from board_gc_brief.core.interfaces import StoragePlugin
from board_gc_brief.utils.timezone import get_chicago_time, format_iso_timestamp


class SQLiteTrackerPlugin(StoragePlugin):
    """SQLite storage plugin for tracking briefs, versions, and metrics."""

    def __init__(self, db_path: Path):
        """Initialize SQLite tracker with database path.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path

    async def initialize(self):
        """Create database tables if they don't exist."""
        async with aiosqlite.connect(self.db_path) as db:
            # Create briefs table (latest version of each topic)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS briefs (
                    brief_id TEXT PRIMARY KEY,
                    topic TEXT UNIQUE NOT NULL,
                    author TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    version INTEGER NOT NULL DEFAULT 1,
                    status TEXT NOT NULL DEFAULT 'active',
                    markdown_path TEXT,
                    pptx_path TEXT,
                    tags TEXT NOT NULL
                )
            """)

            # Create brief_versions table (full version history)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS brief_versions (
                    version_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    brief_id TEXT NOT NULL,
                    topic TEXT NOT NULL,
                    version INTEGER NOT NULL,
                    input_bullets TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    author TEXT NOT NULL,
                    FOREIGN KEY (brief_id) REFERENCES briefs(brief_id)
                )
            """)

            # Create generation_metrics table (token usage and costs)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS generation_metrics (
                    metric_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    brief_id TEXT NOT NULL,
                    model TEXT NOT NULL,
                    prompt_tokens INTEGER NOT NULL,
                    completion_tokens INTEGER NOT NULL,
                    total_tokens INTEGER NOT NULL,
                    estimated_cost REAL NOT NULL,
                    generation_time REAL NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (brief_id) REFERENCES briefs(brief_id)
                )
            """)

            await db.commit()

    async def check_duplicate(self, topic: str) -> Optional[dict]:
        """Check if a brief with this topic already exists.
        
        Args:
            topic: Brief topic to check
            
        Returns:
            Dictionary with brief metadata if exists, None otherwise
        """
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM briefs WHERE topic = ?",
                (topic,)
            )
            row = await cursor.fetchone()

            if row is None:
                return None

            # Convert row to dictionary and parse JSON fields
            result = dict(row)
            result["tags"] = json.loads(result["tags"])
            return result

    async def save_brief(self, brief: Brief, markdown_path: Path, pptx_path: Path):
        """Save or update brief metadata in the database.
        
        Args:
            brief: Brief object to save
            markdown_path: Path to markdown output file
            pptx_path: Path to PowerPoint output file
        """
        async with aiosqlite.connect(self.db_path) as db:
            # Use INSERT OR REPLACE to handle both new and updated briefs
            await db.execute("""
                INSERT OR REPLACE INTO briefs 
                (brief_id, topic, author, created_at, version, status, markdown_path, pptx_path, tags)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                brief.brief_id,
                brief.topic,
                brief.author,
                format_iso_timestamp(brief.created_at),
                brief.version,
                "active",
                str(markdown_path),
                str(pptx_path),
                json.dumps(brief.tags)
            ))
            await db.commit()

    async def save_version(self, brief: Brief, input_bullets: list[str]):
        """Save brief version history.
        
        Args:
            brief: Brief object
            input_bullets: Original input bullets for this version
        """
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT INTO brief_versions 
                (brief_id, topic, version, input_bullets, created_at, author)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                brief.brief_id,
                brief.topic,
                brief.version,
                json.dumps(input_bullets),
                format_iso_timestamp(brief.created_at),
                brief.author
            ))
            await db.commit()

    async def log_metrics(
        self,
        brief_id: str,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        generation_time: float
    ):
        """Log generation metrics for analytics.
        
        Args:
            brief_id: Brief identifier
            model: AI model used (e.g., "gpt-4o")
            prompt_tokens: Number of tokens in prompt
            completion_tokens: Number of tokens in completion
            generation_time: Time taken to generate in seconds
        """
        total_tokens = prompt_tokens + completion_tokens
        # Calculate estimated cost based on gpt-4o pricing
        # $0.0025 per 1K prompt tokens, $0.01 per 1K completion tokens
        estimated_cost = (prompt_tokens * 0.0025 + completion_tokens * 0.01) / 1000

        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT INTO generation_metrics 
                (brief_id, model, prompt_tokens, completion_tokens, total_tokens, 
                 estimated_cost, generation_time, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                brief_id,
                model,
                prompt_tokens,
                completion_tokens,
                total_tokens,
                estimated_cost,
                generation_time,
                format_iso_timestamp(get_chicago_time())
            ))
            await db.commit()

    async def save(self, brief: Brief, files: dict[str, Path]) -> None:
        """Implementation of StoragePlugin.save interface.
        
        This is the standard interface method. For SQLite tracker,
        we don't use this method directly - use save_brief, save_version,
        and log_metrics instead for more granular control.
        
        Args:
            brief: Brief to save
            files: Dictionary of output files (markdown, pptx)
        """
        markdown_path = files.get("markdown", Path(""))
        pptx_path = files.get("pptx", Path(""))
        await self.save_brief(brief, markdown_path, pptx_path)

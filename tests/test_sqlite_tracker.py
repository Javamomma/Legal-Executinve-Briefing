import pytest
import json
import aiosqlite
from pathlib import Path
from datetime import datetime
from board_gc_brief.models import Brief, Option, Risk, IRACAnalysis
from board_gc_brief.plugins.storage.sqlite_tracker import SQLiteTrackerPlugin
from board_gc_brief.utils.timezone import get_chicago_time, format_iso_timestamp


@pytest.fixture
async def tracker(tmp_path):
    """Create a temporary SQLite tracker for testing."""
    db_path = tmp_path / "test_briefs.db"
    tracker = SQLiteTrackerPlugin(db_path=db_path)
    await tracker.initialize()
    return tracker


@pytest.fixture
def sample_brief():
    """Create a sample brief for testing."""
    return Brief(
        topic="Test Topic",
        bluf="Bottom line up front",
        options=[
            Option(title="Option A", description="Description A", pros=["Pro 1"], cons=["Con 1"])
        ],
        risks=[
            Risk(description="Risk 1", mitigation="Mitigation 1", severity="medium")
        ],
        suggested_ask="Approve option A",
        author="Test Author",
        tags=["test", "board-brief"],
        created_at=get_chicago_time(),
        version=1,
        brief_id="test-brief-123"
    )


@pytest.fixture
def sample_brief_with_irac():
    """Create a sample brief with IRAC analysis."""
    irac = IRACAnalysis(
        issue="Contract validity",
        rule="UCC Article 2",
        application="Facts show compliance",
        conclusion="Contract is enforceable"
    )
    return Brief(
        topic="Legal Analysis Topic",
        bluf="Legal bottom line",
        options=[
            Option(title="Option B", description="Description B", pros=["Pro 2"], cons=["Con 2"])
        ],
        risks=[
            Risk(description="Risk 2", mitigation="Mitigation 2", severity="high")
        ],
        suggested_ask="Approve legal approach",
        irac=irac,
        author="Legal Team",
        tags=["legal", "board-brief"],
        created_at=get_chicago_time(),
        version=1,
        brief_id="test-brief-456"
    )


@pytest.mark.asyncio
async def test_initialize_creates_tables(tmp_path):
    """Test that initialize() creates all three tables."""
    db_path = tmp_path / "test_briefs.db"
    tracker = SQLiteTrackerPlugin(db_path=db_path)
    await tracker.initialize()

    # Check that all tables exist
    async with aiosqlite.connect(db_path) as db:
        # Check briefs table
        cursor = await db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='briefs'"
        )
        result = await cursor.fetchone()
        assert result is not None

        # Check brief_versions table
        cursor = await db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='brief_versions'"
        )
        result = await cursor.fetchone()
        assert result is not None

        # Check generation_metrics table
        cursor = await db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='generation_metrics'"
        )
        result = await cursor.fetchone()
        assert result is not None


@pytest.mark.asyncio
async def test_check_duplicate_returns_none_for_new_topic(tracker):
    """Test that check_duplicate returns None for a new topic."""
    result = await tracker.check_duplicate("Brand New Topic")
    assert result is None


@pytest.mark.asyncio
async def test_save_brief_stores_metadata(tracker, sample_brief):
    """Test that save_brief correctly stores brief metadata."""
    markdown_path = Path("/output/test-brief.md")
    pptx_path = Path("/output/test-brief.pptx")

    await tracker.save_brief(sample_brief, markdown_path, pptx_path)

    # Verify the brief was saved
    async with aiosqlite.connect(tracker.db_path) as db:
        cursor = await db.execute(
            "SELECT * FROM briefs WHERE brief_id = ?",
            (sample_brief.brief_id,)
        )
        result = await cursor.fetchone()
        assert result is not None

        # Check columns (brief_id, topic, author, created_at, version, status, markdown_path, pptx_path, tags)
        assert result[0] == sample_brief.brief_id
        assert result[1] == sample_brief.topic
        assert result[2] == sample_brief.author
        assert result[4] == sample_brief.version
        assert result[5] == "active"
        assert result[6] == str(markdown_path)
        assert result[7] == str(pptx_path)

        # Check tags are stored as JSON
        tags = json.loads(result[8])
        assert tags == sample_brief.tags


@pytest.mark.asyncio
async def test_check_duplicate_returns_existing_brief(tracker, sample_brief):
    """Test that check_duplicate returns metadata dict for existing topic."""
    markdown_path = Path("/output/test-brief.md")
    pptx_path = Path("/output/test-brief.pptx")

    # First, save a brief
    await tracker.save_brief(sample_brief, markdown_path, pptx_path)

    # Now check for duplicate
    result = await tracker.check_duplicate(sample_brief.topic)

    assert result is not None
    assert result["topic"] == sample_brief.topic
    assert result["brief_id"] == sample_brief.brief_id
    assert result["author"] == sample_brief.author
    assert result["version"] == sample_brief.version
    assert result["status"] == "active"
    assert result["markdown_path"] == str(markdown_path)
    assert result["pptx_path"] == str(pptx_path)
    assert result["tags"] == sample_brief.tags


@pytest.mark.asyncio
async def test_save_version_stores_history(tracker, sample_brief):
    """Test that save_version stores version history."""
    input_bullets = ["Bullet 1", "Bullet 2", "Bullet 3"]

    await tracker.save_version(sample_brief, input_bullets)

    # Verify the version was saved
    async with aiosqlite.connect(tracker.db_path) as db:
        cursor = await db.execute(
            "SELECT * FROM brief_versions WHERE brief_id = ?",
            (sample_brief.brief_id,)
        )
        result = await cursor.fetchone()
        assert result is not None

        # Check columns (version_id, brief_id, topic, version, input_bullets, created_at, author)
        assert result[1] == sample_brief.brief_id
        assert result[2] == sample_brief.topic
        assert result[3] == sample_brief.version

        # Check bullets are stored as JSON
        stored_bullets = json.loads(result[4])
        assert stored_bullets == input_bullets

        assert result[6] == sample_brief.author


@pytest.mark.asyncio
async def test_log_metrics_stores_data(tracker):
    """Test that log_metrics correctly stores generation metrics."""
    brief_id = "test-brief-789"
    model = "gpt-4o"
    prompt_tokens = 1000
    completion_tokens = 500
    generation_time = 3.5

    await tracker.log_metrics(
        brief_id=brief_id,
        model=model,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        generation_time=generation_time
    )

    # Verify the metrics were saved
    async with aiosqlite.connect(tracker.db_path) as db:
        cursor = await db.execute(
            "SELECT * FROM generation_metrics WHERE brief_id = ?",
            (brief_id,)
        )
        result = await cursor.fetchone()
        assert result is not None

        # Check columns (metric_id, brief_id, model, prompt_tokens, completion_tokens, total_tokens, estimated_cost, generation_time, created_at)
        assert result[1] == brief_id
        assert result[2] == model
        assert result[3] == prompt_tokens
        assert result[4] == completion_tokens
        assert result[5] == prompt_tokens + completion_tokens  # total_tokens

        # Check estimated cost calculation: (prompt_tokens * 0.0025 + completion_tokens * 0.01) / 1000
        expected_cost = (1000 * 0.0025 + 500 * 0.01) / 1000
        assert abs(result[6] - expected_cost) < 0.0001

        assert result[7] == generation_time


@pytest.mark.asyncio
async def test_update_brief_increments_version(tracker, sample_brief):
    """Test that updating a brief increments the version number."""
    markdown_path = Path("/output/test-brief-v1.md")
    pptx_path = Path("/output/test-brief-v1.pptx")

    # Save initial version
    await tracker.save_brief(sample_brief, markdown_path, pptx_path)
    await tracker.save_version(sample_brief, ["Bullet 1", "Bullet 2"])

    # Update the brief with a new version
    sample_brief.version = 2
    updated_markdown_path = Path("/output/test-brief-v2.md")
    updated_pptx_path = Path("/output/test-brief-v2.pptx")

    await tracker.save_brief(sample_brief, updated_markdown_path, updated_pptx_path)
    await tracker.save_version(sample_brief, ["Bullet 1", "Bullet 2", "Bullet 3"])

    # Verify the version was incremented
    async with aiosqlite.connect(tracker.db_path) as db:
        # Check briefs table has the latest version
        cursor = await db.execute(
            "SELECT version, markdown_path, pptx_path FROM briefs WHERE brief_id = ?",
            (sample_brief.brief_id,)
        )
        result = await cursor.fetchone()
        assert result[0] == 2
        assert result[1] == str(updated_markdown_path)
        assert result[2] == str(updated_pptx_path)

        # Check brief_versions table has both versions
        cursor = await db.execute(
            "SELECT COUNT(*) FROM brief_versions WHERE brief_id = ?",
            (sample_brief.brief_id,)
        )
        count = await cursor.fetchone()
        assert count[0] == 2

        # Verify both versions are stored correctly
        cursor = await db.execute(
            "SELECT version FROM brief_versions WHERE brief_id = ? ORDER BY version",
            (sample_brief.brief_id,)
        )
        versions = await cursor.fetchall()
        assert versions[0][0] == 1
        assert versions[1][0] == 2

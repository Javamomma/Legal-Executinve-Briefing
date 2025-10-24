"""Tests for Obsidian storage plugin."""
import pytest
from pathlib import Path

from board_gc_brief.models import Brief, Option, Risk
from board_gc_brief.plugins.storage.obsidian_storage import ObsidianStoragePlugin
from board_gc_brief.utils.timezone import get_chicago_time, format_date


@pytest.fixture
def vault_path(tmp_path):
    """Create a temporary vault directory."""
    return tmp_path / "vault"


@pytest.fixture
def storage(vault_path):
    """Create an Obsidian storage plugin instance."""
    return ObsidianStoragePlugin(
        vault_path=vault_path,
        briefs_root="Briefs",
        registry_path="Briefs/_Registry.md",
        running_summary_path="Briefs/_Running_Summary.md"
    )


@pytest.fixture
def sample_brief():
    """Create a sample brief for testing."""
    return Brief(
        topic="Test Brief Topic",
        bluf="This is the bottom line up front",
        options=[
            Option(
                title="Option A",
                description="First option",
                pros=["Pro 1"],
                cons=["Con 1"]
            )
        ],
        risks=[
            Risk(
                description="Risk 1",
                mitigation="Mitigation 1",
                severity="medium"
            )
        ],
        suggested_ask="Approve option A",
        author="Test Author",
        tags=["test", "board-brief"],
        created_at=get_chicago_time(),
        version=1,
        brief_id="test-brief-123"
    )


@pytest.mark.asyncio
async def test_storage_creates_directories(storage, vault_path):
    """Test that storage plugin creates necessary directories."""
    assert storage.registry_path.parent.exists()
    assert storage.running_summary_path.parent.exists()


@pytest.mark.asyncio
async def test_save_creates_registry(storage, sample_brief, vault_path):
    """Test that save creates registry file."""
    files = {
        "markdown": vault_path / "Briefs/2025/2025-10-24-test-brief.md",
        "pptx": vault_path / "Briefs/2025/2025-10-24-test-brief.pptx"
    }
    
    await storage.save(sample_brief, files)
    
    assert storage.registry_path.exists()
    
    content = storage.registry_path.read_text()
    
    # Check header
    assert "# Brief Registry" in content
    assert "| Topic | Author | Created | Status | Version | Files |" in content
    
    # Check entry (wikilink uses filename, not topic text)
    assert "[[2025-10-24-test-brief]]" in content  # wikilink
    assert "Test Author" in content
    assert format_date(sample_brief.created_at) in content
    assert "active" in content
    assert str(sample_brief.version) in content


@pytest.mark.asyncio
async def test_save_creates_running_summary(storage, sample_brief, vault_path):
    """Test that save creates running summary."""
    files = {
        "markdown": vault_path / "Briefs/2025/test-brief.md",
        "pptx": vault_path / "Briefs/2025/test-brief.pptx"
    }
    
    await storage.save(sample_brief, files)
    
    assert storage.running_summary_path.exists()
    
    content = storage.running_summary_path.read_text()
    
    # Check header
    assert "# Running Summary" in content
    
    # Check entry
    assert "Test Brief Topic" in content
    assert sample_brief.bluf in content
    assert sample_brief.suggested_ask in content
    assert "---" in content


@pytest.mark.asyncio
async def test_registry_updates_existing_entry(storage, sample_brief, vault_path):
    """Test that registry updates existing entries instead of duplicating."""
    files = {
        "markdown": vault_path / "Briefs/2025/test-brief.md",
        "pptx": vault_path / "Briefs/2025/test-brief.pptx"
    }
    
    # Save first version
    await storage.save(sample_brief, files)
    
    # Update brief
    sample_brief.version = 2
    sample_brief.bluf = "Updated BLUF"
    
    # Save again
    await storage.save(sample_brief, files)
    
    content = storage.registry_path.read_text()

    # Should only have one entry for this topic
    # Count wikilinks to ensure no duplicates
    count = content.count("[[test-brief]]")
    assert count == 1  # Only one wikilink entry
    
    # Should show version 2
    assert "| 2 |" in content


@pytest.mark.asyncio
async def test_running_summary_newest_first(storage, vault_path):
    """Test that running summary puts newest entries first."""
    # Create two briefs
    brief1 = Brief(
        topic="First Brief",
        bluf="First BLUF",
        options=[Option(title="Opt", description="Desc", pros=["P"], cons=["C"])],
        risks=[Risk(description="R", mitigation="M", severity="low")],
        suggested_ask="Ask 1",
        author="Author 1",
        tags=["test"],
        created_at=get_chicago_time(),
        version=1,
        brief_id="brief-1"
    )
    
    brief2 = Brief(
        topic="Second Brief",
        bluf="Second BLUF",
        options=[Option(title="Opt", description="Desc", pros=["P"], cons=["C"])],
        risks=[Risk(description="R", mitigation="M", severity="low")],
        suggested_ask="Ask 2",
        author="Author 2",
        tags=["test"],
        created_at=get_chicago_time(),
        version=1,
        brief_id="brief-2"
    )
    
    files = {"markdown": vault_path / "test.md", "pptx": vault_path / "test.pptx"}
    
    # Save first brief
    await storage.save(brief1, files)
    
    # Save second brief
    await storage.save(brief2, files)
    
    content = storage.running_summary_path.read_text()
    
    # Second brief should appear before first brief
    pos_second = content.find("Second Brief")
    pos_first = content.find("First Brief")
    
    assert pos_second < pos_first


@pytest.mark.asyncio
async def test_registry_wikilinks(storage, sample_brief, vault_path):
    """Test that registry uses wikilinks for topics."""
    files = {
        "markdown": vault_path / "Briefs/2025/2025-10-24-test-brief-topic.md",
        "pptx": vault_path / "Briefs/2025/test.pptx"
    }
    
    await storage.save(sample_brief, files)
    
    content = storage.registry_path.read_text()
    
    # Should contain wikilink
    assert "[[2025-10-24-test-brief-topic]]" in content


@pytest.mark.asyncio
async def test_registry_file_links(storage, sample_brief, vault_path):
    """Test that registry includes markdown and pptx file links."""
    files = {
        "markdown": vault_path / "Briefs/2025/test.md",
        "pptx": vault_path / "Briefs/2025/test.pptx"
    }
    
    await storage.save(sample_brief, files)
    
    content = storage.registry_path.read_text()
    
    # Should contain file links
    assert "[MD]" in content
    assert "[PPT]" in content
    assert "Briefs/2025/test.md" in content
    assert "Briefs/2025/test.pptx" in content


@pytest.mark.asyncio
async def test_running_summary_updates_existing(storage, sample_brief, vault_path):
    """Test that running summary updates existing entries."""
    files = {"markdown": vault_path / "test.md", "pptx": vault_path / "test.pptx"}
    
    # Save first version
    await storage.save(sample_brief, files)
    
    # Update brief
    sample_brief.bluf = "Completely new BLUF text"
    sample_brief.suggested_ask = "New ask"
    
    # Save again
    await storage.save(sample_brief, files)
    
    content = storage.running_summary_path.read_text()
    
    # Should have updated BLUF
    assert "Completely new BLUF text" in content
    assert "New ask" in content
    
    # Should not have old BLUF
    assert "This is the bottom line up front" not in content


@pytest.mark.asyncio
async def test_save_with_no_files(storage, sample_brief):
    """Test that save works even with empty files dict."""
    await storage.save(sample_brief, {})
    
    # Should still create registry and summary
    assert storage.registry_path.exists()
    assert storage.running_summary_path.exists()

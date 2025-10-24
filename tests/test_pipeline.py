"""Tests for pipeline orchestration."""
import pytest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

from board_gc_brief.models import Brief, BriefInput, Option, Risk
from board_gc_brief.core.pipeline import BriefPipeline
from board_gc_brief.utils.timezone import get_chicago_time


@pytest.fixture
def sample_input():
    """Create sample brief input."""
    return BriefInput(
        topic="Pipeline Test Topic",
        bullets=["Bullet 1", "Bullet 2"],
        author="Test Author"
    )


@pytest.fixture
def sample_brief():
    """Create sample brief."""
    return Brief(
        topic="Pipeline Test Topic",
        bluf="Test BLUF",
        options=[Option(title="Opt", description="Desc", pros=["P"], cons=["C"])],
        risks=[Risk(description="R", mitigation="M", severity="low")],
        suggested_ask="Test ask",
        author="Test Author",
        tags=["test"],
        created_at=get_chicago_time(),
        version=1,
        brief_id="test-123"
    )


@pytest.fixture
def mock_plugins(sample_input, sample_brief, tmp_path):
    """Create mock plugins for testing."""
    # Input parser
    input_parser = AsyncMock()
    input_parser.parse.return_value = sample_input
    
    # Generator
    generator = AsyncMock()
    generator.generate.return_value = sample_brief
    
    # Renderers
    markdown_renderer = AsyncMock()
    markdown_renderer.render.return_value = tmp_path / "test.md"
    
    ppt_renderer = AsyncMock()
    ppt_renderer.render.return_value = tmp_path / "test.pptx"
    
    # Storage
    sqlite_storage = AsyncMock()
    obsidian_storage = AsyncMock()
    
    return {
        "input_parser": input_parser,
        "generator": generator,
        "markdown_renderer": markdown_renderer,
        "ppt_renderer": ppt_renderer,
        "sqlite_storage": sqlite_storage,
        "obsidian_storage": obsidian_storage
    }


@pytest.mark.asyncio
async def test_pipeline_runs_all_steps(mock_plugins, tmp_path):
    """Test that pipeline executes all steps in order."""
    pipeline = BriefPipeline(
        input_parser=mock_plugins["input_parser"],
        generator=mock_plugins["generator"],
        markdown_renderer=mock_plugins["markdown_renderer"],
        ppt_renderer=mock_plugins["ppt_renderer"],
        sqlite_storage=mock_plugins["sqlite_storage"],
        obsidian_storage=mock_plugins["obsidian_storage"],
        output_dir=tmp_path
    )
    
    result = await pipeline.run()
    
    # Verify all steps were called
    mock_plugins["input_parser"].parse.assert_called_once()
    mock_plugins["generator"].generate.assert_called_once()
    mock_plugins["markdown_renderer"].render.assert_called_once()
    mock_plugins["ppt_renderer"].render.assert_called_once()
    mock_plugins["sqlite_storage"].save.assert_called_once()
    mock_plugins["obsidian_storage"].save.assert_called_once()
    
    # Verify result is the brief
    assert result.topic == "Pipeline Test Topic"


@pytest.mark.asyncio
async def test_pipeline_passes_data_correctly(mock_plugins, sample_input, sample_brief, tmp_path):
    """Test that pipeline passes data between steps correctly."""
    pipeline = BriefPipeline(
        input_parser=mock_plugins["input_parser"],
        generator=mock_plugins["generator"],
        markdown_renderer=mock_plugins["markdown_renderer"],
        ppt_renderer=mock_plugins["ppt_renderer"],
        sqlite_storage=mock_plugins["sqlite_storage"],
        obsidian_storage=mock_plugins["obsidian_storage"],
        output_dir=tmp_path
    )
    
    await pipeline.run()
    
    # Check generator received input data
    mock_plugins["generator"].generate.assert_called_with(sample_input)
    
    # Check renderers received brief
    assert mock_plugins["markdown_renderer"].render.call_args[0][0] == sample_brief
    assert mock_plugins["ppt_renderer"].render.call_args[0][0] == sample_brief
    
    # Check storage received brief and files
    sqlite_call = mock_plugins["sqlite_storage"].save.call_args
    assert sqlite_call[0][0] == sample_brief
    assert "markdown" in sqlite_call[0][1]
    assert "pptx" in sqlite_call[0][1]


@pytest.mark.asyncio
async def test_pipeline_creates_output_paths(mock_plugins, sample_brief, tmp_path):
    """Test that pipeline creates proper output file paths."""
    pipeline = BriefPipeline(
        input_parser=mock_plugins["input_parser"],
        generator=mock_plugins["generator"],
        markdown_renderer=mock_plugins["markdown_renderer"],
        ppt_renderer=mock_plugins["ppt_renderer"],
        sqlite_storage=mock_plugins["sqlite_storage"],
        obsidian_storage=mock_plugins["obsidian_storage"],
        output_dir=tmp_path
    )
    
    await pipeline.run()
    
    # Check markdown path includes year and slug
    md_call = mock_plugins["markdown_renderer"].render.call_args
    md_path = md_call[0][1]
    assert md_path.parent.name == sample_brief.created_at.strftime("%Y")
    assert "pipeline-test-topic" in md_path.name  # slugified
    assert md_path.suffix == ".md"
    
    # Check PPT path
    ppt_call = mock_plugins["ppt_renderer"].render.call_args
    ppt_path = ppt_call[0][1]
    assert ppt_path.suffix == ".pptx"


@pytest.mark.asyncio
async def test_pipeline_handles_renderer_failure(mock_plugins, tmp_path):
    """Test that pipeline continues even if one renderer fails."""
    # Make markdown renderer fail
    mock_plugins["markdown_renderer"].render.side_effect = Exception("Render failed")
    
    pipeline = BriefPipeline(
        input_parser=mock_plugins["input_parser"],
        generator=mock_plugins["generator"],
        markdown_renderer=mock_plugins["markdown_renderer"],
        ppt_renderer=mock_plugins["ppt_renderer"],
        sqlite_storage=mock_plugins["sqlite_storage"],
        obsidian_storage=mock_plugins["obsidian_storage"],
        output_dir=tmp_path
    )
    
    # Should not raise exception
    result = await pipeline.run()
    
    # Storage should still be called (with only pptx file)
    sqlite_call = mock_plugins["sqlite_storage"].save.call_args
    files = sqlite_call[0][1]
    
    # Should have pptx but not markdown
    assert "pptx" in files
    assert "markdown" not in files


@pytest.mark.asyncio
async def test_pipeline_returns_brief(mock_plugins, sample_brief, tmp_path):
    """Test that pipeline returns the generated brief."""
    pipeline = BriefPipeline(
        input_parser=mock_plugins["input_parser"],
        generator=mock_plugins["generator"],
        markdown_renderer=mock_plugins["markdown_renderer"],
        ppt_renderer=mock_plugins["ppt_renderer"],
        sqlite_storage=mock_plugins["sqlite_storage"],
        obsidian_storage=mock_plugins["obsidian_storage"],
        output_dir=tmp_path
    )
    
    result = await pipeline.run()
    
    assert isinstance(result, Brief)
    assert result == sample_brief

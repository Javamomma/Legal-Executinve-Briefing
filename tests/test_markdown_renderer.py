"""Tests for markdown renderer plugin."""
import pytest
from pathlib import Path

from board_gc_brief.models import Brief, Option, Risk, IRACAnalysis
from board_gc_brief.plugins.rendering.markdown_renderer import MarkdownRendererPlugin
from board_gc_brief.utils.timezone import get_chicago_time


@pytest.fixture
def renderer():
    """Create a markdown renderer instance."""
    return MarkdownRendererPlugin()


@pytest.fixture
def sample_brief():
    """Create a sample brief for testing."""
    return Brief(
        topic="Marketing Strategy 2025",
        bluf="Focus on digital channels with $500K budget for maximum ROI",
        options=[
            Option(
                title="Digital-First Approach",
                description="Invest heavily in social media and SEO",
                pros=["Lower cost per acquisition", "Measurable results", "Rapid iteration"],
                cons=["Requires expertise", "Competitive landscape"]
            ),
            Option(
                title="Traditional Media Mix",
                description="Combine TV, print, and digital",
                pros=["Broad reach", "Brand building"],
                cons=["Higher cost", "Harder to measure"]
            )
        ],
        risks=[
            Risk(
                description="Market saturation in digital channels",
                mitigation="Diversify across 5+ platforms and test new channels quarterly",
                severity="medium"
            ),
            Risk(
                description="Budget overruns",
                mitigation="Set hard caps per channel with weekly monitoring",
                severity="high"
            )
        ],
        suggested_ask="Approve $500K digital-first strategy with quarterly reviews",
        author="Marketing Team",
        tags=["marketing", "board-brief"],
        created_at=get_chicago_time(),
        version=1,
        brief_id="marketing-2025"
    )


@pytest.fixture
def brief_with_irac(sample_brief):
    """Create a brief with IRAC analysis."""
    sample_brief.irac = IRACAnalysis(
        issue="Are the advertising claims legally compliant?",
        rule="FTC Act Section 5 prohibits deceptive advertising",
        application="Our claims are substantiated with third-party testing",
        conclusion="Advertising approach is compliant with current regulations"
    )
    return sample_brief


@pytest.mark.asyncio
async def test_markdown_renderer_creates_file(renderer, sample_brief, tmp_path):
    """Test that markdown renderer creates output file."""
    output_path = tmp_path / "test_brief.md"
    
    result = await renderer.render(sample_brief, output_path)
    
    assert result == output_path
    assert output_path.exists()
    assert output_path.is_file()


@pytest.mark.asyncio
async def test_markdown_content_structure(renderer, sample_brief, tmp_path):
    """Test that markdown output has correct structure."""
    output_path = tmp_path / "test_brief.md"
    await renderer.render(sample_brief, output_path)
    
    content = output_path.read_text()
    
    # Check YAML frontmatter
    assert content.startswith("---")
    assert "title: Marketing Strategy 2025" in content
    assert "brief_id: marketing-2025" in content
    assert "author: Marketing Team" in content
    assert "version: 1" in content
    assert "status: active" in content
    
    # Check main sections
    assert "# Marketing Strategy 2025" in content
    assert "## BLUF (Bottom Line Up Front)" in content
    assert sample_brief.bluf in content
    
    # Check options
    assert "## Options" in content
    assert "### 1. Digital-First Approach" in content
    assert "### 2. Traditional Media Mix" in content
    assert "**Pros:**" in content
    assert "**Cons:**" in content
    assert "Lower cost per acquisition" in content
    
    # Check risks
    assert "## Risks" in content
    assert "### Risk 1: Market saturation in digital channels" in content
    assert "**Severity:** Medium" in content
    assert "**Mitigation:**" in content
    
    # Check suggested ask
    assert "## Suggested Ask" in content
    assert sample_brief.suggested_ask in content


@pytest.mark.asyncio
async def test_markdown_with_irac(renderer, brief_with_irac, tmp_path):
    """Test markdown output includes IRAC section when present."""
    output_path = tmp_path / "brief_with_irac.md"
    await renderer.render(brief_with_irac, output_path)
    
    content = output_path.read_text()
    
    # Check IRAC section
    assert "## Legal Analysis (IRAC)" in content
    assert "**Issue:** Are the advertising claims legally compliant?" in content
    assert "**Rule:** FTC Act Section 5" in content
    assert "**Application:**" in content
    assert "**Conclusion:**" in content


@pytest.mark.asyncio
async def test_markdown_creates_parent_directories(renderer, sample_brief, tmp_path):
    """Test that renderer creates parent directories if they don't exist."""
    nested_path = tmp_path / "year" / "2025" / "brief.md"
    
    # Directory doesn't exist yet
    assert not nested_path.parent.exists()
    
    result = await renderer.render(sample_brief, nested_path)
    
    # Directory should be created
    assert nested_path.parent.exists()
    assert nested_path.exists()
    assert result == nested_path


@pytest.mark.asyncio
async def test_markdown_formatting_consistency(renderer, sample_brief, tmp_path):
    """Test markdown formatting is consistent."""
    output_path = tmp_path / "test.md"
    await renderer.render(sample_brief, output_path)
    
    content = output_path.read_text()
    
    # Check list formatting
    lines = content.split('\n')
    
    # Find pros and cons sections
    pros_found = False
    cons_found = False
    for line in lines:
        if line.strip() == "**Pros:**":
            pros_found = True
        if line.strip() == "**Cons:**":
            cons_found = True
    
    assert pros_found
    assert cons_found
    
    # Check that bullets are properly formatted
    assert "- Lower cost per acquisition" in content
    assert "- Requires expertise" in content


@pytest.mark.asyncio
async def test_markdown_metadata_in_frontmatter(renderer, sample_brief, tmp_path):
    """Test that all metadata appears in YAML frontmatter."""
    output_path = tmp_path / "test.md"
    await renderer.render(sample_brief, output_path)
    
    content = output_path.read_text()
    
    # Extract frontmatter (between first two ---)
    parts = content.split("---")
    assert len(parts) >= 3
    frontmatter = parts[1]
    
    # Check all required fields
    assert "title:" in frontmatter
    assert "brief_id:" in frontmatter
    assert "author:" in frontmatter
    assert "created:" in frontmatter
    assert "tags:" in frontmatter
    assert "version:" in frontmatter
    assert "status:" in frontmatter

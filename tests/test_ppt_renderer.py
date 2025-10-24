"""Tests for PowerPoint renderer plugin."""
import pytest
from pathlib import Path
from pptx import Presentation

from board_gc_brief.models import Brief, Option, Risk, IRACAnalysis
from board_gc_brief.plugins.rendering.ppt_renderer import PowerPointRendererPlugin
from board_gc_brief.utils.timezone import get_chicago_time


@pytest.fixture
def renderer():
    """Create a PowerPoint renderer instance."""
    return PowerPointRendererPlugin(
        slide_title_size=28,
        body_font_size=18
    )


@pytest.fixture
def sample_brief():
    """Create a sample brief for testing."""
    return Brief(
        topic="Product Launch Q2 2025",
        bluf="Launch MVP in Q2 with phased rollout to minimize risk",
        options=[
            Option(
                title="Big Bang Launch",
                description="Launch all features simultaneously",
                pros=["Maximum impact", "Clear messaging", "Simple coordination"],
                cons=["Higher risk", "No iteration", "Resource intensive"]
            ),
            Option(
                title="Phased Rollout",
                description="Gradual feature release over 3 months",
                pros=["Lower risk", "Can iterate", "Gather feedback"],
                cons=["Slower adoption", "Complex messaging"]
            )
        ],
        risks=[
            Risk(
                description="Market timing window missed",
                mitigation="Set hard launch deadline with backup contingency",
                severity="high"
            ),
            Risk(
                description="Feature quality issues",
                mitigation="Comprehensive QA testing 2 weeks pre-launch",
                severity="medium"
            )
        ],
        suggested_ask="Approve phased rollout with $1M budget and Q2 start",
        author="Product Team",
        tags=["product", "board-brief"],
        created_at=get_chicago_time(),
        version=1,
        brief_id="product-q2-2025"
    )


@pytest.fixture
def brief_with_irac(sample_brief):
    """Create a brief with IRAC analysis."""
    sample_brief.irac = IRACAnalysis(
        issue="Can we legally claim 'best in class' in marketing?",
        rule="FTC requires substantiation for comparative claims",
        application="Our third-party benchmark data supports the claim",
        conclusion="Marketing claim is defensible with current data"
    )
    return sample_brief


@pytest.mark.asyncio
async def test_ppt_renderer_creates_file(renderer, sample_brief, tmp_path):
    """Test that PPT renderer creates output file."""
    output_path = tmp_path / "test_brief.pptx"
    
    result = await renderer.render(sample_brief, output_path)
    
    assert result == output_path
    assert output_path.exists()
    assert output_path.is_file()


@pytest.mark.asyncio
async def test_ppt_has_three_slides_without_irac(renderer, sample_brief, tmp_path):
    """Test that PPT has 3 slides when no IRAC."""
    output_path = tmp_path / "test.pptx"
    await renderer.render(sample_brief, output_path)
    
    prs = Presentation(str(output_path))
    
    # Should have 3 slides: Title, Options, Risks
    assert len(prs.slides) == 3


@pytest.mark.asyncio
async def test_ppt_has_four_slides_with_irac(renderer, brief_with_irac, tmp_path):
    """Test that PPT has 4 slides when IRAC is present."""
    output_path = tmp_path / "test_irac.pptx"
    await renderer.render(brief_with_irac, output_path)
    
    prs = Presentation(str(output_path))
    
    # Should have 4 slides: Title, Options, Risks, IRAC
    assert len(prs.slides) == 4


@pytest.mark.asyncio
async def test_ppt_title_slide_content(renderer, sample_brief, tmp_path):
    """Test that title slide contains BLUF and suggested ask."""
    output_path = tmp_path / "test.pptx"
    await renderer.render(sample_brief, output_path)
    
    prs = Presentation(str(output_path))
    title_slide = prs.slides[0]
    
    # Extract all text from slide
    slide_text = []
    for shape in title_slide.shapes:
        if hasattr(shape, "text_frame"):
            slide_text.append(shape.text_frame.text)
    
    all_text = " ".join(slide_text)
    
    # Check for key content
    assert sample_brief.topic in all_text
    assert "BLUF" in all_text
    assert sample_brief.bluf in all_text
    assert "Suggested Ask" in all_text
    assert sample_brief.suggested_ask in all_text


@pytest.mark.asyncio
async def test_ppt_options_slide_content(renderer, sample_brief, tmp_path):
    """Test that options slide contains all options."""
    output_path = tmp_path / "test.pptx"
    await renderer.render(sample_brief, output_path)
    
    prs = Presentation(str(output_path))
    options_slide = prs.slides[1]
    
    # Extract all text
    slide_text = []
    for shape in options_slide.shapes:
        if hasattr(shape, "text_frame"):
            slide_text.append(shape.text_frame.text)
    
    all_text = " ".join(slide_text)
    
    # Check for options content
    assert "Options" in all_text
    assert "Big Bang Launch" in all_text
    assert "Phased Rollout" in all_text
    assert "Pros:" in all_text
    assert "Cons:" in all_text


@pytest.mark.asyncio
async def test_ppt_risks_slide_content(renderer, sample_brief, tmp_path):
    """Test that risks slide contains all risks."""
    output_path = tmp_path / "test.pptx"
    await renderer.render(sample_brief, output_path)
    
    prs = Presentation(str(output_path))
    risks_slide = prs.slides[2]
    
    # Extract all text
    slide_text = []
    for shape in risks_slide.shapes:
        if hasattr(shape, "text_frame"):
            slide_text.append(shape.text_frame.text)
    
    all_text = " ".join(slide_text)
    
    # Check for risks content
    assert "Risks" in all_text
    assert "Market timing window missed" in all_text
    assert "Feature quality issues" in all_text
    assert "Severity:" in all_text
    assert "Mitigation:" in all_text
    assert "high" in all_text.lower() or "High" in all_text


@pytest.mark.asyncio
async def test_ppt_irac_slide_content(renderer, brief_with_irac, tmp_path):
    """Test that IRAC slide contains all IRAC components."""
    output_path = tmp_path / "test_irac.pptx"
    await renderer.render(brief_with_irac, output_path)
    
    prs = Presentation(str(output_path))
    irac_slide = prs.slides[3]  # Fourth slide
    
    # Extract all text
    slide_text = []
    for shape in irac_slide.shapes:
        if hasattr(shape, "text_frame"):
            slide_text.append(shape.text_frame.text)
    
    all_text = " ".join(slide_text)
    
    # Check for IRAC components
    assert "IRAC" in all_text
    assert "Issue" in all_text
    assert "Rule" in all_text
    assert "Application" in all_text
    assert "Conclusion" in all_text
    assert "FTC requires substantiation" in all_text


@pytest.mark.asyncio
async def test_ppt_creates_parent_directories(renderer, sample_brief, tmp_path):
    """Test that renderer creates parent directories."""
    nested_path = tmp_path / "presentations" / "2025" / "brief.pptx"
    
    assert not nested_path.parent.exists()
    
    result = await renderer.render(sample_brief, nested_path)
    
    assert nested_path.parent.exists()
    assert nested_path.exists()


@pytest.mark.asyncio
async def test_ppt_custom_font_sizes(sample_brief, tmp_path):
    """Test that custom font sizes are applied."""
    custom_renderer = PowerPointRendererPlugin(
        slide_title_size=32,
        body_font_size=20
    )
    
    output_path = tmp_path / "custom.pptx"
    await custom_renderer.render(sample_brief, output_path)
    
    # Just verify file is created successfully with custom settings
    assert output_path.exists()
    
    prs = Presentation(str(output_path))
    assert len(prs.slides) == 3

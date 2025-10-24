"""Tests for Jinja2 templates."""
import pytest
from pathlib import Path
from jinja2 import Environment, FileSystemLoader
from datetime import datetime

from board_gc_brief.models import Brief, Option, Risk, IRACAnalysis
from board_gc_brief.utils.timezone import get_chicago_time


@pytest.fixture
def template_env():
    """Create Jinja2 environment with templates directory."""
    templates_dir = Path(__file__).parent.parent / "src" / "board_gc_brief" / "templates"
    return Environment(loader=FileSystemLoader(templates_dir))


@pytest.fixture
def sample_brief():
    """Create a sample brief for testing."""
    return Brief(
        topic="Cloud Migration Strategy",
        bluf="Recommend hybrid cloud approach to balance cost and flexibility",
        options=[
            Option(
                title="Full Cloud Migration",
                description="Move all infrastructure to AWS",
                pros=["Scalability", "Reduced maintenance"],
                cons=["High upfront cost", "Vendor lock-in"]
            ),
            Option(
                title="Hybrid Approach",
                description="Keep critical systems on-prem, migrate non-critical",
                pros=["Lower risk", "Gradual transition"],
                cons=["Complex management"]
            )
        ],
        risks=[
            Risk(
                description="Data migration failures",
                mitigation="Implement comprehensive testing and rollback plan",
                severity="high"
            )
        ],
        suggested_ask="Approve hybrid approach with 6-month timeline and $500K budget",
        author="Arshia",
        tags=["board-brief", "tech"],
        created_at=get_chicago_time(),
        version=1,
        brief_id="test-123"
    )


def test_system_prompt_template_renders(template_env):
    """Test that system prompt template renders correctly."""
    template = template_env.get_template("system_prompt.j2")
    
    # Test without IRAC
    result = template.render(include_irac=False, include_counterarguments=True)
    assert "executive brief writer" in result.lower()
    assert "BLUF" in result
    assert "IRAC" not in result  # Should not appear when include_irac=False
    
    # Test with IRAC
    result_with_irac = template.render(include_irac=True, include_counterarguments=True)
    assert "IRAC" in result_with_irac


def test_user_prompt_template_renders(template_env):
    """Test that user prompt template renders correctly."""
    template = template_env.get_template("user_prompt.j2")
    
    result = template.render(
        topic="Test Topic",
        bullets=["Point 1", "Point 2", "Point 3"],
        include_irac=False,
        include_counterarguments=True
    )
    
    assert "Test Topic" in result
    assert "Point 1" in result
    assert "Point 2" in result
    assert "Point 3" in result
    assert "executive brief" in result.lower()


def test_brief_markdown_template_renders(template_env, sample_brief):
    """Test that markdown brief template renders correctly."""
    template = template_env.get_template("brief_markdown.j2")
    
    result = template.render(
        topic=sample_brief.topic,
        brief_id=sample_brief.brief_id,
        author=sample_brief.author,
        created_at=sample_brief.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        tags=sample_brief.tags,
        version=sample_brief.version,
        bluf=sample_brief.bluf,
        options=sample_brief.options,
        risks=sample_brief.risks,
        suggested_ask=sample_brief.suggested_ask,
        irac=sample_brief.irac
    )
    
    # Check YAML frontmatter
    assert "---" in result
    assert f"title: {sample_brief.topic}" in result
    assert f"brief_id: {sample_brief.brief_id}" in result
    assert f"author: {sample_brief.author}" in result
    
    # Check content sections
    assert "## BLUF" in result
    assert sample_brief.bluf in result
    assert "## Options" in result
    assert "Full Cloud Migration" in result
    assert "Hybrid Approach" in result
    assert "## Risks" in result
    assert "## Suggested Ask" in result
    assert sample_brief.suggested_ask in result


def test_brief_markdown_template_with_irac(template_env, sample_brief):
    """Test that markdown template includes IRAC when present."""
    # Add IRAC analysis
    sample_brief.irac = IRACAnalysis(
        issue="Contract enforceability",
        rule="UCC Article 2 governs",
        application="Facts show mutual consent",
        conclusion="Contract is valid"
    )
    
    template = template_env.get_template("brief_markdown.j2")
    
    result = template.render(
        topic=sample_brief.topic,
        brief_id=sample_brief.brief_id,
        author=sample_brief.author,
        created_at=sample_brief.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        tags=sample_brief.tags,
        version=sample_brief.version,
        bluf=sample_brief.bluf,
        options=sample_brief.options,
        risks=sample_brief.risks,
        suggested_ask=sample_brief.suggested_ask,
        irac=sample_brief.irac
    )
    
    # Check IRAC section
    assert "## Legal Analysis (IRAC)" in result
    assert "**Issue:**" in result
    assert "Contract enforceability" in result
    assert "**Rule:**" in result
    assert "**Application:**" in result
    assert "**Conclusion:**" in result

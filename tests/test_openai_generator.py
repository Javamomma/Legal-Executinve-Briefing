"""Tests for OpenAI generator plugin."""
import pytest
import json
from unittest.mock import AsyncMock, MagicMock, patch
from pathlib import Path

from board_gc_brief.models import BriefInput, Brief
from board_gc_brief.plugins.generation.openai_generator import OpenAIGeneratorPlugin


@pytest.fixture
def generator():
    """Create an OpenAI generator instance."""
    return OpenAIGeneratorPlugin(
        api_key="test-api-key",
        model="gpt-4o",
        temperature=0.2,
        max_tokens=3000
    )


@pytest.fixture
def sample_input():
    """Create sample brief input."""
    return BriefInput(
        topic="Product Launch Strategy",
        bullets=[
            "Launch new product in Q2 2025",
            "Target market: enterprise customers",
            "Budget: $2M marketing spend"
        ],
        author="Product Team",
        tags=["product", "board-brief"]
    )


@pytest.fixture
def mock_openai_response():
    """Create a mock OpenAI API response."""
    response_data = {
        "bluf": "Recommend phased product launch starting Q2 2025 with enterprise focus",
        "options": [
            {
                "title": "Full Launch",
                "description": "Launch all features simultaneously",
                "pros": ["Maximum impact", "Clear messaging"],
                "cons": ["Higher risk", "Resource intensive"]
            },
            {
                "title": "Phased Launch",
                "description": "Gradual feature rollout",
                "pros": ["Lower risk", "Iterative feedback"],
                "cons": ["Slower market penetration"]
            }
        ],
        "risks": [
            {
                "description": "Market timing misalignment",
                "mitigation": "Conduct market research and competitor analysis",
                "severity": "medium"
            }
        ],
        "suggested_ask": "Approve phased launch approach with $2M budget and Q2 timeline",
        "irac": None
    }
    
    # Create mock response structure
    mock_choice = MagicMock()
    mock_choice.message.content = json.dumps(response_data)
    
    mock_response = MagicMock()
    mock_response.choices = [mock_choice]
    
    return mock_response


@pytest.mark.asyncio
async def test_generator_initialization(generator):
    """Test that generator initializes correctly."""
    assert generator.model == "gpt-4o"
    assert generator.temperature == 0.2
    assert generator.max_tokens == 3000
    assert generator.client is not None
    assert generator.env is not None


@pytest.mark.asyncio
async def test_generate_without_irac(generator, sample_input, mock_openai_response):
    """Test generating a brief without IRAC analysis."""
    # Set include_irac explicitly to False
    sample_input.include_irac = False
    
    # Mock OpenAI API call
    with patch.object(generator.client.chat.completions, 'create', 
                     new_callable=AsyncMock, return_value=mock_openai_response):
        brief = await generator.generate(sample_input)
    
    # Verify Brief object was created correctly
    assert isinstance(brief, Brief)
    assert brief.topic == sample_input.topic
    assert brief.author == sample_input.author
    assert brief.tags == sample_input.tags
    assert brief.bluf == "Recommend phased product launch starting Q2 2025 with enterprise focus"
    assert len(brief.options) == 2
    assert len(brief.risks) == 1
    assert brief.irac is None
    assert brief.version == 1


@pytest.mark.asyncio
async def test_generate_with_irac(generator, sample_input):
    """Test generating a brief with IRAC analysis."""
    # Set include_irac explicitly to True
    sample_input.include_irac = True
    
    # Create mock response with IRAC
    response_data = {
        "bluf": "Legal analysis required for contract review",
        "options": [
            {
                "title": "Option A",
                "description": "Proceed with current terms",
                "pros": ["Fast execution"],
                "cons": ["Legal risk"]
            }
        ],
        "risks": [
            {
                "description": "Contract enforceability",
                "mitigation": "Legal review",
                "severity": "high"
            }
        ],
        "suggested_ask": "Approve legal review before signing",
        "irac": {
            "issue": "Is the contract enforceable under current terms?",
            "rule": "UCC Article 2 governs sale of goods",
            "application": "Terms meet all requirements for valid contract",
            "conclusion": "Contract is likely enforceable"
        }
    }
    
    mock_choice = MagicMock()
    mock_choice.message.content = json.dumps(response_data)
    mock_response = MagicMock()
    mock_response.choices = [mock_choice]
    
    # Mock OpenAI API call
    with patch.object(generator.client.chat.completions, 'create',
                     new_callable=AsyncMock, return_value=mock_response):
        brief = await generator.generate(sample_input)
    
    # Verify IRAC was included
    assert brief.irac is not None
    assert brief.irac.issue == "Is the contract enforceable under current terms?"
    assert brief.irac.rule == "UCC Article 2 governs sale of goods"


@pytest.mark.asyncio
async def test_should_include_irac_detection_yes(generator):
    """Test IRAC auto-detection returns True for legal topics."""
    mock_choice = MagicMock()
    mock_choice.message.content = "YES"
    mock_response = MagicMock()
    mock_response.choices = [mock_choice]
    
    with patch.object(generator.client.chat.completions, 'create',
                     new_callable=AsyncMock, return_value=mock_response):
        result = await generator._should_include_irac(
            "Contract Dispute Resolution",
            ["Legal claim filed", "Review contract terms"]
        )
    
    assert result is True


@pytest.mark.asyncio
async def test_should_include_irac_detection_no(generator):
    """Test IRAC auto-detection returns False for non-legal topics."""
    mock_choice = MagicMock()
    mock_choice.message.content = "NO"
    mock_response = MagicMock()
    mock_response.choices = [mock_choice]
    
    with patch.object(generator.client.chat.completions, 'create',
                     new_callable=AsyncMock, return_value=mock_response):
        result = await generator._should_include_irac(
            "Marketing Campaign",
            ["Launch social media ads", "Target Gen Z audience"]
        )
    
    assert result is False


@pytest.mark.asyncio
async def test_should_include_irac_fallback_on_error(generator):
    """Test IRAC detection falls back to False on API error."""
    # Mock API call that raises an exception
    with patch.object(generator.client.chat.completions, 'create',
                     new_callable=AsyncMock, side_effect=Exception("API error")):
        result = await generator._should_include_irac("Test Topic", ["Bullet 1"])
    
    assert result is False


@pytest.mark.asyncio
async def test_generate_with_auto_irac_detection(generator, sample_input, mock_openai_response):
    """Test generating brief with automatic IRAC detection."""
    # Leave include_irac as None (auto-detect)
    sample_input.include_irac = None
    
    # Mock both IRAC detection and generation calls
    detection_mock = MagicMock()
    detection_mock.choices = [MagicMock(message=MagicMock(content="NO"))]
    
    async def mock_create(*args, **kwargs):
        # First call is IRAC detection, second is generation
        if "Does this topic require legal analysis?" in kwargs['messages'][0]['content']:
            return detection_mock
        return mock_openai_response
    
    with patch.object(generator.client.chat.completions, 'create',
                     new_callable=AsyncMock, side_effect=mock_create):
        brief = await generator.generate(sample_input)
    
    assert isinstance(brief, Brief)
    assert brief.irac is None  # Because detection returned NO

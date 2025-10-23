import pytest
from datetime import datetime
from board_gc_brief.models import BriefInput, Brief, Option, Risk, IRACAnalysis


def test_brief_input_validation():
    # Valid input
    input_data = BriefInput(
        topic="Budget Reallocation",
        bullets=["Point 1", "Point 2"],
        author="Test"
    )
    assert input_data.topic == "Budget Reallocation"
    assert len(input_data.bullets) == 2

    # Invalid: topic too short
    with pytest.raises(ValueError):
        BriefInput(topic="Hi", bullets=["Point"])

    # Invalid: no bullets
    with pytest.raises(ValueError):
        BriefInput(topic="Valid Topic", bullets=[])

    # Invalid: topic too long (max 500 chars)
    with pytest.raises(ValueError):
        BriefInput(topic="x" * 501, bullets=["Point"])


def test_option_model():
    opt = Option(
        title="Option A",
        description="Do this thing",
        pros=["Pro 1", "Pro 2"],
        cons=["Con 1"]
    )
    assert opt.title == "Option A"
    assert len(opt.pros) == 2


def test_risk_model():
    risk = Risk(
        description="Market volatility",
        mitigation="Hedge positions",
        severity="high"
    )
    assert risk.severity == "high"

    # Invalid severity
    with pytest.raises(ValueError):
        Risk(description="Test", mitigation="Test", severity="critical")


def test_irac_analysis():
    irac = IRACAnalysis(
        issue="Contract validity",
        rule="UCC Article 2",
        application="Facts show...",
        conclusion="Contract is enforceable"
    )
    assert irac.issue == "Contract validity"


def test_brief_model():
    brief = Brief(
        topic="Test Topic",
        bluf="Bottom line up front",
        options=[
            Option(title="A", description="Desc", pros=["P1"], cons=["C1"])
        ],
        risks=[
            Risk(description="R1", mitigation="M1", severity="low")
        ],
        suggested_ask="Approve option A",
        author="Test",
        tags=["test"],
        created_at=datetime.now(),
        version=1,
        brief_id="test-123"
    )
    assert brief.topic == "Test Topic"
    assert len(brief.options) == 1
    assert brief.irac is None  # Optional field


def test_brief_model_with_irac():
    """Test Brief model with IRAC analysis included."""
    irac = IRACAnalysis(
        issue="Whether the contract is valid",
        rule="UCC Article 2 governs sales of goods",
        application="The agreement involves sale of goods and meets all requirements",
        conclusion="The contract is valid and enforceable"
    )

    brief = Brief(
        topic="Contract Validity Analysis",
        bluf="Contract is valid and enforceable",
        options=[
            Option(title="Proceed", description="Move forward", pros=["Valid"], cons=["None"])
        ],
        risks=[
            Risk(description="Counterparty risk", mitigation="Due diligence", severity="low")
        ],
        suggested_ask="Approve contract execution",
        irac=irac,
        author="Legal Team",
        tags=["legal", "contract"],
        created_at=datetime.now(),
        version=1,
        brief_id="test-456"
    )

    assert brief.irac is not None
    assert brief.irac.issue == "Whether the contract is valid"
    assert brief.irac.conclusion == "The contract is valid and enforceable"

"""Tests for LLM generation."""

from pathlib import Path

import pytest

from ebay_dental_cli.config import Settings
from ebay_dental_cli.llm import LLMGenerator


@pytest.fixture
def settings():
    """Create test settings."""
    return Settings(ebay_env="sandbox", llm_provider=None)


@pytest.fixture
def generator(settings):
    """Create LLM generator."""
    return LLMGenerator(settings)


@pytest.mark.asyncio
async def test_dry_run_generation(generator):
    """Test dry-run mode generates placeholder."""
    result = await generator.generate_listing([Path("test.jpg")], dry_run=True)
    assert "[DRY RUN]" in result.title
    assert result.condition == "NEW"
    assert isinstance(result.item_specifics, dict)
    assert isinstance(result.warnings, list)


@pytest.mark.asyncio
async def test_no_provider_uses_dry_run(generator):
    """Test that no provider falls back to dry-run."""
    result = await generator.generate_listing([Path("test.jpg")])
    assert "[DRY RUN]" in result.title


def test_restricted_keywords_detection(generator):
    """Test restricted item detection."""
    response_text = """{
        "title": "Dental Anesthetic Needle Syringe",
        "description": "Prescription device for amalgam",
        "condition": "NEW",
        "item_specifics": {"Type": "Medical"},
        "warnings": [],
        "expiration_date_visible": false,
        "is_consumable": false
    }"""

    result = generator._parse_llm_response(response_text)
    assert len(result.warnings) > 0
    assert any("anesthetic" in w.lower() or "needle" in w.lower() for w in result.warnings)


def test_consumable_expiration_check(generator):
    """Test consumable expiration date checking."""
    response_text = """{
        "title": "Nitrile Exam Gloves Medium Box",
        "description": "High quality nitrile gloves",
        "condition": "NEW",
        "item_specifics": {"Size": "Medium"},
        "warnings": [],
        "expiration_date_visible": false,
        "is_consumable": true
    }"""

    result = generator._parse_llm_response(response_text)
    assert result.requires_expiration_date is True
    assert any("expiration" in w.lower() for w in result.warnings)

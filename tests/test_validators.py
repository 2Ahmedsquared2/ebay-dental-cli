"""Tests for validators and checklists."""

import pytest

from ebay_dental_cli.models import ListingGeneration, PriceConfig
from ebay_dental_cli.validators import run_pre_publish_checklist, validate_pricing


def test_validate_pricing_success():
    """Test valid pricing."""
    price = PriceConfig(starting_price=100, reserve_price=120, buy_it_now_price=150)
    valid, errors = validate_pricing(price)
    assert valid is True
    assert len(errors) == 0


def test_validate_pricing_failure():
    """Test invalid pricing."""
    price = PriceConfig(starting_price=100, buy_it_now_price=120)
    valid, errors = validate_pricing(price)
    assert valid is False
    assert len(errors) > 0


def test_pre_publish_checklist_pass():
    """Test checklist with no issues."""
    generation = ListingGeneration(
        title="Test Item", description="Test", condition="NEW"
    )
    price = PriceConfig(starting_price=100, buy_it_now_price=150)
    passed, issues = run_pre_publish_checklist(generation, price, True, False)
    
    assert passed is True
    assert len(issues) == 0


def test_pre_publish_checklist_warnings():
    """Test checklist with warnings."""
    generation = ListingGeneration(
        title="Dental Needle",
        description="Test",
        condition="NEW",
        warnings=["Restricted item"],
        requires_expiration_date=True,
    )
    price = PriceConfig(starting_price=100, buy_it_now_price=120)
    passed, issues = run_pre_publish_checklist(generation, price, False, True)
    
    assert passed is False
    assert len(issues) > 0
    assert any("warning" in str(i).lower() for i in issues)
    assert any("production" in str(i).lower() for i in issues)


def test_pre_publish_checklist_missing_policies():
    """Test checklist with missing policies."""
    generation = ListingGeneration(
        title="Test", description="Test", condition="NEW"
    )
    price = PriceConfig(starting_price=100, buy_it_now_price=150)
    passed, issues = run_pre_publish_checklist(generation, price, False, False)
    
    assert passed is False
    assert any("policies" in str(i).lower() for i in issues)

"""Tests for Pydantic models."""

import pytest

from ebay_dental_cli.models import ListingGeneration, PriceConfig


def test_price_config_validation():
    """Test price validation rules."""
    valid = PriceConfig(starting_price=100, reserve_price=120, buy_it_now_price=150)
    errors = valid.validate_prices()
    assert len(errors) == 0

    invalid_reserve = PriceConfig(starting_price=100, reserve_price=50)
    errors = invalid_reserve.validate_prices()
    assert len(errors) == 1
    assert "Reserve price must be greater" in errors[0]

    invalid_bin = PriceConfig(starting_price=100, buy_it_now_price=120)
    errors = invalid_bin.validate_prices()
    assert len(errors) == 1
    assert "30% above" in errors[0]

    invalid_bin_reserve = PriceConfig(
        starting_price=100, reserve_price=150, buy_it_now_price=140
    )
    errors = invalid_bin_reserve.validate_prices()
    assert len(errors) == 1
    assert "greater than reserve" in errors[0]


def test_listing_generation_title_truncation():
    """Test title is truncated to 80 chars."""
    long_title = "A" * 100
    listing = ListingGeneration(
        title=long_title, description="Test", condition="NEW"
    )
    assert len(listing.truncated_title) == 80


def test_listing_generation_defaults():
    """Test default values."""
    listing = ListingGeneration(title="Test Title", description="Test Description")
    assert listing.condition == "NEW"
    assert listing.item_specifics == {}
    assert listing.warnings == []
    assert listing.requires_expiration_date is False

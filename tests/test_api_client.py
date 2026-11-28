"""Tests for API client."""

import httpx
import pytest
import respx
from pathlib import Path

from ebay_dental_cli.api_client import EbayAPIClient
from ebay_dental_cli.auth import EbayOAuth
from ebay_dental_cli.config import Settings


@pytest.fixture
def settings(tmp_path):
    """Create test settings."""
    return Settings(
        ebay_env="sandbox",
        ebay_client_id="test_id",
        ebay_client_secret="test_secret",
        ebay_user_refresh_token="test_refresh_token",
    )


@pytest.fixture
def oauth(settings, tmp_path):
    """Create OAuth instance."""
    oauth = EbayOAuth(settings)
    oauth.tokens_file = tmp_path / "tokens.json"
    return oauth


@pytest.fixture
def api_client(settings, oauth):
    """Create API client."""
    return EbayAPIClient(settings, oauth)


@respx.mock
@pytest.mark.asyncio
async def test_get_category_suggestions(api_client, settings):
    """Test getting category suggestions."""
    respx.post(f"{settings.oauth_base_url}/oauth2/token").mock(
        return_value=httpx.Response(
            200,
            json={"access_token": "test_token", "expires_in": 7200, "token_type": "Bearer"},
        )
    )

    mock_response = {
        "categorySuggestions": [
            {
                "category": {
                    "categoryId": "11786",
                    "categoryName": "Dental Equipment",
                    "categoryTreeId": "0",
                }
            }
        ]
    }

    respx.get(f"{settings.api_base_url}/commerce/taxonomy/v1/get_category_suggestions").mock(
        return_value=httpx.Response(200, json=mock_response)
    )

    suggestions = await api_client.get_category_suggestions("dental scaler")
    assert len(suggestions) == 1
    assert suggestions[0].category_id == "11786"
    assert suggestions[0].category_name == "Dental Equipment"


@respx.mock
@pytest.mark.asyncio
async def test_search_items(api_client, settings):
    """Test Browse API search."""
    respx.post(f"{settings.oauth_base_url}/oauth2/token").mock(
        return_value=httpx.Response(
            200,
            json={"access_token": "test_token", "expires_in": 7200, "token_type": "Bearer"},
        )
    )

    mock_response = {
        "total": 2,
        "itemSummaries": [
            {
                "title": "Dental Scaler",
                "price": {"value": "29.99", "currency": "USD"},
                "condition": "NEW",
                "bidCount": 0,
            },
            {
                "title": "Professional Scaler Set",
                "price": {"value": "49.99", "currency": "USD"},
                "condition": "USED_EXCELLENT",
                "bidCount": 3,
            },
        ],
    }

    respx.get(f"{settings.api_base_url}/buy/browse/v1/item_summary/search").mock(
        return_value=httpx.Response(200, json=mock_response)
    )

    result = await api_client.search_items("dental scaler", limit=10)
    assert result["total"] == 2
    assert len(result["itemSummaries"]) == 2
    assert result["itemSummaries"][0]["title"] == "Dental Scaler"


@respx.mock
@pytest.mark.asyncio
async def test_create_or_replace_inventory_item(api_client, settings):
    """Test creating inventory item."""
    respx.post(f"{settings.oauth_base_url}/oauth2/token").mock(
        return_value=httpx.Response(
            200,
            json={
                "access_token": "test_token",
                "expires_in": 7200,
                "token_type": "Bearer",
                "refresh_token": "refresh",
                "refresh_token_expires_in": 86400,
            },
        )
    )

    respx.put(f"{settings.api_base_url}/sell/inventory/v1/inventory_item/TEST-SKU").mock(
        return_value=httpx.Response(204)
    )

    inventory_data = {
        "product": {"title": "Test Item", "description": "Test"},
        "condition": "NEW",
        "availability": {"shipToLocationAvailability": {"quantity": 1}},
    }

    await api_client.create_or_replace_inventory_item("TEST-SKU", inventory_data)


@respx.mock
@pytest.mark.asyncio
async def test_create_offer(api_client, settings):
    """Test creating offer."""
    respx.post(f"{settings.oauth_base_url}/oauth2/token").mock(
        return_value=httpx.Response(
            200,
            json={
                "access_token": "test_token",
                "expires_in": 7200,
                "token_type": "Bearer",
                "refresh_token": "refresh",
                "refresh_token_expires_in": 86400,
            },
        )
    )

    respx.post(f"{settings.api_base_url}/sell/inventory/v1/offer").mock(
        return_value=httpx.Response(200, json={"offerId": "123456789"})
    )

    offer_data = {
        "sku": "TEST-SKU",
        "marketplaceId": "EBAY_US",
        "format": "AUCTION",
        "categoryId": "12345",
    }

    offer_id = await api_client.create_offer(offer_data)
    assert offer_id == "123456789"


@respx.mock
@pytest.mark.asyncio
async def test_list_offers(api_client, settings):
    """Test listing offers."""
    respx.post(f"{settings.oauth_base_url}/oauth2/token").mock(
        return_value=httpx.Response(
            200,
            json={
                "access_token": "test_token",
                "expires_in": 7200,
                "token_type": "Bearer",
                "refresh_token": "refresh",
                "refresh_token_expires_in": 86400,
            },
        )
    )

    mock_response = {
        "total": 1,
        "offers": [
            {
                "offerId": "123456",
                "sku": "DENTAL-001",
                "status": "PUBLISHED",
                "format": "AUCTION",
            }
        ],
    }

    respx.get(f"{settings.api_base_url}/sell/inventory/v1/offer").mock(
        return_value=httpx.Response(200, json=mock_response)
    )

    result = await api_client.list_offers()
    assert result["total"] == 1
    assert len(result["offers"]) == 1

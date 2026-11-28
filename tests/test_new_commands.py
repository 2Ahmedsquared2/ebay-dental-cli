"""Tests for new CLI commands: withdraw, update, delete, bulk."""

import csv
import json
from pathlib import Path

import httpx
import pytest
import respx

from ebay_dental_cli.api_client import EbayAPIClient
from ebay_dental_cli.auth import EbayOAuth
from ebay_dental_cli.config import Settings
from ebay_dental_cli.models import BulkListingRow, BulkResult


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


@pytest.fixture
def mock_token_response():
    """Mock OAuth token response."""
    return {
        "access_token": "test_token",
        "expires_in": 7200,
        "token_type": "Bearer",
        "refresh_token": "refresh",
        "refresh_token_expires_in": 86400,
    }


# Withdraw tests


@respx.mock
@pytest.mark.asyncio
async def test_withdraw_offer_success(api_client, settings, mock_token_response):
    """Test withdrawing an offer successfully."""
    respx.post(f"{settings.oauth_base_url}/oauth2/token").mock(
        return_value=httpx.Response(200, json=mock_token_response)
    )

    respx.post(
        f"{settings.api_base_url}/sell/inventory/v1/offer/123456/withdraw"
    ).mock(return_value=httpx.Response(204))

    await api_client.withdraw_offer("123456")


@respx.mock
@pytest.mark.asyncio
async def test_withdraw_offer_not_found(api_client, settings, mock_token_response):
    """Test withdrawing non-existent offer."""
    respx.post(f"{settings.oauth_base_url}/oauth2/token").mock(
        return_value=httpx.Response(200, json=mock_token_response)
    )

    respx.post(
        f"{settings.api_base_url}/sell/inventory/v1/offer/999999/withdraw"
    ).mock(return_value=httpx.Response(404, json={"errors": [{"message": "Not found"}]}))

    with pytest.raises(httpx.HTTPStatusError):
        await api_client.withdraw_offer("999999")


# Update tests


@respx.mock
@pytest.mark.asyncio
async def test_update_offer_success(api_client, settings, mock_token_response):
    """Test updating an offer successfully."""
    respx.post(f"{settings.oauth_base_url}/oauth2/token").mock(
        return_value=httpx.Response(200, json=mock_token_response)
    )

    update_data = {
        "offerId": "123456",
        "sku": "TEST-SKU",
        "pricingSummary": {
            "auctionStartPrice": {"value": "49.99", "currency": "USD"}
        },
    }

    respx.put(f"{settings.api_base_url}/sell/inventory/v1/offer/123456").mock(
        return_value=httpx.Response(204)
    )

    await api_client.update_offer("123456", update_data)


@respx.mock
@pytest.mark.asyncio
async def test_get_inventory_item(api_client, settings, mock_token_response):
    """Test getting inventory item by SKU."""
    respx.post(f"{settings.oauth_base_url}/oauth2/token").mock(
        return_value=httpx.Response(200, json=mock_token_response)
    )

    mock_inventory = {
        "sku": "TEST-SKU",
        "product": {
            "title": "Test Item",
            "description": "Test description",
        },
        "condition": "NEW",
    }

    respx.get(
        f"{settings.api_base_url}/sell/inventory/v1/inventory_item/TEST-SKU"
    ).mock(return_value=httpx.Response(200, json=mock_inventory))

    result = await api_client.get_inventory_item("TEST-SKU")
    assert result["sku"] == "TEST-SKU"
    assert result["product"]["title"] == "Test Item"


# Delete tests


@respx.mock
@pytest.mark.asyncio
async def test_delete_offer_success(api_client, settings, mock_token_response):
    """Test deleting an offer successfully."""
    respx.post(f"{settings.oauth_base_url}/oauth2/token").mock(
        return_value=httpx.Response(200, json=mock_token_response)
    )

    respx.delete(f"{settings.api_base_url}/sell/inventory/v1/offer/123456").mock(
        return_value=httpx.Response(204)
    )

    await api_client.delete_offer("123456")


@respx.mock
@pytest.mark.asyncio
async def test_delete_inventory_item(api_client, settings, mock_token_response):
    """Test deleting an inventory item."""
    respx.post(f"{settings.oauth_base_url}/oauth2/token").mock(
        return_value=httpx.Response(200, json=mock_token_response)
    )

    respx.delete(
        f"{settings.api_base_url}/sell/inventory/v1/inventory_item/TEST-SKU"
    ).mock(return_value=httpx.Response(204))

    await api_client.delete_inventory_item("TEST-SKU")


@respx.mock
@pytest.mark.asyncio
async def test_delete_published_offer_fails(api_client, settings, mock_token_response):
    """Test that deleting a published offer fails appropriately."""
    respx.post(f"{settings.oauth_base_url}/oauth2/token").mock(
        return_value=httpx.Response(200, json=mock_token_response)
    )

    respx.delete(f"{settings.api_base_url}/sell/inventory/v1/offer/123456").mock(
        return_value=httpx.Response(
            409,
            json={
                "errors": [
                    {"message": "Cannot delete published offer"}
                ]
            },
        )
    )

    with pytest.raises(httpx.HTTPStatusError):
        await api_client.delete_offer("123456")


# Bulk tests


@respx.mock
@pytest.mark.asyncio
async def test_bulk_create_inventory_items(api_client, settings, mock_token_response):
    """Test bulk creating inventory items."""
    respx.post(f"{settings.oauth_base_url}/oauth2/token").mock(
        return_value=httpx.Response(200, json=mock_token_response)
    )

    requests = [
        {
            "sku": "TEST-1",
            "product": {"title": "Item 1"},
            "condition": "NEW",
        },
        {
            "sku": "TEST-2",
            "product": {"title": "Item 2"},
            "condition": "NEW",
        },
    ]

    mock_response = {
        "responses": [
            {"sku": "TEST-1", "statusCode": 200},
            {"sku": "TEST-2", "statusCode": 200},
        ]
    }

    respx.post(
        f"{settings.api_base_url}/sell/inventory/v1/bulk_create_or_replace_inventory_item"
    ).mock(return_value=httpx.Response(200, json=mock_response))

    result = await api_client.bulk_create_or_replace_inventory_item(requests)
    assert len(result["responses"]) == 2


@respx.mock
@pytest.mark.asyncio
async def test_bulk_create_offers(api_client, settings, mock_token_response):
    """Test bulk creating offers."""
    respx.post(f"{settings.oauth_base_url}/oauth2/token").mock(
        return_value=httpx.Response(200, json=mock_token_response)
    )

    requests = [
        {
            "sku": "TEST-1",
            "marketplaceId": "EBAY_US",
            "format": "AUCTION",
        },
        {
            "sku": "TEST-2",
            "marketplaceId": "EBAY_US",
            "format": "AUCTION",
        },
    ]

    mock_response = {
        "responses": [
            {"offerId": "111111", "statusCode": 200},
            {"offerId": "222222", "statusCode": 200},
        ]
    }

    respx.post(
        f"{settings.api_base_url}/sell/inventory/v1/bulk_create_offer"
    ).mock(return_value=httpx.Response(200, json=mock_response))

    result = await api_client.bulk_create_offer(requests)
    assert len(result["responses"]) == 2
    assert result["responses"][0]["offerId"] == "111111"


@respx.mock
@pytest.mark.asyncio
async def test_bulk_publish_offers(api_client, settings, mock_token_response):
    """Test bulk publishing offers."""
    respx.post(f"{settings.oauth_base_url}/oauth2/token").mock(
        return_value=httpx.Response(200, json=mock_token_response)
    )

    requests = [
        {"offerId": "111111"},
        {"offerId": "222222"},
    ]

    mock_response = {
        "responses": [
            {"listingId": "333333", "statusCode": 200},
            {"listingId": "444444", "statusCode": 200},
        ]
    }

    respx.post(
        f"{settings.api_base_url}/sell/inventory/v1/bulk_publish_offer"
    ).mock(return_value=httpx.Response(200, json=mock_response))

    result = await api_client.bulk_publish_offer(requests)
    assert len(result["responses"]) == 2
    assert result["responses"][0]["listingId"] == "333333"


@respx.mock
@pytest.mark.asyncio
async def test_bulk_partial_failure(api_client, settings, mock_token_response):
    """Test bulk operation with partial failures."""
    respx.post(f"{settings.oauth_base_url}/oauth2/token").mock(
        return_value=httpx.Response(200, json=mock_token_response)
    )

    requests = [
        {"offerId": "111111"},
        {"offerId": "222222"},
        {"offerId": "333333"},
    ]

    mock_response = {
        "responses": [
            {"listingId": "444444", "statusCode": 200},
            {
                "statusCode": 400,
                "errors": [{"message": "Invalid pricing"}],
            },
            {"listingId": "555555", "statusCode": 200},
        ]
    }

    respx.post(
        f"{settings.api_base_url}/sell/inventory/v1/bulk_publish_offer"
    ).mock(return_value=httpx.Response(200, json=mock_response))

    result = await api_client.bulk_publish_offer(requests)
    assert len(result["responses"]) == 3
    assert result["responses"][0]["listingId"] == "444444"
    assert "errors" in result["responses"][1]
    assert result["responses"][2]["listingId"] == "555555"


# Model tests


def test_bulk_listing_row_validation():
    """Test BulkListingRow validation."""
    valid_row = BulkListingRow(
        photos=["item.jpg"],
        starting_price=29.99,
        reserve_price=40.0,
        buy_it_now_price=50.0,
    )
    assert valid_row.starting_price == 29.99

    with pytest.raises(Exception):
        BulkListingRow(photos=["item.jpg"], starting_price=-10)


def test_bulk_listing_row_to_price_config():
    """Test converting BulkListingRow to PriceConfig."""
    row = BulkListingRow(
        photos=["item.jpg"],
        starting_price=100.0,
        reserve_price=120.0,
        buy_it_now_price=150.0,
    )
    
    price_config = row.to_price_config()
    assert price_config.starting_price == 100.0
    assert price_config.reserve_price == 120.0
    assert price_config.buy_it_now_price == 150.0


def test_bulk_listing_row_defaults():
    """Test BulkListingRow defaults."""
    row = BulkListingRow(photos=["item.jpg"], starting_price=50.0)
    assert row.duration == "DAYS_7"
    assert row.reserve_price is None
    assert row.buy_it_now_price is None


def test_bulk_result_model():
    """Test BulkResult model."""
    success = BulkResult(
        row_number=1,
        sku="TEST-001",
        status="success",
        offer_id="123456",
        listing_id="789012",
    )
    assert success.status == "success"
    assert success.error is None

    failure = BulkResult(
        row_number=2,
        sku="TEST-002",
        status="failed",
        error="Validation failed",
    )
    assert failure.status == "failed"
    assert failure.offer_id is None


def test_bulk_csv_parsing(tmp_path):
    """Test parsing bulk CSV file."""
    csv_file = tmp_path / "test.csv"
    with open(csv_file, "w", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "photos",
                "starting_price",
                "reserve_price",
                "buy_it_now_price",
                "sku",
                "duration",
            ],
        )
        writer.writeheader()
        writer.writerow(
            {
                "photos": "photo1.jpg;photo2.jpg",
                "starting_price": "29.99",
                "reserve_price": "",
                "buy_it_now_price": "",
                "sku": "TEST-001",
                "duration": "DAYS_7",
            }
        )

    rows = []
    with open(csv_file) as f:
        reader = csv.DictReader(f)
        for row_dict in reader:
            row_dict["photos"] = row_dict["photos"].split(";")
            # Convert empty strings to None for optional fields
            for key in ["reserve_price", "buy_it_now_price", "title_override", "description_override", "expiry"]:
                if key in row_dict and row_dict[key] == "":
                    row_dict[key] = None
            rows.append(BulkListingRow(**row_dict))

    assert len(rows) == 1
    assert len(rows[0].photos) == 2
    assert rows[0].starting_price == 29.99


def test_bulk_json_parsing(tmp_path):
    """Test parsing bulk JSON file."""
    json_file = tmp_path / "test.json"
    data = [
        {
            "photos": ["photo1.jpg"],
            "starting_price": 49.99,
            "sku": "TEST-001",
            "duration": "DAYS_10",
        }
    ]
    with open(json_file, "w") as f:
        json.dump(data, f)

    with open(json_file) as f:
        loaded = json.load(f)
        rows = [BulkListingRow(**item) for item in loaded]

    assert len(rows) == 1
    assert rows[0].starting_price == 49.99
    assert rows[0].duration == "DAYS_10"

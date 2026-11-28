"""Tests for OAuth authentication."""

import json
from datetime import datetime, timedelta
from pathlib import Path

import httpx
import pytest
import respx

from ebay_dental_cli.auth import EbayOAuth
from ebay_dental_cli.config import Settings
from ebay_dental_cli.models import StoredTokens


@pytest.fixture
def settings(tmp_path):
    """Create test settings."""
    tokens_file = tmp_path / "test_tokens.json"
    return Settings(
        ebay_env="sandbox",
        ebay_client_id="test_client_id",
        ebay_client_secret="test_client_secret",
        ebay_ru_name="Test-App",
    )


@pytest.fixture
def oauth(settings, tmp_path):
    """Create OAuth instance with temp tokens file."""
    oauth = EbayOAuth(settings)
    oauth.tokens_file = tmp_path / "test_tokens.json"
    return oauth


@respx.mock
@pytest.mark.asyncio
async def test_get_app_token(oauth, settings):
    """Test getting application token."""
    mock_response = {
        "access_token": "test_app_token_12345",
        "expires_in": 7200,
        "token_type": "Bearer",
    }

    respx.post(f"{settings.oauth_base_url}/oauth2/token").mock(
        return_value=httpx.Response(200, json=mock_response)
    )

    token = await oauth.get_app_token()
    assert token == "test_app_token_12345"
    assert oauth.tokens_file.exists()


@respx.mock
@pytest.mark.asyncio
async def test_exchange_code_for_token(oauth, settings):
    """Test exchanging auth code for user token."""
    mock_response = {
        "access_token": "test_user_token_67890",
        "expires_in": 7200,
        "token_type": "Bearer",
        "refresh_token": "test_refresh_token",
        "refresh_token_expires_in": 86400,
    }

    respx.post(f"{settings.oauth_base_url}/oauth2/token").mock(
        return_value=httpx.Response(200, json=mock_response)
    )

    token = await oauth.exchange_code_for_token("test_auth_code")
    assert token == "test_user_token_67890"


@respx.mock
@pytest.mark.asyncio
async def test_get_user_token_with_refresh(oauth, settings):
    """Test getting user token with refresh."""
    tokens = StoredTokens(
        user_refresh_token="existing_refresh_token",
        user_access_token="old_token",
        user_access_token_expires_at=datetime.now() - timedelta(hours=1),
    )
    oauth._save_tokens(tokens)

    mock_response = {
        "access_token": "refreshed_user_token",
        "expires_in": 7200,
        "token_type": "Bearer",
    }

    respx.post(f"{settings.oauth_base_url}/oauth2/token").mock(
        return_value=httpx.Response(200, json=mock_response)
    )

    token = await oauth.get_user_token()
    assert token == "refreshed_user_token"


def test_get_user_auth_url(oauth, settings):
    """Test generating user auth URL."""
    url = oauth.get_user_auth_url()
    assert settings.oauth_base_url in url
    assert "client_id" in url
    assert "redirect_uri" in url
    assert "response_type=code" in url


def test_basic_auth_header(oauth):
    """Test Basic Auth header generation."""
    header = oauth._basic_auth_header()
    assert header.startswith("Basic ")
    assert len(header) > 10

"""OAuth authentication for eBay APIs."""

import base64
import json
import webbrowser
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional
from urllib.parse import urlencode

import httpx
from rich.console import Console

from .config import Settings
from .models import StoredTokens, TokenResponse

console = Console()


class EbayOAuth:
    """Handle eBay OAuth flows and token management."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.tokens_file = settings.tokens_file

    def _load_tokens(self) -> StoredTokens:
        """Load tokens from local file."""
        if not self.tokens_file.exists():
            return StoredTokens()

        try:
            with open(self.tokens_file) as f:
                data = json.load(f)
                return StoredTokens(**data)
        except Exception as e:
            console.print(f"[yellow]Warning: Could not load tokens: {e}[/yellow]")
            return StoredTokens()

    def _save_tokens(self, tokens: StoredTokens) -> None:
        """Save tokens to local file."""
        with open(self.tokens_file, "w") as f:
            json.dump(tokens.model_dump(mode="json"), f, indent=2, default=str)
        console.print(f"[green]Tokens saved to {self.tokens_file}[/green]")

    def _basic_auth_header(self) -> str:
        """Generate Basic Auth header for OAuth requests."""
        if not self.settings.ebay_client_id or not self.settings.ebay_client_secret:
            raise ValueError("EBAY_CLIENT_ID and EBAY_CLIENT_SECRET must be set")

        credentials = f"{self.settings.ebay_client_id}:{self.settings.ebay_client_secret}"
        encoded = base64.b64encode(credentials.encode()).decode()
        return f"Basic {encoded}"

    async def get_app_token(self, force_refresh: bool = False) -> str:
        """Get application token (client credentials flow)."""
        tokens = self._load_tokens()

        if (
            not force_refresh
            and tokens.app_token
            and tokens.app_token_expires_at
            and tokens.app_token_expires_at > datetime.now() + timedelta(minutes=5)
        ):
            return tokens.app_token

        url = f"{self.settings.oauth_base_url}/oauth2/token"
        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "Authorization": self._basic_auth_header(),
        }
        data = {
            "grant_type": "client_credentials",
            "scope": "https://api.ebay.com/oauth/api_scope",
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(url, headers=headers, data=data)
            response.raise_for_status()
            token_data = TokenResponse(**response.json())

        tokens.app_token = token_data.access_token
        tokens.app_token_expires_at = datetime.now() + timedelta(
            seconds=token_data.expires_in
        )
        self._save_tokens(tokens)

        console.print("[green]✓[/green] Application token obtained")
        return token_data.access_token

    def get_user_auth_url(self) -> str:
        """Generate user authorization URL."""
        if not self.settings.ebay_ru_name:
            raise ValueError("EBAY_RU_NAME must be set for user authorization")

        params = {
            "client_id": self.settings.ebay_client_id,
            "redirect_uri": self.settings.ebay_ru_name,
            "response_type": "code",
            "scope": " ".join(
                [
                    "https://api.ebay.com/oauth/api_scope",
                    "https://api.ebay.com/oauth/api_scope/sell.inventory",
                    "https://api.ebay.com/oauth/api_scope/sell.account",
                    "https://api.ebay.com/oauth/api_scope/sell.fulfillment",
                    "https://api.ebay.com/oauth/api_scope/sell.marketing",
                    "https://api.ebay.com/oauth/api_scope/commerce.catalog.readonly",
                ]
            ),
        }

        return f"{self.settings.oauth_base_url}/oauth2/authorize?{urlencode(params)}"

    async def exchange_code_for_token(self, code: str) -> str:
        """Exchange authorization code for user access token."""
        url = f"{self.settings.oauth_base_url}/oauth2/token"
        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "Authorization": self._basic_auth_header(),
        }
        data = {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": self.settings.ebay_ru_name,
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(url, headers=headers, data=data)
            response.raise_for_status()
            token_data = TokenResponse(**response.json())

        tokens = self._load_tokens()
        tokens.user_access_token = token_data.access_token
        tokens.user_access_token_expires_at = datetime.now() + timedelta(
            seconds=token_data.expires_in
        )
        if token_data.refresh_token:
            tokens.user_refresh_token = token_data.refresh_token
            tokens.user_refresh_token_expires_at = datetime.now() + timedelta(
                seconds=token_data.refresh_token_expires_in or 0
            )
        self._save_tokens(tokens)

        console.print("[green]✓[/green] User access token obtained")
        return token_data.access_token

    async def get_user_token(self, force_refresh: bool = False) -> str:
        """Get user access token, refreshing if needed."""
        tokens = self._load_tokens()

        if (
            not force_refresh
            and tokens.user_access_token
            and tokens.user_access_token_expires_at
            and tokens.user_access_token_expires_at
            > datetime.now() + timedelta(minutes=5)
        ):
            return tokens.user_access_token

        refresh_token = (
            tokens.user_refresh_token or self.settings.ebay_user_refresh_token
        )
        if not refresh_token:
            raise ValueError(
                "No refresh token available. Please complete user authorization flow."
            )

        url = f"{self.settings.oauth_base_url}/oauth2/token"
        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "Authorization": self._basic_auth_header(),
        }
        data = {
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
            "scope": " ".join(
                [
                    "https://api.ebay.com/oauth/api_scope",
                    "https://api.ebay.com/oauth/api_scope/sell.inventory",
                    "https://api.ebay.com/oauth/api_scope/sell.account",
                    "https://api.ebay.com/oauth/api_scope/sell.fulfillment",
                    "https://api.ebay.com/oauth/api_scope/sell.marketing",
                    "https://api.ebay.com/oauth/api_scope/commerce.catalog.readonly",
                ]
            ),
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(url, headers=headers, data=data)
            response.raise_for_status()
            token_data = TokenResponse(**response.json())

        tokens.user_access_token = token_data.access_token
        tokens.user_access_token_expires_at = datetime.now() + timedelta(
            seconds=token_data.expires_in
        )
        if token_data.refresh_token:
            tokens.user_refresh_token = token_data.refresh_token
            tokens.user_refresh_token_expires_at = datetime.now() + timedelta(
                seconds=token_data.refresh_token_expires_in or 0
            )
        self._save_tokens(tokens)

        console.print("[green]✓[/green] User token refreshed")
        return token_data.access_token

    def start_user_auth_flow(self) -> None:
        """Start user authorization flow by opening browser."""
        auth_url = self.get_user_auth_url()
        console.print("\n[bold]User Authorization Flow[/bold]")
        console.print("Opening browser to authorize access...")
        console.print(f"\nIf browser doesn't open, visit:\n{auth_url}\n")
        webbrowser.open(auth_url)
        console.print(
            "After authorization, copy the authorization code from the redirect URL"
        )

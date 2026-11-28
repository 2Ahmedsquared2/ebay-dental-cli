"""eBay API client for various API endpoints."""

import base64
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx
from rich.console import Console

from .auth import EbayOAuth
from .config import Settings
from .models import CategorySuggestion, ImageUploadResponse

console = Console()


class EbayAPIClient:
    """Client for eBay REST APIs."""

    def __init__(self, settings: Settings, oauth: EbayOAuth):
        self.settings = settings
        self.oauth = oauth
        self.base_url = settings.api_base_url

    async def _get_headers(self, use_user_token: bool = False) -> Dict[str, str]:
        """Get headers with appropriate token."""
        if use_user_token:
            token = await self.oauth.get_user_token()
        else:
            token = await self.oauth.get_app_token()

        return {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    async def upload_image(self, image_path: Path) -> ImageUploadResponse:
        """Upload image via Commerce Media API createImageFromFile."""
        if not image_path.exists():
            raise FileNotFoundError(f"Image not found: {image_path}")

        with open(image_path, "rb") as f:
            image_data = f.read()

        encoded_image = base64.b64encode(image_data).decode("utf-8")

        url = f"{self.base_url}/commerce/media/v1_beta/image"
        headers = await self._get_headers(use_user_token=True)
        headers["Content-Type"] = "application/json"

        payload = {"image": encoded_image}

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()

        return ImageUploadResponse(
            image_id=data.get("imageId"), image_url=data["imageUrl"]
        )

    async def get_category_suggestions(
        self, query: str, limit: int = 5
    ) -> List[CategorySuggestion]:
        """Get category suggestions using Taxonomy API."""
        url = f"{self.base_url}/commerce/taxonomy/v1/get_category_suggestions"
        headers = await self._get_headers()

        params = {"q": query, "limit": limit}

        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=headers, params=params)
            response.raise_for_status()
            data = response.json()

        suggestions = []
        for item in data.get("categorySuggestions", []):
            category = item.get("category", {})
            suggestions.append(
                CategorySuggestion(
                    category_id=category["categoryId"],
                    category_name=category["categoryName"],
                    category_tree_id=category["categoryTreeId"],
                )
            )

        return suggestions

    async def get_category_aspects(self, category_id: str) -> Dict[str, Any]:
        """Get required aspects for a category."""
        url = f"{self.base_url}/commerce/taxonomy/v1/category_tree/0/get_item_aspects_for_category"
        headers = await self._get_headers()
        params = {"category_id": category_id}

        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=headers, params=params)
            response.raise_for_status()
            return response.json()

    async def create_or_replace_inventory_item(
        self, sku: str, inventory_data: Dict[str, Any]
    ) -> None:
        """Create or replace inventory item."""
        url = f"{self.base_url}/sell/inventory/v1/inventory_item/{sku}"
        headers = await self._get_headers(use_user_token=True)

        async with httpx.AsyncClient() as client:
            response = await client.put(url, headers=headers, json=inventory_data)
            response.raise_for_status()

    async def create_offer(self, offer_data: Dict[str, Any]) -> str:
        """Create an offer and return offer ID."""
        url = f"{self.base_url}/sell/inventory/v1/offer"
        headers = await self._get_headers(use_user_token=True)

        async with httpx.AsyncClient() as client:
            response = await client.post(url, headers=headers, json=offer_data)
            response.raise_for_status()
            return response.json()["offerId"]

    async def publish_offer(self, offer_id: str) -> Dict[str, Any]:
        """Publish an offer to eBay."""
        url = f"{self.base_url}/sell/inventory/v1/offer/{offer_id}/publish"
        headers = await self._get_headers(use_user_token=True)

        async with httpx.AsyncClient() as client:
            response = await client.post(url, headers=headers)
            response.raise_for_status()
            return response.json()

    async def list_offers(
        self, limit: int = 25, offset: int = 0
    ) -> Dict[str, Any]:
        """List offers."""
        url = f"{self.base_url}/sell/inventory/v1/offer"
        headers = await self._get_headers(use_user_token=True)
        params = {"limit": limit, "offset": offset}

        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=headers, params=params)
            response.raise_for_status()
            return response.json()

    async def get_offer(self, offer_id: str) -> Dict[str, Any]:
        """Get offer details."""
        url = f"{self.base_url}/sell/inventory/v1/offer/{offer_id}"
        headers = await self._get_headers(use_user_token=True)

        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=headers)
            response.raise_for_status()
            return response.json()

    async def withdraw_offer(self, offer_id: str) -> None:
        """Withdraw (end) an offer."""
        url = f"{self.base_url}/sell/inventory/v1/offer/{offer_id}/withdraw"
        headers = await self._get_headers(use_user_token=True)

        async with httpx.AsyncClient() as client:
            response = await client.post(url, headers=headers)
            response.raise_for_status()

    async def delete_inventory_item(self, sku: str) -> None:
        """Delete inventory item."""
        url = f"{self.base_url}/sell/inventory/v1/inventory_item/{sku}"
        headers = await self._get_headers(use_user_token=True)

        async with httpx.AsyncClient() as client:
            response = await client.delete(url, headers=headers)
            response.raise_for_status()

    async def list_fulfillment_policies(self) -> Dict[str, Any]:
        """List fulfillment policies."""
        url = f"{self.base_url}/sell/account/v1/fulfillment_policy"
        headers = await self._get_headers(use_user_token=True)
        params = {"marketplace_id": "EBAY_US"}

        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=headers, params=params)
            response.raise_for_status()
            return response.json()

    async def list_payment_policies(self) -> Dict[str, Any]:
        """List payment policies."""
        url = f"{self.base_url}/sell/account/v1/payment_policy"
        headers = await self._get_headers(use_user_token=True)
        params = {"marketplace_id": "EBAY_US"}

        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=headers, params=params)
            response.raise_for_status()
            return response.json()

    async def list_return_policies(self) -> Dict[str, Any]:
        """List return policies."""
        url = f"{self.base_url}/sell/account/v1/return_policy"
        headers = await self._get_headers(use_user_token=True)
        params = {"marketplace_id": "EBAY_US"}

        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=headers, params=params)
            response.raise_for_status()
            return response.json()

    async def list_locations(self) -> Dict[str, Any]:
        """List merchant locations."""
        url = f"{self.base_url}/sell/account/v1/location"
        headers = await self._get_headers(use_user_token=True)

        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=headers)
            response.raise_for_status()
            return response.json()

    async def search_items(
        self, query: str, limit: int = 10, category_ids: Optional[str] = None
    ) -> Dict[str, Any]:
        """Search for items using Browse API (for comps)."""
        url = f"{self.base_url}/buy/browse/v1/item_summary/search"
        headers = await self._get_headers()

        params = {"q": query, "limit": limit}
        if category_ids:
            params["category_ids"] = category_ids

        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=headers, params=params)
            response.raise_for_status()
            return response.json()

    async def update_offer(
        self, offer_id: str, update_data: Dict[str, Any]
    ) -> None:
        """Update an existing offer."""
        url = f"{self.base_url}/sell/inventory/v1/offer/{offer_id}"
        headers = await self._get_headers(use_user_token=True)

        async with httpx.AsyncClient() as client:
            response = await client.put(url, headers=headers, json=update_data)
            response.raise_for_status()

    async def get_inventory_item(self, sku: str) -> Dict[str, Any]:
        """Get inventory item by SKU."""
        url = f"{self.base_url}/sell/inventory/v1/inventory_item/{sku}"
        headers = await self._get_headers(use_user_token=True)

        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=headers)
            response.raise_for_status()
            return response.json()

    async def delete_offer(self, offer_id: str) -> None:
        """Delete an offer."""
        url = f"{self.base_url}/sell/inventory/v1/offer/{offer_id}"
        headers = await self._get_headers(use_user_token=True)

        async with httpx.AsyncClient() as client:
            response = await client.delete(url, headers=headers)
            response.raise_for_status()

    async def bulk_create_or_replace_inventory_item(
        self, requests: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Bulk create or replace inventory items (max 25)."""
        url = f"{self.base_url}/sell/inventory/v1/bulk_create_or_replace_inventory_item"
        headers = await self._get_headers(use_user_token=True)

        payload = {"requests": requests}

        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            return response.json()

    async def bulk_create_offer(
        self, requests: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Bulk create offers (max 25)."""
        url = f"{self.base_url}/sell/inventory/v1/bulk_create_offer"
        headers = await self._get_headers(use_user_token=True)

        payload = {"requests": requests}

        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            return response.json()

    async def bulk_publish_offer(
        self, requests: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Bulk publish offers (max 25)."""
        url = f"{self.base_url}/sell/inventory/v1/bulk_publish_offer"
        headers = await self._get_headers(use_user_token=True)

        payload = {"requests": requests}

        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            return response.json()

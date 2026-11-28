"""Pydantic models for eBay API requests and responses."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class TokenResponse(BaseModel):
    """OAuth token response."""

    access_token: str
    expires_in: int
    token_type: str
    refresh_token: Optional[str] = None
    refresh_token_expires_in: Optional[int] = None


class StoredTokens(BaseModel):
    """Tokens stored in local file."""

    app_token: Optional[str] = None
    app_token_expires_at: Optional[datetime] = None
    user_access_token: Optional[str] = None
    user_access_token_expires_at: Optional[datetime] = None
    user_refresh_token: Optional[str] = None
    user_refresh_token_expires_at: Optional[datetime] = None


class ImageUploadResponse(BaseModel):
    """Response from Commerce Media API createImageFromFile."""

    image_id: Optional[str] = None
    image_url: str = Field(..., description="EPS image URL")


class CategorySuggestion(BaseModel):
    """Category suggestion from Taxonomy API."""

    category_id: str
    category_name: str
    category_tree_id: str


class ListingGeneration(BaseModel):
    """AI-generated listing data."""

    title: str
    description: str
    condition: str = Field(
        default="NEW",
        description="Item condition (NEW, USED_EXCELLENT, etc.)",
    )
    item_specifics: Dict[str, str] = Field(default_factory=dict)
    
    @property
    def truncated_title(self) -> str:
        """Return title truncated to 80 characters."""
        return self.title[:80]
    suggested_category_id: Optional[str] = None
    suggested_category_name: Optional[str] = None
    warnings: List[str] = Field(
        default_factory=list, description="Warnings about restricted items"
    )
    requires_expiration_date: bool = Field(
        default=False, description="Whether consumable requires expiration date"
    )


class PriceConfig(BaseModel):
    """Pricing configuration for listing."""

    starting_price: float = Field(..., gt=0, description="Starting/minimum price")
    reserve_price: Optional[float] = Field(
        None, gt=0, description="Reserve price (optional)"
    )
    buy_it_now_price: Optional[float] = Field(
        None, gt=0, description="Buy It Now price (optional)"
    )

    def validate_prices(self) -> List[str]:
        """Validate price rules and return any errors."""
        errors = []

        if self.reserve_price and self.reserve_price < self.starting_price:
            errors.append("Reserve price must be greater than starting price")

        if self.buy_it_now_price and self.buy_it_now_price < self.starting_price * 1.3:
            errors.append(
                "Buy It Now price must be at least 30% above starting price for auctions"
            )

        if (
            self.reserve_price
            and self.buy_it_now_price
            and self.buy_it_now_price < self.reserve_price
        ):
            errors.append("Buy It Now price must be greater than reserve price")

        return errors


class InventoryItem(BaseModel):
    """eBay inventory item."""

    sku: str
    product: Dict[str, Any]
    condition: str
    availability: Dict[str, Any]


class Offer(BaseModel):
    """eBay offer."""

    offer_id: Optional[str] = None
    sku: str
    marketplace_id: str = "EBAY_US"
    format: str = "AUCTION"
    listing_description: str
    listing_duration: str = "DAYS_7"
    listing_policies: Dict[str, str]
    pricing_summary: Dict[str, Any]
    merchant_location_key: str
    category_id: str
    tax: Optional[Dict[str, Any]] = None


class ListingPreview(BaseModel):
    """Preview of listing payloads without publishing."""

    inventory_item: Dict[str, Any]
    offer: Dict[str, Any]
    publish_params: Dict[str, Any]


class BulkListingRow(BaseModel):
    """Single row from bulk listing file."""

    photos: List[str] = Field(..., description="Photo file paths")
    starting_price: float = Field(..., gt=0, description="Starting price")
    reserve_price: Optional[float] = Field(None, gt=0, description="Reserve price")
    buy_it_now_price: Optional[float] = Field(None, gt=0, description="Buy It Now")
    sku: Optional[str] = Field(None, description="Custom SKU")
    duration: str = Field(default="DAYS_7", description="Listing duration")
    title_override: Optional[str] = Field(None, description="Override generated title")
    description_override: Optional[str] = Field(
        None, description="Override generated description"
    )
    expiry: Optional[str] = Field(None, description="Expiration date if consumable")

    def to_price_config(self) -> PriceConfig:
        """Convert to PriceConfig for validation."""
        return PriceConfig(
            starting_price=self.starting_price,
            reserve_price=self.reserve_price,
            buy_it_now_price=self.buy_it_now_price,
        )


class BulkResult(BaseModel):
    """Result of bulk operation."""

    row_number: int
    sku: str
    status: str = Field(description="success, failed, skipped")
    offer_id: Optional[str] = None
    listing_id: Optional[str] = None
    error: Optional[str] = None

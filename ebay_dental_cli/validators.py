"""Validation and checklist functions for dental supply listings."""

from typing import Dict, List, Tuple

from rich.console import Console
from rich.table import Table

from .models import ListingGeneration, PriceConfig

console = Console()


def validate_pricing(price_config: PriceConfig) -> Tuple[bool, List[str]]:
    """Validate pricing rules."""
    errors = price_config.validate_prices()
    return len(errors) == 0, errors


def run_pre_publish_checklist(
    generation: ListingGeneration,
    price_config: PriceConfig,
    policies_configured: bool,
    is_production: bool,
) -> Tuple[bool, List[str]]:
    """Run pre-publish checklist and return (passed, issues)."""
    issues = []

    if generation.warnings:
        issues.append(f"⚠️  {len(generation.warnings)} warnings detected")

    if generation.requires_expiration_date:
        issues.append("⚠️  Expiration date may be required but not visible")

    if not policies_configured:
        issues.append("❌ Business policies not configured")

    pricing_valid, pricing_errors = validate_pricing(price_config)
    if not pricing_valid:
        issues.extend([f"❌ {err}" for err in pricing_errors])

    if is_production:
        issues.append(
            "⚠️  PRODUCTION environment - listing will go live on real eBay"
        )

    return len(issues) == 0, issues


def print_checklist_table(
    generation: ListingGeneration,
    price_config: PriceConfig,
    policies_configured: bool,
    is_production: bool,
) -> None:
    """Print pre-publish checklist as a table."""
    table = Table(title="Pre-Publish Checklist", show_header=True)
    table.add_column("Check", style="cyan")
    table.add_column("Status", style="bold")
    table.add_column("Details")

    table.add_row(
        "Restricted Items",
        "⚠️  Warning" if generation.warnings else "✓ Pass",
        f"{len(generation.warnings)} warnings" if generation.warnings else "None",
    )

    table.add_row(
        "Expiration Date",
        "⚠️  Check" if generation.requires_expiration_date else "✓ Pass",
        "Required for consumables" if generation.requires_expiration_date else "N/A",
    )

    table.add_row(
        "Condition", "✓ Set", generation.condition if generation.condition else "NEW"
    )

    pricing_valid, _ = validate_pricing(price_config)
    table.add_row(
        "Pricing Rules",
        "✓ Valid" if pricing_valid else "❌ Invalid",
        f"Start: ${price_config.starting_price:.2f}",
    )

    if price_config.buy_it_now_price:
        bin_ok = price_config.buy_it_now_price >= price_config.starting_price * 1.3
        table.add_row(
            "Buy It Now",
            "✓ Valid" if bin_ok else "❌ < 130%",
            f"${price_config.buy_it_now_price:.2f}",
        )

    if price_config.reserve_price:
        table.add_row(
            "Reserve", "✓ Set", f"${price_config.reserve_price:.2f}"
        )

    table.add_row(
        "Business Policies",
        "✓ Set" if policies_configured else "❌ Missing",
        "Fulfillment, Payment, Return",
    )

    table.add_row(
        "Environment",
        "⚠️  PRODUCTION" if is_production else "✓ Sandbox",
        "Live eBay" if is_production else "Test environment",
    )

    console.print(table)


def format_comps_table(items: List[Dict], title: str = "Comparable Listings") -> Table:
    """Format comparables search results as a table."""
    table = Table(title=title, show_header=True)
    table.add_column("Title", style="cyan", max_width=50)
    table.add_column("Price", style="green", justify="right")
    table.add_column("Condition", style="yellow")
    table.add_column("Bids", justify="right")

    for item in items:
        title_text = item.get("title", "N/A")
        price = item.get("price", {})
        price_str = f"${price.get('value', 0):.2f}" if price else "N/A"
        condition = item.get("condition", "N/A")
        bid_count = item.get("bidCount", 0)

        table.add_row(title_text[:50], price_str, condition, str(bid_count))

    return table

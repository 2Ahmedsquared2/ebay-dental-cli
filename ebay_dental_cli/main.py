"""Main CLI entry point for eBay Dental CLI."""

import asyncio
import json
import sys
from pathlib import Path
from typing import List, Optional

import typer
from rich.console import Console
from rich.json import JSON
from rich.panel import Panel
from rich.table import Table

from . import __version__
from .api_client import EbayAPIClient
from .auth import EbayOAuth
from .config import get_settings
from .llm import LLMGenerator
from .models import ListingGeneration, PriceConfig
from .validators import (
    format_comps_table,
    print_checklist_table,
    run_pre_publish_checklist,
)

app = typer.Typer(
    name="ebay",
    help="eBay Dental CLI - AI-powered dental supply listing tool",
    add_completion=False,
)
console = Console()


def version_callback(value: bool):
    """Print version and exit."""
    if value:
        console.print(f"eBay Dental CLI v{__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: Optional[bool] = typer.Option(
        None, "--version", "-v", callback=version_callback, help="Show version"
    ),
):
    """eBay Dental CLI - AI-powered tool for selling dental supplies on eBay."""
    pass


@app.command()
def publish(
    photos: List[Path] = typer.Argument(..., help="Photo file paths", exists=True),
    starting_price: float = typer.Option(..., "--start", help="Starting/minimum price"),
    reserve: Optional[float] = typer.Option(None, "--reserve", help="Reserve price"),
    buy_it_now: Optional[float] = typer.Option(
        None, "--bin", help="Buy It Now price"
    ),
    duration: str = typer.Option("DAYS_7", "--duration", help="Listing duration"),
    sku: Optional[str] = typer.Option(None, "--sku", help="Custom SKU"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Preview without publishing"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation prompts"),
):
    """
    Publish dental supply listing end-to-end.
    
    Workflow: Upload photos → Generate listing → Validate → Create offer → Publish
    
    Example:
        ebay publish item.jpg --start 29.99 --bin 49.99 --dry-run
        ebay publish *.jpg --start 150 --reserve 200 --yes
    """
    asyncio.run(_publish_async(photos, starting_price, reserve, buy_it_now, duration, sku, dry_run, yes))


async def _publish_async(
    photos: List[Path],
    starting_price: float,
    reserve: Optional[float],
    buy_it_now: Optional[float],
    duration: str,
    sku: Optional[str],
    dry_run: bool,
    yes: bool,
):
    """Async implementation of publish command."""
    settings = get_settings()
    oauth = EbayOAuth(settings)
    api_client = EbayAPIClient(settings, oauth)
    llm_gen = LLMGenerator(settings)

    console.print(Panel.fit("🦷 eBay Dental Publish Workflow", style="bold cyan"))

    console.print(f"\n[bold]Step 1:[/bold] Uploading {len(photos)} photo(s)...")
    image_urls = []
    if not dry_run:
        try:
            for photo in photos:
                result = await api_client.upload_image(photo)
                image_urls.append(result.image_url)
                console.print(f"  ✓ Uploaded: {photo.name}")
        except Exception as e:
            console.print(f"[red]✗ Photo upload failed: {e}[/red]")
            raise typer.Exit(1)
    else:
        console.print("  [yellow]DRY RUN - Skipping upload[/yellow]")
        image_urls = ["https://eps.ebay.com/dummy/image.jpg"] * len(photos)

    console.print("\n[bold]Step 2:[/bold] Generating listing content...")
    try:
        generation = await llm_gen.generate_listing(photos, dry_run=dry_run or not settings.llm_provider)
        console.print(f"  ✓ Title: {generation.truncated_title}")
        console.print(f"  ✓ Condition: {generation.condition}")
        if generation.warnings:
            console.print(f"\n  [yellow]Warnings:[/yellow]")
            for warning in generation.warnings:
                console.print(f"    {warning}")
    except Exception as e:
        console.print(f"[red]✗ Generation failed: {e}[/red]")
        raise typer.Exit(1)

    console.print("\n[bold]Step 3:[/bold] Applying pricing...")
    price_config = PriceConfig(
        starting_price=starting_price,
        reserve_price=reserve,
        buy_it_now_price=buy_it_now,
    )
    console.print(f"  Starting: ${starting_price:.2f}")
    if reserve:
        console.print(f"  Reserve: ${reserve:.2f}")
    if buy_it_now:
        console.print(f"  Buy It Now: ${buy_it_now:.2f}")

    console.print("\n[bold]Step 4:[/bold] Getting category suggestion...")
    if not dry_run:
        try:
            suggestions = await api_client.get_category_suggestions(generation.truncated_title)
            if suggestions:
                generation.suggested_category_id = suggestions[0].category_id
                generation.suggested_category_name = suggestions[0].category_name
                console.print(f"  ✓ Suggested: {suggestions[0].category_name} ({suggestions[0].category_id})")
            else:
                console.print("  [yellow]No category suggestions found[/yellow]")
        except Exception as e:
            console.print(f"  [yellow]Category suggestion failed: {e}[/yellow]")
    else:
        generation.suggested_category_id = "12345"
        generation.suggested_category_name = "Dental Equipment"
        console.print("  [yellow]DRY RUN - Using placeholder category[/yellow]")

    console.print("\n[bold]Step 5:[/bold] Running pre-publish checklist...")
    policies_configured = False
    if not dry_run:
        try:
            fulfillment = await api_client.list_fulfillment_policies()
            payment = await api_client.list_payment_policies()
            return_pol = await api_client.list_return_policies()
            locations = await api_client.list_locations()
            policies_configured = all([
                fulfillment.get("fulfillmentPolicies"),
                payment.get("paymentPolicies"),
                return_pol.get("returnPolicies"),
                locations.get("locations"),
            ])
        except Exception as e:
            console.print(f"  [yellow]Could not check policies: {e}[/yellow]")

    print_checklist_table(generation, price_config, policies_configured, not settings.is_sandbox)
    
    passed, issues = run_pre_publish_checklist(
        generation, price_config, policies_configured, not settings.is_sandbox
    )

    if issues:
        console.print("\n[yellow]Issues detected:[/yellow]")
        for issue in issues:
            console.print(f"  {issue}")

    console.print("\n[bold]Step 6:[/bold] Building listing payloads...")
    if not sku:
        from datetime import datetime
        sku = f"DENTAL-{datetime.now().strftime('%Y%m%d%H%M%S')}"

    inventory_payload = {
        "product": {
            "title": generation.truncated_title,
            "description": generation.description,
            "imageUrls": image_urls,
            "aspects": generation.item_specifics,
        },
        "condition": generation.condition,
        "availability": {"shipToLocationAvailability": {"quantity": 1}},
    }

    offer_payload = {
        "sku": sku,
        "marketplaceId": "EBAY_US",
        "format": "AUCTION",
        "listingDescription": generation.description,
        "listingDuration": duration,
        "pricingSummary": {
            "auctionStartPrice": {"value": str(starting_price), "currency": "USD"},
        },
        "categoryId": generation.suggested_category_id or "12345",
        "merchantLocationKey": "default",
        "listingPolicies": {
            "fulfillmentPolicyId": "default",
            "paymentPolicyId": "default",
            "returnPolicyId": "default",
        },
    }

    if reserve:
        offer_payload["pricingSummary"]["auctionReservePrice"] = {
            "value": str(reserve),
            "currency": "USD",
        }

    if buy_it_now:
        offer_payload["pricingSummary"]["price"] = {
            "value": str(buy_it_now),
            "currency": "USD",
        }

    console.print(f"  ✓ SKU: {sku}")
    console.print("\n[bold]Preview:[/bold]")
    console.print(JSON(json.dumps({"inventory": inventory_payload, "offer": offer_payload}, indent=2)))

    if dry_run:
        console.print("\n[green]✓ DRY RUN complete - no listing created[/green]")
        return

    if not settings.is_sandbox and not yes:
        console.print("\n[bold red]⚠️  PRODUCTION ENVIRONMENT[/bold red]")
        confirm = typer.confirm("Publish to LIVE eBay?")
        if not confirm:
            console.print("[yellow]Cancelled[/yellow]")
            raise typer.Exit(0)

    console.print("\n[bold]Step 7:[/bold] Creating inventory item...")
    try:
        await api_client.create_or_replace_inventory_item(sku, inventory_payload)
        console.print(f"  ✓ Inventory item created: {sku}")
    except Exception as e:
        console.print(f"[red]✗ Failed to create inventory: {e}[/red]")
        raise typer.Exit(1)

    console.print("\n[bold]Step 8:[/bold] Creating offer...")
    try:
        offer_id = await api_client.create_offer(offer_payload)
        console.print(f"  ✓ Offer created: {offer_id}")
    except Exception as e:
        console.print(f"[red]✗ Failed to create offer: {e}[/red]")
        raise typer.Exit(1)

    console.print("\n[bold]Step 9:[/bold] Publishing offer...")
    try:
        result = await api_client.publish_offer(offer_id)
        listing_id = result.get("listingId", "unknown")
        console.print(f"\n[bold green]✓ PUBLISHED![/bold green]")
        console.print(f"  Listing ID: {listing_id}")
        console.print(f"  Offer ID: {offer_id}")
        console.print(f"  SKU: {sku}")
        
        env_name = "sandbox" if settings.is_sandbox else "www"
        console.print(f"\n  View at: https://{env_name}.ebay.com/itm/{listing_id}")
    except Exception as e:
        console.print(f"[red]✗ Failed to publish: {e}[/red]")
        raise typer.Exit(1)


@app.command()
def price(
    query: str = typer.Argument(..., help="Item description or search query"),
    min_price: float = typer.Option(
        0, "--min", help="Your minimum acceptable price"
    ),
    category: Optional[str] = typer.Option(
        None, "--category", help="Category ID filter"
    ),
    limit: int = typer.Option(10, "--limit", help="Number of results"),
):
    """
    Research pricing for an item using live comparables.
    
    Searches active listings and recommends starting/reserve prices.
    For sold prices, check the eBay public search link provided.
    
    Examples:
        ebay price "NSK Pana Max handpiece" --min 100
        ebay price "Hu-Friedy scaler" --category 11786
        ebay price "nitrile gloves medium" --min 15 --limit 20
    """
    asyncio.run(_price_async(query, min_price, category, limit))


async def _price_async(
    query: str, min_price: float, category: Optional[str], limit: int
):
    """Async implementation of price command."""
    settings = get_settings()
    oauth = EbayOAuth(settings)
    api_client = EbayAPIClient(settings, oauth)

    console.print(Panel.fit(f"💰 Pricing Research: {query}", style="bold cyan"))

    console.print("\n[bold]Searching active listings...[/bold]")
    try:
        result = await api_client.search_items(query, limit=limit, category_ids=category)
        items = result.get("itemSummaries", [])
        
        if not items:
            console.print("[yellow]No active listings found[/yellow]")
            raise typer.Exit(0)

        console.print(f"Found {len(items)} active listings\n")
        
        prices = []
        for item in items:
            if "price" in item and "value" in item["price"]:
                prices.append(float(item["price"]["value"]))

        table = format_comps_table(items, "Active Comparable Listings")
        console.print(table)

        if prices:
            prices.sort()
            avg_price = sum(prices) / len(prices)
            median_price = prices[len(prices) // 2]
            low_price = prices[0]
            high_price = prices[-1]

            console.print(f"\n[bold]Price Analysis:[/bold]")
            console.print(f"  Low:    ${low_price:.2f}")
            console.print(f"  High:   ${high_price:.2f}")
            console.print(f"  Median: ${median_price:.2f}")
            console.print(f"  Avg:    ${avg_price:.2f}")

            recommended_start = max(min_price, low_price * 0.8)
            recommended_reserve = max(min_price * 1.2, median_price * 0.9)

            console.print(f"\n[bold green]Recommendations:[/bold green]")
            console.print(f"  Starting Price: ${recommended_start:.2f}")
            if recommended_reserve > recommended_start:
                console.print(f"  Reserve Price:  ${recommended_reserve:.2f}")
            console.print(f"\n[bold]Reasoning:[/bold]")
            console.print(f"  • Starting at 80% of lowest comp (${low_price * 0.8:.2f})")
            console.print(f"  • Reserve at 90% of median (${median_price * 0.9:.2f})")
            if min_price > 0:
                console.print(f"  • Respects your minimum of ${min_price:.2f}")

        from urllib.parse import quote
        sold_url = f"https://www.ebay.com/sch/i.html?_nkw={quote(query)}&LH_Sold=1&LH_Complete=1"
        console.print(f"\n[bold]Sold Listings (manual check):[/bold]")
        console.print(f"  {sold_url}")
        console.print("  [dim]Note: Bulk scraping violates eBay User Agreement - check manually[/dim]")

    except Exception as e:
        console.print(f"[red]✗ Search failed: {e}[/red]")
        raise typer.Exit(1)


@app.command(name="comps")
def comps(
    query: str = typer.Argument(..., help="Search query"),
    category: Optional[str] = typer.Option(
        None, "--category", "-c", help="Category ID filter"
    ),
    limit: int = typer.Option(10, "--limit", "-n", help="Number of results"),
):
    """
    Search for comparable listings (Browse API).
    
    Query building tips:
      • Include brand, model, type, size, quantity
      • Add condition keywords (new, used, sealed)
      • Use category filters for precision
      • Exclude with minus: "gloves -vinyl"
    
    Example dental queries:
      ebay comps "Hu-Friedy scaler curette"
      ebay comps "NSK Pana-Max handpiece" --category 11786
      ebay comps "Dentsply Cavitron insert 30K"
      ebay comps "nitrile exam gloves medium box" --limit 20
      ebay comps "Kerr Herculite composite syringe"
      ebay comps "dental burs carbide FG"
      ebay comps "dental loupes 2.5x" (⚠️ may be restricted)
      ebay comps "amalgam capsules" (⚠️ restricted - contains mercury)
      ebay comps "dental anesthetic" (⚠️ restricted - prescription)
      ebay comps "dental syringes aspirating" (⚠️ may be restricted)
    """
    asyncio.run(_comps_async(query, category, limit))


async def _comps_async(query: str, category: Optional[str], limit: int):
    """Async implementation of comps command."""
    settings = get_settings()
    oauth = EbayOAuth(settings)
    api_client = EbayAPIClient(settings, oauth)

    console.print(Panel.fit(f"🔍 Browse API Search: {query}", style="bold cyan"))

    try:
        result = await api_client.search_items(query, limit=limit, category_ids=category)
        items = result.get("itemSummaries", [])
        total = result.get("total", 0)

        if not items:
            console.print("[yellow]No listings found[/yellow]")
            raise typer.Exit(0)

        console.print(f"\nFound {len(items)} of {total} total listings\n")

        table = format_comps_table(items, f"Search Results: {query}")
        console.print(table)

    except Exception as e:
        console.print(f"[red]✗ Search failed: {e}[/red]")
        raise typer.Exit(1)


@app.command(name="browse")
def browse(
    query: str = typer.Argument(..., help="Search query"),
    category: Optional[str] = typer.Option(
        None, "--category", "-c", help="Category ID filter"
    ),
    limit: int = typer.Option(10, "--limit", "-n", help="Number of results"),
):
    """Alias for comps command."""
    asyncio.run(_comps_async(query, category, limit))


@app.command()
def auth_app():
    """Get application access token."""
    asyncio.run(_auth_app_async())


async def _auth_app_async():
    """Get app token."""
    settings = get_settings()
    oauth = EbayOAuth(settings)
    try:
        token = await oauth.get_app_token()
        console.print(f"[green]✓ App token obtained[/green]")
        console.print(f"Token (first 20 chars): {token[:20]}...")
    except Exception as e:
        console.print(f"[red]✗ Failed: {e}[/red]")
        raise typer.Exit(1)


@app.command()
def auth_user():
    """Start user authorization flow."""
    settings = get_settings()
    oauth = EbayOAuth(settings)
    try:
        oauth.start_user_auth_flow()
    except Exception as e:
        console.print(f"[red]✗ Failed: {e}[/red]")
        raise typer.Exit(1)


@app.command()
def auth_exchange(code: str = typer.Argument(..., help="Authorization code from redirect")):
    """Exchange authorization code for user token."""
    asyncio.run(_auth_exchange_async(code))


async def _auth_exchange_async(code: str):
    """Exchange code for token."""
    settings = get_settings()
    oauth = EbayOAuth(settings)
    try:
        token = await oauth.exchange_code_for_token(code)
        console.print(f"[green]✓ User token obtained[/green]")
        console.print(f"Token (first 20 chars): {token[:20]}...")
    except Exception as e:
        console.print(f"[red]✗ Failed: {e}[/red]")
        raise typer.Exit(1)


@app.command()
def policies():
    """List business policies and merchant locations."""
    asyncio.run(_policies_async())


async def _policies_async():
    """List policies."""
    settings = get_settings()
    oauth = EbayOAuth(settings)
    api_client = EbayAPIClient(settings, oauth)

    console.print("[bold]Business Policies & Locations[/bold]\n")

    try:
        fulfillment = await api_client.list_fulfillment_policies()
        console.print(f"[cyan]Fulfillment Policies:[/cyan] {len(fulfillment.get('fulfillmentPolicies', []))}")
        for policy in fulfillment.get("fulfillmentPolicies", []):
            console.print(f"  • {policy.get('name')} (ID: {policy.get('fulfillmentPolicyId')})")
    except Exception as e:
        console.print(f"[red]Fulfillment: {e}[/red]")

    try:
        payment = await api_client.list_payment_policies()
        console.print(f"\n[cyan]Payment Policies:[/cyan] {len(payment.get('paymentPolicies', []))}")
        for policy in payment.get("paymentPolicies", []):
            console.print(f"  • {policy.get('name')} (ID: {policy.get('paymentPolicyId')})")
    except Exception as e:
        console.print(f"[red]Payment: {e}[/red]")

    try:
        return_pol = await api_client.list_return_policies()
        console.print(f"\n[cyan]Return Policies:[/cyan] {len(return_pol.get('returnPolicies', []))}")
        for policy in return_pol.get("returnPolicies", []):
            console.print(f"  • {policy.get('name')} (ID: {policy.get('returnPolicyId')})")
    except Exception as e:
        console.print(f"[red]Return: {e}[/red]")

    try:
        locations = await api_client.list_locations()
        console.print(f"\n[cyan]Merchant Locations:[/cyan] {len(locations.get('locations', []))}")
        for loc in locations.get("locations", []):
            console.print(f"  • {loc.get('name')} (Key: {loc.get('merchantLocationKey')})")
    except Exception as e:
        console.print(f"[red]Locations: {e}[/red]")


@app.command()
def offers(
    limit: int = typer.Option(25, "--limit", help="Number of offers to list")
):
    """List your offers."""
    asyncio.run(_offers_async(limit))


async def _offers_async(limit: int):
    """List offers."""
    settings = get_settings()
    oauth = EbayOAuth(settings)
    api_client = EbayAPIClient(settings, oauth)

    try:
        result = await api_client.list_offers(limit=limit)
        offers_list = result.get("offers", [])
        
        if not offers_list:
            console.print("[yellow]No offers found[/yellow]")
            return

        table = Table(title=f"Your Offers ({len(offers_list)})", show_header=True)
        table.add_column("Offer ID", style="cyan")
        table.add_column("SKU", style="green")
        table.add_column("Status", style="yellow")
        table.add_column("Format")
        table.add_column("Price", justify="right")

        for offer in offers_list:
            offer_id = offer.get("offerId", "")
            sku = offer.get("sku", "")
            status = offer.get("status", "")
            fmt = offer.get("format", "")
            pricing = offer.get("pricingSummary", {})
            price_val = "N/A"
            if "auctionStartPrice" in pricing:
                price_val = f"${pricing['auctionStartPrice'].get('value', 0)}"
            elif "price" in pricing:
                price_val = f"${pricing['price'].get('value', 0)}"

            table.add_row(offer_id, sku, status, fmt, price_val)

        console.print(table)
    except Exception as e:
        console.print(f"[red]✗ Failed: {e}[/red]")
        raise typer.Exit(1)


@app.command()
def withdraw(
    offer_id: str = typer.Argument(..., help="Offer ID to withdraw"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Preview without withdrawing"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation"),
):
    """
    End a live listing by withdrawing the offer.
    
    This permanently ends the auction or listing. For auctions with bids,
    the high bidder wins. Otherwise, the listing is ended without a sale.
    
    Examples:
        ebay withdraw 1234567890 --dry-run
        ebay withdraw 1234567890 --yes
    """
    asyncio.run(_withdraw_async(offer_id, dry_run, yes))


async def _withdraw_async(offer_id: str, dry_run: bool, yes: bool):
    """Async implementation of withdraw."""
    settings = get_settings()
    oauth = EbayOAuth(settings)
    api_client = EbayAPIClient(settings, oauth)

    console.print(Panel.fit(f"🛑 Withdraw Offer: {offer_id}", style="bold red"))

    if not dry_run:
        try:
            offer = await api_client.get_offer(offer_id)
            console.print(f"\n[bold]Offer Details:[/bold]")
            console.print(f"  SKU: {offer.get('sku', 'N/A')}")
            console.print(f"  Status: {offer.get('status', 'N/A')}")
            console.print(f"  Format: {offer.get('format', 'N/A')}")
        except Exception as e:
            console.print(f"[red]✗ Could not fetch offer: {e}[/red]")
            raise typer.Exit(1)

    if dry_run:
        console.print("\n[green]✓ DRY RUN complete - offer not withdrawn[/green]")
        return

    if not settings.is_sandbox and not yes:
        console.print("\n[bold red]⚠️  PRODUCTION ENVIRONMENT[/bold red]")
        console.print("This will permanently end the listing.")
        confirm = typer.confirm("Withdraw this offer?")
        if not confirm:
            console.print("[yellow]Cancelled[/yellow]")
            raise typer.Exit(0)

    try:
        await api_client.withdraw_offer(offer_id)
        console.print(f"\n[bold green]✓ Offer withdrawn: {offer_id}[/bold green]")
    except Exception as e:
        console.print(f"[red]✗ Failed to withdraw: {e}[/red]")
        raise typer.Exit(1)


@app.command()
def update(
    identifier: str = typer.Argument(..., help="SKU or Offer ID to update"),
    price: Optional[float] = typer.Option(None, "--price", help="New starting price"),
    title: Optional[str] = typer.Option(None, "--title", help="New title"),
    quantity: Optional[int] = typer.Option(None, "--quantity", help="New quantity"),
    reserve: Optional[float] = typer.Option(None, "--reserve", help="New reserve price"),
    buy_it_now: Optional[float] = typer.Option(None, "--bin", help="New Buy It Now price"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Preview without updating"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation"),
):
    """
    Update an existing listing.
    
    Note: eBay restricts editing auctions that already have bids. Only
    certain fields (like description) can be changed once bidding starts.
    Fixed-price listings can be updated more freely.
    
    For auctions, bulkUpdatePriceQuantity does not apply - use updateOffer.
    
    Examples:
        ebay update DENTAL-001 --price 39.99 --dry-run
        ebay update 1234567890 --title "New Title" --quantity 5
        ebay update DENTAL-001 --price 50 --reserve 75 --bin 100
    """
    asyncio.run(_update_async(identifier, price, title, quantity, reserve, buy_it_now, dry_run, yes))


async def _update_async(
    identifier: str,
    price: Optional[float],
    title: Optional[str],
    quantity: Optional[int],
    reserve: Optional[float],
    buy_it_now: Optional[float],
    dry_run: bool,
    yes: bool,
):
    """Async implementation of update."""
    from .models import PriceConfig
    from .validators import validate_pricing

    settings = get_settings()
    oauth = EbayOAuth(settings)
    api_client = EbayAPIClient(settings, oauth)

    console.print(Panel.fit(f"✏️  Update Listing: {identifier}", style="bold cyan"))

    if not any([price, title, quantity, reserve, buy_it_now]):
        console.print("[red]✗ No changes specified. Use --price, --title, --quantity, --reserve, or --bin[/red]")
        raise typer.Exit(1)

    offer = None
    sku = identifier
    offer_id = None

    if not dry_run:
        try:
            result = await api_client.list_offers(limit=100)
            offers = result.get("offers", [])
            
            matching_offer = None
            for o in offers:
                if o.get("offerId") == identifier or o.get("sku") == identifier:
                    matching_offer = o
                    break
            
            if not matching_offer:
                console.print(f"[red]✗ No offer found for: {identifier}[/red]")
                raise typer.Exit(1)
            
            offer = matching_offer
            sku = offer["sku"]
            offer_id = offer["offerId"]
            
            console.print(f"\n[bold]Current Offer:[/bold]")
            console.print(f"  Offer ID: {offer_id}")
            console.print(f"  SKU: {sku}")
            console.print(f"  Status: {offer.get('status', 'N/A')}")
            console.print(f"  Format: {offer.get('format', 'N/A')}")
            
        except Exception as e:
            console.print(f"[red]✗ Could not fetch offer: {e}[/red]")
            raise typer.Exit(1)

    console.print(f"\n[bold]Changes to apply:[/bold]")
    if price:
        console.print(f"  Price: ${price:.2f}")
    if reserve:
        console.print(f"  Reserve: ${reserve:.2f}")
    if buy_it_now:
        console.print(f"  Buy It Now: ${buy_it_now:.2f}")
    if title:
        console.print(f"  Title: {title[:50]}...")
    if quantity:
        console.print(f"  Quantity: {quantity}")

    if price or reserve or buy_it_now:
        current_start = price
        if not dry_run and offer:
            pricing = offer.get("pricingSummary", {})
            if "auctionStartPrice" in pricing:
                current_start = float(pricing["auctionStartPrice"].get("value", price or 0))
        
        price_config = PriceConfig(
            starting_price=current_start or 0,
            reserve_price=reserve,
            buy_it_now_price=buy_it_now,
        )
        
        valid, errors = validate_pricing(price_config)
        if not valid:
            console.print("\n[red]Pricing validation failed:[/red]")
            for error in errors:
                console.print(f"  ✗ {error}")
            raise typer.Exit(1)

    if dry_run:
        console.print("\n[green]✓ DRY RUN complete - no changes made[/green]")
        return

    if not settings.is_sandbox and not yes:
        console.print("\n[bold yellow]⚠️  PRODUCTION ENVIRONMENT[/bold yellow]")
        confirm = typer.confirm("Apply these changes?")
        if not confirm:
            console.print("[yellow]Cancelled[/yellow]")
            raise typer.Exit(0)

    try:
        if title:
            console.print("\n[bold]Updating title...[/bold]")
            inventory = await api_client.get_inventory_item(sku)
            inventory["product"]["title"] = title[:80]
            await api_client.create_or_replace_inventory_item(sku, inventory)
            console.print("  ✓ Title updated")

        if price or quantity or reserve or buy_it_now:
            console.print("\n[bold]Updating offer...[/bold]")
            update_data = {
                "offerId": offer_id,
                "sku": sku,
                "marketplaceId": offer.get("marketplaceId", "EBAY_US"),
                "format": offer.get("format", "AUCTION"),
                "listingDescription": offer.get("listingDescription", ""),
                "listingPolicies": offer.get("listingPolicies", {}),
                "categoryId": offer.get("categoryId", ""),
                "merchantLocationKey": offer.get("merchantLocationKey", "default"),
                "pricingSummary": offer.get("pricingSummary", {}),
            }
            
            if price:
                update_data["pricingSummary"]["auctionStartPrice"] = {
                    "value": str(price),
                    "currency": "USD",
                }
            if reserve:
                update_data["pricingSummary"]["auctionReservePrice"] = {
                    "value": str(reserve),
                    "currency": "USD",
                }
            if buy_it_now:
                update_data["pricingSummary"]["price"] = {
                    "value": str(buy_it_now),
                    "currency": "USD",
                }
            if quantity:
                if "availability" not in inventory:
                    inventory = await api_client.get_inventory_item(sku)
                inventory["availability"]["shipToLocationAvailability"]["quantity"] = quantity
                await api_client.create_or_replace_inventory_item(sku, inventory)
            
            await api_client.update_offer(offer_id, update_data)
            console.print("  ✓ Offer updated")

        console.print(f"\n[bold green]✓ Listing updated: {offer_id}[/bold green]")
    except Exception as e:
        console.print(f"[red]✗ Failed to update: {e}[/red]")
        raise typer.Exit(1)


@app.command()
def delete(
    identifier: str = typer.Argument(..., help="SKU or Offer ID to delete"),
    inventory: bool = typer.Option(
        False, "--inventory", help="Also delete inventory item"
    ),
    dry_run: bool = typer.Option(False, "--dry-run", help="Preview without deleting"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation"),
):
    """
    Delete an offer and optionally its inventory item.
    
    If the offer is published, it must be withdrawn first, or this
    command will fail with a clear message.
    
    This is a destructive operation and cannot be undone.
    
    Examples:
        ebay delete DENTAL-001 --dry-run
        ebay delete 1234567890 --inventory --yes
    """
    asyncio.run(_delete_async(identifier, inventory, dry_run, yes))


async def _delete_async(
    identifier: str, delete_inventory: bool, dry_run: bool, yes: bool
):
    """Async implementation of delete."""
    settings = get_settings()
    oauth = EbayOAuth(settings)
    api_client = EbayAPIClient(settings, oauth)

    console.print(Panel.fit(f"🗑️  Delete Listing: {identifier}", style="bold red"))

    offer = None
    sku = None
    offer_id = None

    if not dry_run:
        try:
            result = await api_client.list_offers(limit=100)
            offers = result.get("offers", [])
            
            matching_offer = None
            for o in offers:
                if o.get("offerId") == identifier or o.get("sku") == identifier:
                    matching_offer = o
                    break
            
            if not matching_offer:
                console.print(f"[red]✗ No offer found for: {identifier}[/red]")
                raise typer.Exit(1)
            
            offer = matching_offer
            sku = offer["sku"]
            offer_id = offer["offerId"]
            status = offer.get("status", "")
            
            console.print(f"\n[bold]Offer to delete:[/bold]")
            console.print(f"  Offer ID: {offer_id}")
            console.print(f"  SKU: {sku}")
            console.print(f"  Status: {status}")
            
            if status == "PUBLISHED":
                console.print(
                    "\n[red]✗ Offer is published. Withdraw it first with:[/red]"
                )
                console.print(f"  ebay withdraw {offer_id}")
                raise typer.Exit(1)
            
        except typer.Exit:
            raise
        except Exception as e:
            console.print(f"[red]✗ Could not fetch offer: {e}[/red]")
            raise typer.Exit(1)

    console.print(f"\n[bold]Actions:[/bold]")
    console.print(f"  • Delete offer: {offer_id or identifier}")
    if delete_inventory:
        console.print(f"  • Delete inventory item: {sku or identifier}")

    if dry_run:
        console.print("\n[green]✓ DRY RUN complete - nothing deleted[/green]")
        return

    if not yes:
        console.print("\n[bold red]⚠️  DESTRUCTIVE OPERATION[/bold red]")
        console.print("This cannot be undone.")
        confirm = typer.confirm("Delete this listing?")
        if not confirm:
            console.print("[yellow]Cancelled[/yellow]")
            raise typer.Exit(0)

    try:
        console.print("\n[bold]Deleting offer...[/bold]")
        await api_client.delete_offer(offer_id)
        console.print("  ✓ Offer deleted")

        if delete_inventory and sku:
            console.print("\n[bold]Deleting inventory item...[/bold]")
            await api_client.delete_inventory_item(sku)
            console.print("  ✓ Inventory item deleted")

        console.print(f"\n[bold green]✓ Listing deleted[/bold green]")
    except Exception as e:
        console.print(f"[red]✗ Failed to delete: {e}[/red]")
        raise typer.Exit(1)


@app.command()
def bulk(
    file: Path = typer.Argument(..., help="CSV, JSON, or YAML file with listings", exists=True),
    dry_run: bool = typer.Option(False, "--dry-run", help="Validate without publishing"),
    continue_on_error: bool = typer.Option(
        False, "--continue-on-error", help="Continue if individual items fail"
    ),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation"),
):
    """
    Create multiple listings from a file.
    
    Supports CSV, JSON, or YAML formats. Each row/entry must have:
      - photos: list of photo paths
      - starting_price: float
    
    Optional fields:
      - reserve_price, buy_it_now_price, sku, duration
      - title_override, description_override, expiry
    
    Uses bulk API calls in batches of up to 25 items:
      - bulkCreateOrReplaceInventoryItem
      - bulkCreateOffer  
      - bulkPublishOffer
    
    Examples:
        ebay bulk listings.csv --dry-run
        ebay bulk listings.json --continue-on-error
        
    See examples/bulk_listings.csv for file format.
    """
    asyncio.run(_bulk_async(file, dry_run, continue_on_error, yes))


async def _bulk_async(
    file: Path, dry_run: bool, continue_on_error: bool, yes: bool
):
    """Async implementation of bulk."""
    import csv
    import yaml
    from .models import BulkListingRow, BulkResult
    from .validators import validate_pricing

    settings = get_settings()
    oauth = EbayOAuth(settings)
    api_client = EbayAPIClient(settings, oauth)
    llm_gen = LLMGenerator(settings)

    console.print(Panel.fit(f"📦 Bulk Create Listings: {file.name}", style="bold cyan"))

    rows: List[BulkListingRow] = []
    
    try:
        if file.suffix == ".csv":
            with open(file) as f:
                reader = csv.DictReader(f)
                for row_dict in reader:
                    row_dict["photos"] = row_dict["photos"].split(";")
                    rows.append(BulkListingRow(**row_dict))
        elif file.suffix in [".json", ".yaml", ".yml"]:
            with open(file) as f:
                if file.suffix == ".json":
                    data = json.load(f)
                else:
                    data = yaml.safe_load(f)
                for item in data:
                    rows.append(BulkListingRow(**item))
        else:
            console.print(f"[red]✗ Unsupported file format: {file.suffix}[/red]")
            raise typer.Exit(1)
    except Exception as e:
        console.print(f"[red]✗ Failed to parse file: {e}[/red]")
        raise typer.Exit(1)

    console.print(f"\n[bold]Loaded {len(rows)} listings from file[/bold]")

    console.print("\n[bold]Validating all rows...[/bold]")
    validation_errors = []
    for idx, row in enumerate(rows, 1):
        price_config = row.to_price_config()
        valid, errors = validate_pricing(price_config)
        if not valid:
            validation_errors.append((idx, errors))

    if validation_errors:
        console.print(f"\n[red]Validation failed for {len(validation_errors)} rows:[/red]")
        for idx, errors in validation_errors[:5]:
            console.print(f"  Row {idx}:")
            for error in errors:
                console.print(f"    ✗ {error}")
        if len(validation_errors) > 5:
            console.print(f"  ... and {len(validation_errors) - 5} more")
        raise typer.Exit(1)

    console.print(f"  ✓ All rows validated")

    if dry_run:
        console.print("\n[green]✓ DRY RUN complete - no listings created[/green]")
        return

    if not settings.is_sandbox and not yes:
        console.print("\n[bold red]⚠️  PRODUCTION ENVIRONMENT[/bold red]")
        console.print(f"This will create {len(rows)} live listings.")
        confirm = typer.confirm("Proceed?")
        if not confirm:
            console.print("[yellow]Cancelled[/yellow]")
            raise typer.Exit(0)

    results: List[BulkResult] = []
    
    console.print(f"\n[bold]Processing {len(rows)} listings in batches of 25...[/bold]")
    
    for batch_start in range(0, len(rows), 25):
        batch = rows[batch_start : batch_start + 25]
        console.print(f"\n[cyan]Batch {batch_start // 25 + 1}[/cyan] ({len(batch)} items)")
        
        try:
            inventory_requests = []
            offer_requests = []
            
            for idx, row in enumerate(batch, batch_start + 1):
                from datetime import datetime
                sku = row.sku or f"DENTAL-BULK-{datetime.now().strftime('%Y%m%d%H%M%S')}-{idx}"
                
                photos_paths = [Path(p) for p in row.photos]
                image_urls = []
                for photo in photos_paths:
                    result = await api_client.upload_image(photo)
                    image_urls.append(result.image_url)
                
                generation = await llm_gen.generate_listing(
                    photos_paths, dry_run=not settings.llm_provider
                )
                
                if row.title_override:
                    generation.title = row.title_override
                if row.description_override:
                    generation.description = row.description_override
                
                inventory_requests.append({
                    "sku": sku,
                    "product": {
                        "title": generation.truncated_title,
                        "description": generation.description,
                        "imageUrls": image_urls,
                        "aspects": generation.item_specifics,
                    },
                    "condition": generation.condition,
                    "availability": {"shipToLocationAvailability": {"quantity": 1}},
                })
                
                offer_payload = {
                    "sku": sku,
                    "marketplaceId": "EBAY_US",
                    "format": "AUCTION",
                    "listingDescription": generation.description,
                    "listingDuration": row.duration,
                    "pricingSummary": {
                        "auctionStartPrice": {
                            "value": str(row.starting_price),
                            "currency": "USD",
                        },
                    },
                    "categoryId": generation.suggested_category_id or "12345",
                    "merchantLocationKey": "default",
                    "listingPolicies": {
                        "fulfillmentPolicyId": "default",
                        "paymentPolicyId": "default",
                        "returnPolicyId": "default",
                    },
                }
                
                if row.reserve_price:
                    offer_payload["pricingSummary"]["auctionReservePrice"] = {
                        "value": str(row.reserve_price),
                        "currency": "USD",
                    }
                if row.buy_it_now_price:
                    offer_payload["pricingSummary"]["price"] = {
                        "value": str(row.buy_it_now_price),
                        "currency": "USD",
                    }
                
                offer_requests.append(offer_payload)
            
            console.print("  Creating inventory items...")
            inv_result = await api_client.bulk_create_or_replace_inventory_item(
                inventory_requests
            )
            
            console.print("  Creating offers...")
            offer_result = await api_client.bulk_create_offer(offer_requests)
            
            offer_ids = []
            for response in offer_result.get("responses", []):
                if "offerId" in response:
                    offer_ids.append(response["offerId"])
            
            if offer_ids:
                console.print("  Publishing offers...")
                publish_requests = [{"offerId": oid} for oid in offer_ids]
                publish_result = await api_client.bulk_publish_offer(publish_requests)
                
                for idx, response in enumerate(publish_result.get("responses", [])):
                    row_num = batch_start + idx + 1
                    if "listingId" in response:
                        results.append(
                            BulkResult(
                                row_number=row_num,
                                sku=inventory_requests[idx]["sku"],
                                status="success",
                                offer_id=offer_ids[idx],
                                listing_id=response["listingId"],
                            )
                        )
                    else:
                        error_msg = response.get("errors", [{}])[0].get("message", "Unknown error")
                        results.append(
                            BulkResult(
                                row_number=row_num,
                                sku=inventory_requests[idx]["sku"],
                                status="failed",
                                error=error_msg,
                            )
                        )
            
            console.print(f"  ✓ Batch complete")
            
        except Exception as e:
            console.print(f"  [red]✗ Batch failed: {e}[/red]")
            if not continue_on_error:
                raise typer.Exit(1)
            for idx, row in enumerate(batch, batch_start + 1):
                results.append(
                    BulkResult(
                        row_number=idx,
                        sku=row.sku or f"BULK-{idx}",
                        status="failed",
                        error=str(e),
                    )
                )

    console.print(f"\n[bold]Bulk Operation Summary[/bold]")
    
    summary_table = Table(show_header=True)
    summary_table.add_column("Row", style="cyan")
    summary_table.add_column("SKU", style="green")
    summary_table.add_column("Status", style="yellow")
    summary_table.add_column("Listing ID")
    summary_table.add_column("Error")
    
    success_count = 0
    fail_count = 0
    
    for result in results:
        status_display = "✓ Success" if result.status == "success" else "✗ Failed"
        if result.status == "success":
            success_count += 1
        else:
            fail_count += 1
        
        summary_table.add_row(
            str(result.row_number),
            result.sku,
            status_display,
            result.listing_id or "",
            result.error or "",
        )
    
    console.print(summary_table)
    console.print(f"\n[bold]Results:[/bold] {success_count} succeeded, {fail_count} failed")


if __name__ == "__main__":
    app()

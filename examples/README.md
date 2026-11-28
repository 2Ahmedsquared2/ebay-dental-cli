# Bulk Listings Examples

This directory contains example files for the `ebay bulk` command.

## File Formats

### CSV Format (`bulk_listings.csv`)

Comma-separated values with these columns:
- `photos`: Semicolon-separated list of photo paths
- `starting_price`: Required starting/minimum price
- `reserve_price`: Optional reserve price
- `buy_it_now_price`: Optional Buy It Now price
- `sku`: Optional custom SKU (auto-generated if omitted)
- `duration`: Listing duration (DAYS_7, DAYS_10, etc.)
- `title_override`: Optional custom title (overrides LLM generation)
- `description_override`: Optional custom description
- `expiry`: Optional expiration date for consumables

### JSON Format (`bulk_listings.json`)

Array of listing objects with the same fields as CSV (but `photos` is a JSON array).

### YAML Format

Similar structure to JSON but in YAML syntax.

## Usage

```bash
# Validate without creating listings
ebay bulk examples/bulk_listings.csv --dry-run

# Create listings (sandbox)
ebay bulk examples/bulk_listings.json --yes

# Continue even if some items fail
ebay bulk examples/bulk_listings.csv --continue-on-error
```

## Notes

- All rows are validated before any API calls
- Uses bulk API calls in batches of up to 25 items
- Pricing rules (Buy It Now ≥ 130% of starting) apply to each row
- Photos must exist at the specified paths
- LLM generation happens per item unless overridden

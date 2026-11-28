# eBay Dental CLI

AI-powered command-line tool for selling dental supplies on eBay using official REST APIs.

## Features

- **OAuth Authentication**: Client credentials (app token) and user authorization code flow with token refresh
- **Photo Upload**: Commerce Media API (createImageFromFile) for EPS image URLs
- **AI-Powered Generation**: Vision LLM (xAI Grok, OpenAI, Anthropic) generates titles, descriptions, and item specifics from photos
- **Smart Pricing**: Browse API comps search with pricing recommendations
- **Auction Listings**: Full Sell Inventory API workflow (inventory items, offers, publishing)
- **Dental-Specific Validation**: Flags restricted items (prescription devices, anesthetics, needles, implants, X-ray units, amalgam) and checks expiration dates for consumables
- **Business Policies**: Account API helpers for fulfillment, payment, return policies, and merchant locations

## Handoff

If you are a new Grok Bot, or the dental-supply reseller taking this project over, start with [HANDOFF.md](HANDOFF.md). It links to operating guidelines and copy-paste prompts in [`handoff/`](handoff/PROMPTS.md).

## Requirements

- Python 3.11+
- eBay developer account with API credentials
- Optional: LLM API key (xAI, OpenAI, or Anthropic)

## Installation

```bash
# Clone or download the repository
cd ebay-dental-cli

# Install in editable mode
pip install -e .

# Or install with dev dependencies
pip install -e ".[dev]"
```

## Setup

### 1. eBay Developer Account

1. Go to [eBay Developers Program](https://developer.ebay.com/)
2. Create an account or sign in
3. Navigate to **My Account** → **Application Keys**
4. Create a new keyset:
   - **Environment**: Sandbox (for testing)
   - **Application Type**: Choose appropriate type
5. Note your **App ID (Client ID)** and **Cert ID (Client Secret)**

### 2. RuName (Redirect URL Name)

1. In the developer portal, go to **User Tokens**
2. Create a **RuName**:
   - **Your Auth Accepted URL**: `https://localhost` (or your redirect URL)
   - **Your Auth Declined URL**: `https://localhost`
   - **Your Privacy Policy URL**: Your privacy policy URL
3. Note the **RuName** value

### 3. Sandbox Test User

1. In developer portal, go to **Sandbox** → **Sandbox User Accounts**
2. Create or note your test user credentials
3. You'll need this user to consent when authorizing

### 4. Business Policies in Sandbox

**IMPORTANT**: Sandbox requires business policies to be set up:

1. Sign in to [Sandbox Seller Hub](https://www.sandbox.ebay.com/sh/ovw)
2. Go to **Account** → **Business Policies**
3. Create policies for:
   - **Fulfillment Policy** (shipping)
   - **Payment Policy**
   - **Return Policy**
4. Create a **Merchant Location**

### 5. Configuration

Create a `.env` file in the project root:

```bash
cp .env.example .env
```

Edit `.env` with your credentials:

```env
# eBay Configuration
EBAY_ENV=sandbox
EBAY_CLIENT_ID=YourAppId
EBAY_CLIENT_SECRET=YourCertId
EBAY_RU_NAME=Your-RuName

# LLM Provider (optional - leave empty for dry-run mode)
LLM_PROVIDER=xai
XAI_API_KEY=your_xai_api_key
# Or use OpenAI:
# LLM_PROVIDER=openai
# OPENAI_API_KEY=your_openai_key
# Or Anthropic:
# LLM_PROVIDER=anthropic
# ANTHROPIC_API_KEY=your_anthropic_key
```

### 6. User Authorization

Get a user token (required for selling operations):

```bash
# Start authorization flow (opens browser)
ebay auth-user

# After authorizing, copy the code from the redirect URL
ebay auth-exchange YOUR_AUTH_CODE

# Token is saved to ebay_tokens.json and auto-refreshes
```

## Usage

### Main Commands

#### `ebay publish` - Full Publishing Workflow

Upload photos, generate listing, validate, and publish to eBay.

```bash
# Basic publish with starting price
ebay publish photo1.jpg photo2.jpg --start 29.99

# With Buy It Now (must be 30%+ above start)
ebay publish item.jpg --start 50 --bin 75

# With reserve price
ebay publish *.jpg --start 100 --reserve 150 --bin 200

# Dry run (preview without publishing)
ebay publish item.jpg --start 20 --dry-run

# Skip confirmation in production
ebay publish item.jpg --start 100 --yes

# Custom listing duration
ebay publish item.jpg --start 50 --duration DAYS_10
```

**Workflow:**
1. Upload photos via Commerce Media API
2. Generate title/description with vision LLM
3. Apply pricing (validates Buy It Now ≥ 130% of starting price)
4. Get category suggestions from Taxonomy API
5. Run pre-publish checklist (restrictions, expiration dates, policies)
6. Preview payloads
7. Create inventory item
8. Create auction offer
9. Publish to eBay

**Pre-Publish Checklist:**
- ✓ Restricted dental items check
- ✓ Expiration date visibility (for consumables)
- ✓ Condition validation
- ✓ Pricing rules (Buy It Now, reserve)
- ✓ Business policies configured
- ✓ Sandbox vs Production confirmation

#### `ebay price` - Pricing Research

Search active listings and get pricing recommendations.

```bash
# Basic pricing research
ebay price "NSK Pana Max handpiece" --min 100

# With category filter
ebay price "Hu-Friedy scaler" --category 11786

# More results
ebay price "nitrile gloves medium" --min 15 --limit 20
```

**Output:**
- Active comparable listings table
- Price statistics (low, high, median, average)
- Recommended starting price (80% of lowest comp, respects your minimum)
- Recommended reserve price (90% of median)
- Link to eBay sold listings (manual check required - no scraping)

#### `ebay comps` / `ebay browse` - Search Comparables

Standalone Browse API search for market research.

```bash
# Basic search
ebay comps "dental scaler"

# With category filter
ebay comps "handpiece NSK" --category 11786

# More results
ebay comps "nitrile gloves" --limit 20

# Exclusions
ebay comps "gloves -vinyl"
```

**Query Building Tips:**
- Include brand, model, type, size, quantity
- Add condition keywords (new, used, sealed)
- Use category filters for precision
- Exclude with minus: `"gloves -vinyl"`

**Example Dental Queries:**
```bash
ebay comps "Hu-Friedy scaler curette"
ebay comps "NSK Pana-Max handpiece"
ebay comps "Dentsply Cavitron insert 30K"
ebay comps "nitrile exam gloves medium box"
ebay comps "Kerr Herculite composite syringe"
ebay comps "dental burs carbide FG"
ebay comps "dental loupes 2.5x"  # ⚠️ may be restricted
ebay comps "amalgam capsules"  # ⚠️ restricted - contains mercury
ebay comps "dental anesthetic"  # ⚠️ restricted - prescription
ebay comps "dental syringes aspirating"  # ⚠️ may be restricted
```

### Listing Management Commands

#### `ebay withdraw` - End a Live Listing

Permanently end an auction or listing by withdrawing the offer.

```bash
# Preview withdraw
ebay withdraw 1234567890 --dry-run

# Withdraw with confirmation
ebay withdraw 1234567890

# Skip confirmation (use with caution)
ebay withdraw 1234567890 --yes
```

**Important Notes:**
- For auctions with bids, the high bidder wins
- Without bids, the listing ends without a sale
- Requires confirmation in production environment

#### `ebay update` - Modify an Existing Listing

Update price, title, quantity, reserve, or Buy It Now price.

```bash
# Update price (dry-run)
ebay update DENTAL-001 --price 39.99 --dry-run

# Update title and quantity
ebay update 1234567890 --title "New Title" --quantity 5

# Update pricing (validates Buy It Now ≥ 130% of start)
ebay update DENTAL-001 --price 50 --reserve 75 --bin 100

# Update by SKU or Offer ID
ebay update DENTAL-001 --price 29.99
ebay update 1234567890 --price 29.99
```

**eBay Restrictions:**
- Auctions with bids: Limited updates allowed
- Fixed-price listings: More flexible updates
- bulkUpdatePriceQuantity does not apply to auctions
- Pricing validation runs automatically

#### `ebay delete` - Remove a Listing

Delete an offer and optionally its inventory item.

```bash
# Delete offer only (dry-run)
ebay delete DENTAL-001 --dry-run

# Delete offer and inventory
ebay delete 1234567890 --inventory --yes

# By SKU
ebay delete DENTAL-001 --inventory
```

**Important Notes:**
- **Destructive operation** - cannot be undone
- Published offers must be withdrawn first
- Use `--inventory` flag to also delete inventory item
- Requires confirmation (use `--yes` to skip)

#### `ebay bulk` - Batch Create Listings

Create multiple listings from CSV, JSON, or YAML files.

```bash
# Validate file without creating
ebay bulk listings.csv --dry-run

# Create all listings (sandbox)
ebay bulk listings.json --yes

# Continue even if some items fail
ebay bulk listings.csv --continue-on-error

# Different file formats
ebay bulk listings.csv
ebay bulk listings.json
ebay bulk listings.yaml
```

**File Format:**

CSV columns (semicolon-separated photos):
```csv
photos,starting_price,reserve_price,buy_it_now_price,sku,duration,title_override,description_override,expiry
item1.jpg;item2.jpg,29.99,,,DENTAL-001,DAYS_7,,,
gloves.jpg,19.99,,,DENTAL-002,DAYS_7,,"Nitrile Exam Gloves - Box of 100",2027-12-31
```

JSON format:
```json
[
  {
    "photos": ["item1.jpg", "item2.jpg"],
    "starting_price": 29.99,
    "sku": "DENTAL-001",
    "duration": "DAYS_7"
  }
]
```

**Features:**
- Validates all rows before any API calls
- Uses bulk API endpoints in batches of 25
- Per-item success/failure tracking
- Summary table with results
- See `examples/` directory for sample files

**Bulk API Endpoints Used:**
- `bulkCreateOrReplaceInventoryItem` (max 25)
- `bulkCreateOffer` (max 25)
- `bulkPublishOffer` (max 25)

### Utility Commands

#### Authentication

```bash
# Get app token (client credentials)
ebay auth-app

# Start user authorization flow
ebay auth-user

# Exchange auth code for user token
ebay auth-exchange YOUR_AUTH_CODE
```

#### Account Management

```bash
# List business policies and merchant locations
ebay policies

# List your offers
ebay offers

# List more offers
ebay offers --limit 50
```

### Help

```bash
# Show all commands
ebay --help

# Show command-specific help
ebay publish --help
ebay price --help
ebay comps --help
```

## Dental Listing Policy Checklist

### Restricted Items (Verify eBay Policy Before Listing)

**⚠️ Generally Prohibited or Restricted:**
- Prescription devices and equipment
- Local anesthetics and controlled substances
- Needles and syringes (may require verification)
- Dental implants (may require licensing)
- X-ray units and radiation equipment
- Amalgam and mercury-containing products

**✓ Generally Allowed:**
- Hand instruments (scalers, mirrors, explorers)
- Rotary instruments (burs, points, discs)
- Non-prescription supplies (gloves, masks, gauze)
- Composite resins and bonding agents (non-prescription)
- Dental lab supplies and materials
- Sterilization supplies (non-chemical)
- Handpieces and attachments (non-laser)
- Educational models and charts

### Consumables - Expiration Date Required

Items like gloves, composites, bonding agents, cements, gels, and other consumables typically require visible expiration dates in photos.

### Condition Disclosure

- **NEW**: Unopened, sealed, never used
- **NEW_OTHER**: Opened box but unused
- **USED_EXCELLENT**: Minor signs of use, fully functional
- **USED_GOOD**: Noticeable use, fully functional

### Authenticity

- Disclose if refurbished or aftermarket
- Include manufacturer information
- Note if packaging is damaged

## Development

### Running Tests

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run all tests (39 tests)
pytest

# Run with coverage
pytest --cov=ebay_dental_cli

# Run specific test file
pytest tests/test_auth.py
pytest tests/test_new_commands.py

# Run with verbose output
pytest -v
```

**Test Coverage:**
- 39 total tests
- OAuth flows (5 tests)
- API clients (5 tests)
- LLM generation (4 tests)
- Models (3 tests)
- Validators (5 tests)
- New commands: withdraw, update, delete, bulk (17 tests)
- All tests use mocked HTTP (respx/pytest-httpx)

### Project Structure

```
ebay-dental-cli/
├── ebay_dental_cli/
│   ├── __init__.py
│   ├── main.py          # CLI entry point (Typer) - 9 commands
│   ├── config.py        # Settings & configuration
│   ├── auth.py          # OAuth flows
│   ├── api_client.py    # eBay API clients (20+ methods)
│   ├── llm.py           # LLM generation
│   ├── models.py        # Pydantic models
│   └── validators.py    # Validation & checklists
├── tests/
│   ├── test_auth.py
│   ├── test_api_client.py
│   ├── test_models.py
│   ├── test_llm.py
│   ├── test_validators.py
│   └── test_new_commands.py  # Tests for withdraw, update, delete, bulk
├── examples/
│   ├── bulk_listings.csv
│   ├── bulk_listings.json
│   └── README.md
├── pyproject.toml
├── .env.example
└── README.md
```

## Troubleshooting

### "No refresh token available"

Run the user authorization flow:
```bash
ebay auth-user
# Complete authorization in browser
ebay auth-exchange YOUR_CODE
```

### "Business policies not configured"

In sandbox, you must create policies manually in Seller Hub:
1. Sign in to https://www.sandbox.ebay.com
2. Go to Account → Business Policies
3. Create fulfillment, payment, and return policies
4. Create a merchant location

### "Could not check policies"

Ensure you have a valid user token (not just app token):
```bash
ebay auth-user
```

### Commerce Media API Upload Failed

The old Trading API `UploadSiteHostedPictures` was decommissioned on 2026-09-30. This tool uses the current Commerce Media API (`createImageFromFile`).

## Production Use

**Before switching to production:**

1. Update `.env`:
   ```env
   EBAY_ENV=production
   ```

2. Create production keyset in developer portal

3. Complete production authorization flow:
   ```bash
   ebay auth-user
   ebay auth-exchange YOUR_PRODUCTION_CODE
   ```

4. Set up business policies in production Seller Hub

5. **Always use `--dry-run` first** to preview

6. Require explicit confirmation (omit `--yes` flag)

## API Rate Limits

eBay APIs have rate limits. For production use:
- Application token: ~5000 calls/day
- User token: Varies by endpoint
- Commerce Media: Check current limits

## License

This project is provided as-is for educational and commercial use with eBay dental supply sales.

## Disclaimer

This tool is not affiliated with eBay. Users are responsible for compliance with eBay policies, local regulations, and dental equipment sales laws. Always verify that items are legal to sell and properly described.

## Support

For eBay API documentation:
- [eBay Developer Portal](https://developer.ebay.com/)
- [Sell Inventory API](https://developer.ebay.com/api-docs/sell/inventory/overview.html)
- [Commerce Media API](https://developer.ebay.com/api-docs/commerce/media/overview.html)
- [Browse API](https://developer.ebay.com/api-docs/buy/browse/overview.html)
- [Account API](https://developer.ebay.com/api-docs/sell/account/overview.html)

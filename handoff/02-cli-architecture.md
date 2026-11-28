# 02 — CLI architecture

Package name: `ebay-dental-cli` (version `0.1.0`). Import package: `ebay_dental_cli`. Requires Python 3.11+. Stack: Typer, httpx, Pydantic, Rich. Console script: `ebay`. Alternate entry: `python3 -m ebay_dental_cli.main`.

Public repository: https://github.com/2Ahmedsquared2/ebay-dental-cli

The published tree matches Cursor Origin `main` at `bcae85bf170462b24bbb14c4886c7d87fc729834` ("Add four new CLI commands: withdraw, update, delete, bulk"), which followed `e77bc22` ("Build eBay Dental CLI with AI-powered listing generation").

## Layout

```
ebay-dental-cli/
├── ebay_dental_cli/
│   ├── __init__.py
│   ├── main.py              # Typer entry; all subcommands
│   ├── config.py            # Settings from env / .env
│   ├── auth.py              # OAuth app and user flows, token refresh
│   ├── api_client.py        # eBay REST clients
│   ├── llm.py               # Vision providers + dry-run stub
│   ├── models.py            # Pydantic models, including BulkListingRow and BulkResult
│   └── validators.py        # Pricing rules and pre-publish checklist
├── tests/
│   ├── test_auth.py
│   ├── test_api_client.py
│   ├── test_models.py
│   ├── test_llm.py
│   ├── test_validators.py
│   └── test_new_commands.py # 17 tests for withdraw/update/delete/bulk and bulk models
├── examples/
│   ├── README.md
│   ├── bulk_listings.csv
│   └── bulk_listings.json
├── handoff/                 # this operating handoff and copy-paste prompts
├── HANDOFF.md               # short start-here for a new Grok Bot
├── pyproject.toml
├── .env.example
├── .gitignore
├── README.md
└── test_image.txt           # dry-run fixture from the first commit
```

## Configuration and secrets

Read from environment variables or a local `.env` (copy from `.env.example`). Never commit `.env` or `ebay_tokens.json`.

```env
# eBay Configuration
EBAY_ENV=sandbox
EBAY_CLIENT_ID=your_client_id_here
EBAY_CLIENT_SECRET=your_client_secret_here
EBAY_RU_NAME=your_ru_name_here
EBAY_USER_REFRESH_TOKEN=optional_user_refresh_token

# LLM Provider (xai, openai, anthropic, or leave empty for dry-run mode)
LLM_PROVIDER=xai
XAI_API_KEY=your_xai_api_key
OPENAI_API_KEY=your_openai_api_key
ANTHROPIC_API_KEY=your_anthropic_api_key
```

- `EBAY_ENV` is `sandbox` by default. Production is a separate keyset and a separate authorization.
- App tokens use the client-credentials flow. Selling needs a user token from the authorization-code flow, via `ebay auth-user` then `ebay auth-exchange <code>`. Access tokens are short-lived; refresh tokens are stored locally and refreshed automatically.
- If `LLM_PROVIDER` is empty or `--dry-run` is set, listing copy uses the stub generator.

## eBay APIs in use

| API | Used for |
|-----|----------|
| Commerce Media `createImageFromFile` | Photo upload; returns an EPS image URL. Do not use `UploadSiteHostedPictures` (decommissioned 2026-09-30). |
| Taxonomy | Category suggestions and required aspects |
| Sell Inventory | `createOrReplaceInventoryItem`, `createOffer` with format `AUCTION` (`auctionStartPrice`, optional `auctionReservePrice`, Buy It Now as `price`), `publishOffer`, plus get/update/delete/bulk variants added in `bcae85b` |
| Account | Business policies and merchant locations |
| Browse | Active (asking-price) comps for `price` and `comps` |

Marketplace Insights (sold history) is Limited Release and is treated as unavailable. The CLI links to eBay's public Sold search instead. Official rate-limit figures belong in eBay's current docs, not the rough numbers in the repo README.

## Pricing and dental rules (enforced in code)

- Buy It Now, when set, must be at least 130% of the start price (at least 30% above start). `update` re-validates this rule.
- Reserve is optional.
- Restricted-item flags: prescription devices, anesthetics, needles, implants, X-ray units, amalgam. eBay policy bans needles (with or without a syringe) and may allow new disposable syringes without needles. Fail closed and escalate ambiguities to the owner. Consumables need a visible expiry date.
- Production mutating commands ask for confirmation unless `--yes` is passed. Do not use `--yes` in production unless the owner has approved that exact run.

## Default listing duration

`publish` defaults to `DAYS_7`. Other durations such as `DAYS_10` are accepted as a flag. Auction quantity is 1 in eBay's Inventory API; be careful with `update --quantity` on a live auction.

## Subcommands (shipped)

Install with `pip install -e .` or `pip install -e ".[dev]"`, then `ebay --help`. Version string: `eBay Dental CLI v0.1.0`.

### `ebay publish`

End-to-end create: upload photos through the Media API, generate title and description with a vision model, run the pre-publish checklist (restricted items, expiry, condition, BIN rule, business policies, sandbox vs production), create the inventory item and auction offer, then publish.

```bash
ebay publish item.jpg --start 29.99 --dry-run
ebay publish item.jpg --start 29.99 --reserve 40 --bin 49.99 --dry-run
ebay publish *.jpg --start 150 --reserve 200 --yes
```

Flags: required `--start`; optional `--reserve`, `--bin`, `--duration` (default `DAYS_7`), `--sku`, `--dry-run`, `--yes` / `-y`. Dry-run previews the payload and does not create a listing. A convenient fixture is `test_image.txt`.

### `ebay price`

Search live listings, show low / high / median / average, and recommend a start and reserve that never go below `--min`. Also prints a link to eBay's public sold-listings search for a manual check.

```bash
ebay price "NSK Pana Max handpiece" --min 100
ebay price "Hu-Friedy scaler" --category 11786
ebay price "nitrile gloves medium" --min 15 --limit 20
```

`--category 11786` appears in the CLI help as an example ID only; do not assume a category name from this handoff.

### `ebay comps` (alias `ebay browse`)

Plain Browse-API search of active listings. Help text includes dental query examples and flags obviously restricted searches such as anesthetic or amalgam.

```bash
ebay comps "Hu-Friedy scaler curette" -c 11786 -n 20
ebay comps "gloves -vinyl"
```

### `ebay withdraw` (shipped in `bcae85b`)

Ends a live listing via `withdrawOffer`. For an auction with bids, the high bidder wins; otherwise the listing ends without a sale. Fetches and shows offer details first. Supports `--dry-run` and `--yes`.

```bash
ebay withdraw 1234567890 --dry-run
ebay withdraw 1234567890 --yes
```

### `ebay update` (shipped in `bcae85b`)

Modifies an existing listing, identified by SKU or offer ID. Can change `--price`, `--title`, `--quantity`, `--reserve`, and `--bin`. Title is applied by fetching, merging, and replacing the inventory item; price fields go through `updateOffer`. Requires at least one change flag. Re-validates the 130% Buy It Now rule. Help text warns that eBay limits edits once an auction has bids (description-like fields may still be allowed; price and quantity often are not). `bulkUpdatePriceQuantity` is not used for auctions.

```bash
ebay update DENTAL-001 --price 39.99 --dry-run
ebay update 1234567890 --title "New Title" --quantity 5
ebay update DENTAL-001 --price 50 --reserve 75 --bin 100
```

### `ebay delete` (shipped in `bcae85b`)

Deletes an unpublished offer (`deleteOffer`), optionally the inventory item too (`--inventory` → `delete_inventory_item`). If the offer is published, the command refuses and tells you to `withdraw` first. Destructive and not undoable. Supports `--dry-run` and `--yes`.

```bash
ebay delete DENTAL-001 --dry-run
ebay delete 1234567890 --inventory --yes
```

### `ebay bulk` (shipped in `bcae85b`)

Creates many listings from a file. Help text lists CSV, JSON, or YAML; example files and tests exist only for CSV and JSON (`examples/bulk_listings.csv`, `examples/bulk_listings.json`, plus `examples/README.md`). Treat YAML as unverified until you confirm it in code and add a test.

Required row fields: `photos`, `starting_price`. Optional: `reserve_price`, `buy_it_now_price`, `sku`, `duration`, `title_override`, `description_override`, `expiry`. Empty optional numeric fields in CSV must parse as unset, not as an empty string (this was a real test failure that was fixed before `bcae85b`).

Behavior: validate every row first, then use eBay bulk endpoints in batches of up to 25 (`bulk_create_or_replace_inventory_item`, `bulk_create_offer`, `bulk_publish_offer`). Photo upload and LLM generation still run per item. One confirmation covers the batch. `--continue-on-error` keeps going after a per-item failure. `--dry-run` validates without publishing.

```bash
ebay bulk examples/bulk_listings.csv --dry-run
ebay bulk examples/bulk_listings.json --continue-on-error
```

### Helper commands

- `ebay auth-app` — application (client-credentials) token
- `ebay auth-user` — start user authorization (opens a browser)
- `ebay auth-exchange <code>` — store the user token in `ebay_tokens.json`
- `ebay policies` — list business policies and merchant locations
- `ebay offers` — list offers

Live helpers need credentials and, for selling, a user token. See [04-testing.md](04-testing.md).

## Publish flow (conceptual)

Photos → Media API image URLs → vision model (or dry-run stub) → pre-publish checklist → `createOrReplaceInventoryItem` → `createOffer` (AUCTION) → human confirm in production → `publishOffer`.

`price` / `comps` only call Browse, then (for `price`) recommend start and reserve and print a sold-search link. They do not publish.

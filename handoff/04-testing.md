# 04 — Testing

## What has been run

All automated tests are mocked HTTP tests (respx / pytest-httpx). The project requires Python 3.11+.

During the original build, after commit `e77bc22`, 22 tests passed in 0.32s on Python 3.12.3. After commit `bcae85b`, **39 tests passed in 0.64s**. Of those, **17 are in `tests/test_new_commands.py`**.

When this public copy was published, the same suite was re-run on Python 3.13.5 after `pip install -e ".[dev]"`: **39 passed in 0.41s**.

Run them locally with:

```bash
pip install -e ".[dev]"
pytest tests/ -v
```

A CSV parsing test (`test_bulk_csv_parsing`) failed once when empty `reserve_price` / `buy_it_now_price` cells were passed to Pydantic as `""` instead of unset. That was fixed before `bcae85b`; do not regress it.

## Test files

| File | Tests | What they cover |
|------|------:|-----------------|
| `tests/test_auth.py` | 5 | App token, code exchange, refresh, auth URL, basic-auth header |
| `tests/test_api_client.py` | 5 | Category suggestions, search, create/replace inventory, create offer, list offers |
| `tests/test_llm.py` | 4 | Dry-run generation, no-provider fallback, restricted keywords, consumable expiry |
| `tests/test_models.py` | 3 | Price config validation, title truncation, defaults |
| `tests/test_validators.py` | 5 | Pricing success/failure, pre-publish pass/warnings/missing policies |
| `tests/test_new_commands.py` | 17 | Withdraw, update, delete, bulk API methods and bulk models/file parsing |
| **Total** | **39** | All passing, all mocked |

### Names in `tests/test_new_commands.py`

- `test_withdraw_offer_success`
- `test_withdraw_offer_not_found`
- `test_update_offer_success`
- `test_get_inventory_item`
- `test_delete_offer_success`
- `test_delete_inventory_item`
- `test_delete_published_offer_fails`
- `test_bulk_create_inventory_items`
- `test_bulk_create_offers`
- `test_bulk_publish_offers`
- `test_bulk_partial_failure`
- `test_bulk_listing_row_validation`
- `test_bulk_listing_row_to_price_config`
- `test_bulk_listing_row_defaults`
- `test_bulk_result_model`
- `test_bulk_csv_parsing`
- `test_bulk_json_parsing`

These new tests mostly exercise `api_client` methods and Pydantic models. They are not CLI-level Typer `CliRunner` tests, and they do not prove that `withdraw` / `update` / `delete` / `bulk --dry-run` make zero HTTP calls. Adding those tests is on the roadmap in [05-gaps-roadmap.md](05-gaps-roadmap.md). A copy-paste cloud-agent prompt for that work is in [PROMPTS.md](PROMPTS.md#e-cursor-cloud-agent-brief-to-extend-the-cli).

## What works without credentials

- `ebay --version` (reported as `eBay Dental CLI v0.1.0`)
- `ebay --help` and per-command help, including the four new commands
- `ebay publish test_image.txt --start 29.99 --dry-run` — full preview: simulated upload, stub listing copy, checklist, JSON payload, no live listing
- The 39 unit tests

## Live sandbox: blocked, and why

No live sandbox or production calls were made during the build or when this public copy was published. Do not claim the CLI has been tested against eBay until the following are done and the results are recorded.

1. **No developer keyset.** Missing `EBAY_CLIENT_ID`, `EBAY_CLIENT_SECRET`, and `EBAY_RU_NAME`. Blocks every live API call, including `auth-app`.
2. **No sandbox test-user consent.** After keys exist, a human must run `ebay auth-user`, sign in a sandbox test user (names typically start with `TESTUSER_`), consent, and run `ebay auth-exchange <code>`. Blocks selling, `policies`, `offers`, and live `publish` / `withdraw` / `update` / `delete` / `bulk`.
3. **No business policies in sandbox.** Need fulfillment (shipping), payment, and return policies, usually created in Sandbox Seller Hub after sign-in at https://www.sandbox.ebay.com. Blocks live offer creation and publish.
4. **No merchant location.** Required for inventory item creation. Blocks live `publish` and `bulk`.

`price` and `comps` need at least an app token. eBay often recommends Production for realistic search data; if you ever search Production for comps, still keep mutating commands in sandbox until the owner says otherwise.

Setup steps are also documented in the repo `README.md` and in the [setup prompt](PROMPTS.md#c-ebay-developer-and-sandbox-setup): developer account, sandbox keyset, RuName, test user, policies, location, `.env`, then user authorization.

## Rules for adding tests

- Mock eBay HTTP. Do not put live production calls in CI.
- Prefer tests that also drive the Typer commands (dry-run makes no HTTP; delete refuses a published offer; update rejects a BIN below 130% of start; bulk validates all rows before any write).
- Keep dental restriction and expiry tests fail-closed.
- Record any live sandbox experiment in writing: command, environment, what happened, and what was blocked.

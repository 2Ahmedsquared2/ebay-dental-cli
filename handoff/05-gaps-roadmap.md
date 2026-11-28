# 05 — Known gaps and roadmap

The CLI at https://github.com/2Ahmedsquared2/ebay-dental-cli, matching Origin `main` at `bcae85b`, covers the listing lifecycle (create, research, update, withdraw, delete, bulk) with mocked tests. It is not a complete seller OS, and it has not touched eBay's sandbox yet. Prefer finishing the items below over adopting another repo (see [06-mcp-comparison.md](06-mcp-comparison.md)).

## Near-term (do these first)

1. **CLI-level dry-run tests.** The 17 new tests mostly hit the API client and models. Add Typer `CliRunner` (or equivalent) tests proving `withdraw`, `update`, `delete`, and `bulk --dry-run` make zero HTTP calls, and that confirmation / `--yes` behavior matches `publish`.
2. **Unblock sandbox testing**, only after the owner supplies a keyset and completes the human setup in [04-testing.md](04-testing.md). Record every blocked or passing live step. Start with `auth-app`, `auth-user`, `policies`, dry-run `publish`, then one sandbox publish of a clearly allowed test item.
3. **Confirm YAML bulk input**, or remove it from help. Help text lists YAML; examples and tests are CSV and JSON only.
4. **Keep the human publish gate obvious** in any new wrapper (chat, Telegram, MCP). Production must still require the owner's explicit yes.

## Medium-term (useful, not blockers)

- Listing-fee preview (`getListingFees`) before publish, so the owner sees eBay fees in the checklist.
- Required item-specifics check from Taxonomy, so publish fails early when a category field is missing.
- Handling for an auction that ends with no winner and becomes a fixed-price GTC offer (documented eBay behavior).
- Retries and backoff on HTTP 429, and structured logging of every API response (do not claim success unless the API said so).
- A pause switch or equivalent so a run can be halted mid-batch.
- Optional SQLite (or similar) lot state: draft, approved, published, sold, ended.

## Later / only if the owner asks

- Orders, fulfillment, and shipping labels.
- Best Offer, Promoted Listings, and buyer messaging (messages still need a human; see [07-email-comms.md](07-email-comms.md)).
- Video upload.
- An MCP server that wraps this same CLI or client, so Cursor or Claude can call it. Do not replace the CLI with YosefHayim's TypeScript server; that one can run *alongside* for orders and fees if the owner wants it.
- Bulk already exists; further work would be better reports, idempotency, and safer mid-batch resume — not a second bulk implementation.

## By design, not "bugs to fix"

- **No official sold-price API.** Marketplace Insights is Limited Release. The CLI links to the public Sold search. Do not add a scraper or a paid scrape MCP unless the owner accepts the User Agreement risk in writing.
- **Identity-bound setup is human work:** eBay developer account, seller account, bank link, legal entity, tax identifiers, OAuth consent, selling-limit increases, tax and FDA questions.
- **Vision models misread variants, pack counts, and tiny expiry print.** Require a dedicated expiry photo or a typed confirmation when the date is unclear.

## What popular tools handle that we still do not

From the November 28, 2026 comparison (stars and commits verified that day):

- YosefHayim/ebay-mcp (213 stars) goes much deeper on orders, fulfillment, finance, marketing, fee estimates, required fields, rate-limit retries, and test volume. It has no dental checks and does not draft listings from photos. Worth running in parallel, not merging.
- eBay's official MCP server is read-only.
- Several high-star "eBay skills" are scrapers or prompts. Do not copy them.

## Suggested order of work

1. CliRunner dry-run tests for the four new commands.
2. Sandbox keyset and a written live-test log.
3. Fee preview and required-aspects validation on `publish` / `bulk`.
4. Unsold-auction → fixed-price handling.
5. Only then orders, labels, messaging, or an MCP wrapper.

# 01 — Project overview and goals

## What this is

Ahmed built an AI-assisted listing tool for a friend who resells dental supplies at auction on eBay. That friend is the owner this bot should serve (identity **TBD**; do not invent a name). The owner needs a reliable way to turn product photos into auction listings, check live asking-price comps, and manage those listings, without scraping eBay or auto-publishing anything that could get an account banned.

The deliverable so far is a local Python CLI, `ebay-dental-cli`, not a hosted app, not an MCP server, and not a storefront. A Grok Bot is meant to run and extend that CLI for the owner, with the owner in the loop for anything that costs money, lists an item, or contacts a buyer.

Public repository: https://github.com/2Ahmedsquared2/ebay-dental-cli

## Goals

- List only through eBay's official REST APIs (Inventory, Media, Taxonomy, Account, Browse).
- Keep a human on pricing and the final publish click, especially in production.
- Draft titles and descriptions from photos with a pluggable vision model (xAI Grok, OpenAI, or Anthropic), with a no-key dry-run stub.
- Enforce auction pricing rules in code, including Buy It Now at least 130% of the start price, and an optional reserve.
- Fail closed on dental restrictions and missing expiry dates.
- Support the listing lifecycle: create one listing (`publish`), create many (`bulk`), research price (`price`, `comps`/`browse`), revise (`update`), end a live listing (`withdraw`), and remove an unpublished offer (`delete`).
- Prefer official or human-provided sold comps over scrapers.

## What "done enough to hand off" means today

The CLI, matching Origin `main` at `bcae85b`, can do the lifecycle above in dry-run and in mocked tests. It cannot yet talk to eBay's sandbox or production, because there are no developer keys in the repository. Sold prices still cannot be pulled from an official API. Orders, shipping labels, fees, and an MCP wrapper are intentionally not in the first build.

## Success for the incoming bot

- Keep the official-API, no-scrape, sandbox-default, human-approval posture.
- Get live sandbox testing unblocked only after the owner provides a keyset and completes the human-only setup steps (see [04-testing.md](04-testing.md)).
- Close the gaps in [05-gaps-roadmap.md](05-gaps-roadmap.md) without merging in a third-party eBay project.
- Talk to the owner in plain, conversational language. Do not invent personal or business details that have not been provided.

## Policy background

Operators who already run photo-to-listing agents agree on a human publish gate, money rules in code rather than in the prompt, and official APIs only. There is at least one public report of an eBay ban after AI-driven listing; the cause is unconfirmed, which is why this project stays on the official API and never publishes unattended.

eBay policy pages to reread when compliance questions come up:

- https://www.ebay.com/help/policies/prohibited-restricted-items/medicine-medical-devices-healthcare-products-policy?id=4322
- https://www.ebay.com/help/policies/prohibited-restricted-items/prescription-overthecounter-drugs-policy?id=5048

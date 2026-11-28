# 06 — MCP and resell-skill comparison

Researched Saturday, November 28, 2026. Star counts and last-commit times came from the GitHub API that day. The comparison used the CLI's stated behavior.

**Verdict: keep building `ebay-dental-cli`. Do not adopt or merge another project.** Nothing else combines photo upload, auction reserve, the 130% Buy It Now rule, live asking-price stats, and dental restricted-item / expiry checks. Almost no eBay-specific seller tool has hundreds of stars; the multi-thousand-star repos are large skill collections whose eBay part is a scraper or a prompt.

## Shortlist (ranked by stars of the eBay-relevant project)

### YosefHayim/ebay-mcp — 213 stars, MIT, TypeScript

https://github.com/YosefHayim/ebay-mcp

Last commit November 25, 2026. npm package `ebay-mcp`; registry id `io.github.YosefHayim/ebay-mcp`. README claims a very large tool surface (on the order of hundreds of tools). 131 test files, CI, Media API, auction start/reserve, and the BIN 30%-above-start rule appear in the project.

This is the strongest seller-side MCP. It can withdraw, update, delete, bulk-list, and go further into orders and fees. It has no dental compliance and does not write listings from photos. It is TypeScript, so it cannot be copied one-for-one into this Python CLI. **Use it as a parallel tool if the owner wants orders or fee estimates, not as a replacement.**

### evanslyhan/resale-agent-skill-hub — 98 stars, MIT, Python

https://github.com/evanslyhan/resale-agent-skill-hub

Last code commit May 16, 2026; last push September 12, 2026. Publish was not implemented. Price research GETs `www.ebay.com/sch/i.html` and does not even parse prices. Playwright session cookies. **Do not copy.** Scraping and cookie reuse conflict with how this project is supposed to work.

### eBay/npm-public-api-mcp — 54 stars, Apache-2.0, TypeScript

https://github.com/ebay/npm-public-api-mcp

Official eBay Inc. server. Last commit October 27, 2026. Read-only REST GET and GraphQL, production only, no sandbox, no listing. Thin test coverage. **Useful only as an extra for public lookups.**

### adbertram/cli-tools (`ebay/` package) — 6 stars for the monorepo, MIT, Python

https://github.com/adbertram/cli-tools

Closest stack to ours (Python 3.11, Typer, Pydantic). Last `ebay/` commit November 24, 2026. Media API, inventory create/publish/unpublish/delete, auctions, orders, labels, and a paid SoldComps API. Coupled to the monorepo and Playwright. No dental, reserve, or BIN logic like ours. **Borrow ideas; do not merge the monorepo.**

## Other repos worth knowing, not copying

| Repo | Stars | Note |
|------|------:|------|
| jbwashington/ebay-mcp | 20 | TypeScript/Bun; last commit March 8, 2026; no sold API |
| CooKey-Monster/EbayMcpServer | 15 | Python; last push March 2025; stale; one list-auction tool |
| CDataSoftware/ebay-mcp-server-by-cdata | 9 | Java; archived |
| mrnajiboy/ebay-mcp-remote-edition | 5 | Hosted HTTP fork/extension of a YosefHayim-style server; last push November 23, 2026 |
| 3dsellers/ebay-mcp-server | 1 | Commercial hosted MCP; no eBay dev account required |
| mvanhorn/printing-press-library (ebay skill) | 2160 for the library | README admits sustained scraping and cookie import. Against the User Agreement. Buyer/research, not listing. Do not copy. |
| browser-act/skills (ebay-sold-listings-search) | 6447 for the collection | Sold-listings scraper across marketplaces. Do not copy. |
| mohitagw15856/pm-claude-skills (resale-flip-kit) | 1612 | Prompt-only advice; no API code |

Smaller photo-to-listing agents (for example matbanik/ebay-listing-agent, lalomorales22/myBay) are useful as workflow references (unpublished offer, `--confirm` flag) but are not a drop-in replacement.

## Paid sold-comps services

CompSniper, SoldComps.io, CompsAPI, and SoldFetch offer MCP endpoints for sold data. They are not official eBay APIs, and several are explicitly scrape-flavored. **Terms-of-service risk. Do not make them the default.** Stick to the public Sold search link and optional human-pasted Terapeak numbers.

## Copyability one-liner

| Project | Copy into this CLI as-is? |
|---------|---------------------------|
| YosefHayim/ebay-mcp | No — different language; run alongside |
| eBay official MCP | No — read-only |
| resale-agent-skill-hub | No — scrape / incomplete publish |
| adbertram/cli-tools | No — monorepo-coupled; borrow patterns only |
| High-star skill collections | No — scrapers or prompts |

This CLI was behind YosefHayim on test depth and on orders/fees, and it still has not been live-tested. After `bcae85b` it is no longer behind on withdraw, update, delete, or bulk. Dental checks and photo-to-listing remain the differentiator.

# 03 — Skills design

The first plan was to add Cursor/Claude-style skill files under `skills/{publish,price,comps}/SKILL.md`, mirrored into `.cursor/skills`. Those workflows were then built as CLI subcommands instead: `ebay publish`, `ebay price`, and `ebay comps` / `ebay browse`.

That is the source of truth. **Skills, if you install any for a new bot, are thin wrappers that call those CLI commands. They contain no pricing math, no dental rules, no HTTP, and no prompt-only reimplementation of listing logic.** If a skill and the CLI disagree, the CLI wins, and you should fix the skill.

`withdraw`, `update`, `delete`, and `bulk` are also CLI commands now. Do not invent parallel skill logic for them either. You may later add equally thin wrappers that only document when to call those commands.

Ready-to-paste installation prompts, with the same `SKILL.md` text inline, are in [PROMPTS.md](PROMPTS.md#b-create-the-three-thin-wrapper-skills).

## How a new bot should install a skill

Copy the `SKILL.md` text into that bot's skill store (or a project `.cursor/skills/<name>/SKILL.md` / `skills/<name>/SKILL.md`), after the CLI is installed and `.env` is configured. The skill should assume `ebay` is on `PATH`, or tell the agent to run `python3 -m ebay_dental_cli.main` from the repo root.

## Example: browse-for-comps

```markdown
---
name: browse-for-comps
description: Search active eBay listings for dental-supply comparables by calling the ebay CLI. Use when the user wants comps, comparable prices, or a Browse-API look-up. Do not scrape eBay.
---

# Browse for comps

Use the project CLI only. Do not write your own eBay HTTP client, and do not scrape search pages.

```bash
ebay comps "QUERY" [-c CATEGORY_ID] [-n LIMIT]
# alias:
ebay browse "QUERY" [-c CATEGORY_ID] [-n LIMIT]
```

For pricing recommendations (low, high, median, average, and a start/reserve suggestion floored at a minimum), call `ebay price` instead of re-computing stats:

```bash
ebay price "QUERY" [--min MINIMUM] [--category CATEGORY_ID] [--limit N]
```

Rules:

- This only returns active asking prices. It cannot return official sold prices.
- For sold comps, show the public Sold search link the CLI prints, or ask the owner to paste Terapeak numbers. Never scrape.
- If the query looks like a restricted dental item (anesthetic, needles, implants, X-ray, amalgam, prescription devices), say so and do not encourage listing it.
- Do not publish, withdraw, update, or delete anything from this skill.
```

## Example: slash-publish (`/publish`)

```markdown
---
name: publish
description: Draft or publish an eBay dental-supply auction by calling `ebay publish`. Use when the user wants to list from photos. Always dry-run first. Never publish to production without the owner's explicit yes.
---

# Publish a listing

Call the CLI. Do not rebuild the Media, Inventory, or checklist flow in the skill.

```bash
ebay publish PHOTO [PHOTO...] --start PRICE [--reserve PRICE] [--bin PRICE] [--duration DAYS_7] [--sku SKU] [--dry-run] [--yes]
```

Required procedure:

1. Run once with `--dry-run` and show the owner the preview (title, description, checklist, payload).
2. Stop if the checklist flags a restricted item, a missing expiry on a consumable, or a Buy It Now under 130% of start.
3. In sandbox, you may proceed after the owner agrees the dry-run looks right, still without `--yes` unless they asked for it.
4. In production (`EBAY_ENV=production`), do not run without `--dry-run` and do not pass `--yes` unless the owner has clearly approved that exact listing and price.
5. Leave `EBAY_ENV` at `sandbox` unless they explicitly asked to use production.

Do not scrape comps as part of publish. If pricing is unclear, run `ebay price` first and wait for the owner to set `--start`, `--reserve`, and `--bin`.
```

## Example: slash-price (`/price`)

```markdown
---
name: price
description: Recommend eBay auction start and reserve prices for a dental item by calling `ebay price`. Use when the user asks what to start at, what a reserve should be, or whether a price is reasonable. Do not scrape sold listings.
---

# Price an item

```bash
ebay price "QUERY" [--min MINIMUM] [--category CATEGORY_ID] [--limit N]
```

The command already computes low, high, median, and average from live Browse results and recommends a start and reserve that will not go below `--min`. Report those numbers; do not invent a second formula.

For the raw listing table only, `ebay comps` is enough.

Sold prices are not available through the official API this CLI uses. Point the owner at the public Sold search link from the command output, or ask them to paste Terapeak figures. Never scrape, and do not call a paid sold-comps MCP unless the owner has accepted the User Agreement risk.
```

## What not to copy

Do not install or adapt skills that scrape `ebay.com` search pages, import browser cookies to drive Seller Hub, or auto-publish without a confirm flag. See [06-mcp-comparison.md](06-mcp-comparison.md) for projects that fail that test.

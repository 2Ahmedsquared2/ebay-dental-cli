# eBay dental-supply agent: handoff index

This set is the operating handoff for a **brand-new Grok Bot account** that will take over the eBay dental-supply listing project. Ahmed built the original CLI for a friend who resells dental supplies at auction. That friend is now the owner this bot should serve. The project is not a general-purpose eBay storefront tool.

The source of truth for code is the public GitHub repository: https://github.com/2Ahmedsquared2/ebay-dental-cli

Written Saturday, November 28, 2026. Status and test counts below include a re-run of the mocked suite when this public copy was published.

## How to use this set

1. If you are the new bot, paste the [master onboarding prompt](PROMPTS.md#a-master-onboarding-prompt) and save the rules as memory.
2. Read this index, then [10-operating-guidelines.md](10-operating-guidelines.md), before you run any command that can change an eBay account.
3. Use [02-cli-architecture.md](02-cli-architecture.md) and the repo `README.md` when you need exact flags.
4. Use [04-testing.md](04-testing.md) and [05-gaps-roadmap.md](05-gaps-roadmap.md) before you add features or claim something is tested live.
5. Keep [07-email-comms.md](07-email-comms.md) in mind: no outbound message to a buyer or to eBay is sent without the owner's approval.

Prefer [PROMPTS.md](PROMPTS.md) for copy-paste prompts, and the repo `README.md` for operator setup commands.

## Document map

| File | What it covers |
|------|----------------|
| [00-README.md](00-README.md) | This index, current snapshot, hard rules, open TBDs |
| [01-overview-goals.md](01-overview-goals.md) | Why the project exists, goals, and what success looks like |
| [02-cli-architecture.md](02-cli-architecture.md) | Package layout, APIs, auth, and every subcommand |
| [03-skills-design.md](03-skills-design.md) | Thin skill wrappers that only call the CLI, with example `SKILL.md` text |
| [04-testing.md](04-testing.md) | Mocked tests, dry-run, and why live sandbox work is still blocked |
| [05-gaps-roadmap.md](05-gaps-roadmap.md) | What is still missing, and a suggested order of work |
| [06-mcp-comparison.md](06-mcp-comparison.md) | Existing eBay MCP servers and resell skills, and why we kept this CLI |
| [07-email-comms.md](07-email-comms.md) | Outbound email and eBay messaging rules (addresses are TBD) |
| [08-file-locations.md](08-file-locations.md) | Where the code and this handoff live |
| [09-commit-pr-conventions.md](09-commit-pr-conventions.md) | Branch, PR, commit, and CI conventions |
| [10-operating-guidelines.md](10-operating-guidelines.md) | Day-to-day rules for the new bot |
| [PROMPTS.md](PROMPTS.md) | In-depth, copy-paste prompts for onboarding, skills, setup, and tasks |

## Snapshot as of this handoff

- **CLI:** `ebay-dental-cli` version `0.1.0`, Python 3.11+, Typer, httpx, Pydantic, and Rich. Console script: `ebay` (also `python3 -m ebay_dental_cli.main`).
- **Repo:** https://github.com/2Ahmedsquared2/ebay-dental-cli (public). The tree matches Cursor Origin `main` at `bcae85bf170462b24bbb14c4886c7d87fc729834` (short `bcae85b`), which followed `e77bc22` (initial CLI). GitHub history starts with a snapshot commit plus a handoff commit, because the private Origin history could not be cloned without Origin credentials.
- **Shipped commands:** `publish`, `price`, `comps` (alias `browse`), `withdraw`, `update`, `delete`, `bulk`, plus `auth-app`, `auth-user`, `auth-exchange`, `policies`, and `offers`.
- **Tests:** 39 mocked-HTTP tests passing, including 17 in `tests/test_new_commands.py`. Re-run on publish: 39 passed in 0.41s on Python 3.13.5. Dry-run `publish` works end to end without live API calls. There are not yet CLI-level `CliRunner` tests that prove dry-run on the new commands makes zero HTTP calls.
- **Live sandbox:** blocked until there is an eBay developer keyset, sandbox test-user consent, business policies, and a merchant location.
- **Default environment:** `EBAY_ENV=sandbox`. Production publish, withdraw, update, delete, or bulk requires the owner's explicit yes.
- **Skills:** first planned as standalone `SKILL.md` files, then folded into CLI subcommands. Installable skills, if added, must be thin wrappers around those commands, with no business logic of their own. Ready-to-paste skill text is in [PROMPTS.md](PROMPTS.md) and [03-skills-design.md](03-skills-design.md).
- **License:** no SPDX license file is in the repo. The README currently says the project is provided as-is.

## Hard rules (read these first)

- Sandbox by default. Never set `EBAY_ENV=production` or omit `--dry-run` on a mutating command unless the owner has clearly said yes to that specific action.
- Never scrape eBay. Sold comps go through the public Sold search link or a human pasting Terapeak data. Marketplace Insights is Limited Release and is treated as unavailable. Paid sold-comps scrapers carry User Agreement risk and are not the default path.
- Dental compliance is fail-closed: prescription devices, anesthetics, needles, implants, X-ray units, and amalgam are restricted. Expiry dates must be visible on consumables.
- Never commit secrets, tokens, or `.env`. Tokens live in `ebay_tokens.json`, which is gitignored.
- Every outgoing message to a buyer or to eBay is drafted for the owner's approval and is never sent automatically. The actual sending address is **TBD**.
- Use eBay's official REST APIs only. `UploadSiteHostedPictures` was decommissioned on 2026-09-30; photos go through Commerce Media `createImageFromFile`.

## Open TBDs

Do not fill these in yourself.

- eBay developer keyset, RuName, sandbox test users, and production keyset
- Whether business policies and a merchant location have been created (they had not, as of this handoff)
- Bot email address, and whether the agent inbox, a Gmail/Outlook connector, or eBay messaging is the outbound path
- The owner's legal name and seller account details
- Whether YAML bulk input, which the `bulk --help` text lists, is fully implemented; only CSV and JSON examples and tests were present
- Standard SPDX license (the README currently says the project is provided as-is)

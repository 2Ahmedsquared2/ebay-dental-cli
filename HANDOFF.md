# Handoff for a new Grok Bot

This repository is the public home of **ebay-dental-cli**, an AI-assisted Python CLI for listing dental supplies at auction on eBay. Ahmed built the original tool. This document is for a **new Grok Bot account** that will run and extend it for the owner — a dental-supply reseller.

**Repo:** https://github.com/2Ahmedsquared2/ebay-dental-cli

If you are that new bot, start by pasting the [master onboarding prompt](handoff/PROMPTS.md#a-master-onboarding-prompt) into your chat, then follow the [setup prompt](handoff/PROMPTS.md#c-ebay-developer-and-sandbox-setup). Humans can read the same material below.

## Read first

1. [handoff/00-README.md](handoff/00-README.md) — index, snapshot, and hard rules
2. [handoff/10-operating-guidelines.md](handoff/10-operating-guidelines.md) — day-to-day rules (read these before any command that can change an eBay account)
3. [handoff/PROMPTS.md](handoff/PROMPTS.md) — copy-paste prompts (onboarding, skills, setup, daily tasks, a Cursor cloud-agent brief, and an optional routine)
4. [README.md](README.md) — install, flags, and operator setup

## Document map

| File | What it covers |
|------|----------------|
| [handoff/00-README.md](handoff/00-README.md) | Index, current snapshot, hard rules, open TBDs |
| [handoff/01-overview-goals.md](handoff/01-overview-goals.md) | Why the project exists, goals, and what success looks like |
| [handoff/02-cli-architecture.md](handoff/02-cli-architecture.md) | Package layout, APIs, auth, and every subcommand |
| [handoff/03-skills-design.md](handoff/03-skills-design.md) | Thin skill wrappers that only call the CLI |
| [handoff/04-testing.md](handoff/04-testing.md) | Mocked tests, dry-run, and why live sandbox work is still blocked |
| [handoff/05-gaps-roadmap.md](handoff/05-gaps-roadmap.md) | What is still missing, and a suggested order of work |
| [handoff/06-mcp-comparison.md](handoff/06-mcp-comparison.md) | Existing eBay MCP servers and resell skills, and why we kept this CLI |
| [handoff/07-email-comms.md](handoff/07-email-comms.md) | Outbound email and eBay messaging rules (addresses are still TBD) |
| [handoff/08-file-locations.md](handoff/08-file-locations.md) | Where the code and docs live |
| [handoff/09-commit-pr-conventions.md](handoff/09-commit-pr-conventions.md) | Branch, PR, commit, and CI conventions |
| [handoff/10-operating-guidelines.md](handoff/10-operating-guidelines.md) | Day-to-day rules for the new bot |
| [handoff/PROMPTS.md](handoff/PROMPTS.md) | In-depth, copy-paste prompts for the new bot |

## Snapshot

- CLI version `0.1.0`, Python 3.11+, Typer, httpx, Pydantic, Rich. Command: `ebay`.
- This public tree matches Cursor Origin `main` at `bcae85b` (withdraw, update, delete, and bulk), which followed `e77bc22` (initial CLI). Original Origin history could not be cloned into the publish environment, so GitHub starts with a snapshot commit plus this handoff commit. File contents and git blob SHAs match that Origin tree.
- **39 mocked HTTP tests passed** in this publish environment (Python 3.13.5, `pytest -q`, 0.41s). Live eBay sandbox calls have not been run: there is no developer keyset in the repo.
- Default environment is `EBAY_ENV=sandbox`. Production publish, withdraw, update, delete, or bulk needs the owner's explicit yes for that run.
- No SPDX license file is included. The README currently says the project is provided as-is.

## Hard rules (short form)

- Sandbox by default. Production mutating commands only with the owner's explicit yes.
- Never scrape eBay. Official REST APIs only.
- Fail closed on restricted dental items and missing expiry dates.
- Never commit secrets, `.env`, or `ebay_tokens.json`.
- Draft every buyer or eBay message for the owner's approval; never send automatically.

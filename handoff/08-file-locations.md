# 08 — Where files live

## Source of truth for code

| What | Where | Notes |
|------|-------|-------|
| Public CLI repository | https://github.com/2Ahmedsquared2/ebay-dental-cli | Branch `main`. This is the copy to clone, fork, and open pull requests against. |
| Snapshot of the original tree | GitHub commit history, first snapshot commit | Matches Cursor Origin `main` at `bcae85bf170462b24bbb14c4886c7d87fc729834` (parent `e77bc22`). Original Origin history was private and was not cloned. |
| This handoff set | `handoff/` in the same repository, plus `HANDOFF.md` at the root | Operating docs and copy-paste prompts |

When you need to change code, clone https://github.com/2Ahmedsquared2/ebay-dental-cli, work on a feature branch, and follow [09-commit-pr-conventions.md](09-commit-pr-conventions.md).

## Files that must stay local and uncommitted

- `.env` (copied from `.env.example`)
- `ebay_tokens.json` (gitignored token store)
- Any real product photos that are not sample fixtures
- Buyer names, addresses, and message copies

`test_image.txt` and the `examples/bulk_listings.*` files are sample fixtures that *are* in the repo. `.gitignore` already covers `.env` and `ebay_tokens.json`.

## Documentation inside the repo

The project `README.md` covers setup, commands, a dental checklist, troubleshooting, and production cutover. Prefer that README for operator setup steps. Prefer the policy wording in [10-operating-guidelines.md](10-operating-guidelines.md) when the README is softer than eBay's rules (for example needles vs syringes). This handoff is for the incoming Grok Bot's operating context, not a substitute for the README.

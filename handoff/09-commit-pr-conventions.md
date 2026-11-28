# 09 — Commit and PR conventions

## What happened so far

The CLI was first built on `main` of a private Cursor Origin repository, with no pull requests:

```
bcae85b Add four new CLI commands: withdraw, update, delete, bulk
e77bc22 Build eBay Dental CLI with AI-powered listing generation
```

This public GitHub copy at https://github.com/2Ahmedsquared2/ebay-dental-cli starts with a snapshot of that tree (file contents and git blob SHAs match Origin `bcae85bf170462b24bbb14c4886c7d87fc729834`), plus a documentation commit for this handoff. Original Origin history could not be cloned.

**Going forward, do not keep stacking work directly on `main` unless the owner explicitly asks for that again.**

## Proposed conventions

- **Feature branches.** Name them after the work, for example `feat/cli-dry-run-tests` or `fix/bulk-yaml`. Open a PR into `main`.
- **Tests before merge.** Mocked tests must pass (`pytest tests/ -v`). Add or extend tests for every new command or rule. Do not merge failing or skipped-without-reason suites.
- **Conventional commit messages.** Examples: `feat: add getListingFees to the publish checklist`, `test: CliRunner dry-run makes no HTTP calls`, `docs: record sandbox live-test results`, `fix: treat empty CSV reserve as unset`.
- **No secrets.** Never commit `.env`, `ebay_tokens.json`, keysets, or production tokens. Review diffs for credentials before you push.
- **No live production calls in CI.** CI should run mocked tests only. Sandbox experiments are manual, documented, and opt-in.
- **Dry-run default in any wrapper or example** you add. Examples should show `--dry-run` first. Do not add a script that publishes as its default path.
- **Do not rotate or invent credentials** in the repo. Do not add real seller addresses or buyer PII to fixtures.

## Reviews

Until branch protection or required reviewers are set (status **TBD**), still write the PR as if someone else will read it: why the change exists, how you tested it, and any live eBay effect it could have. Mutating-API changes should say so in the PR body.

## Cloud agents

If you dispatch a cloud agent, tell it the branch policy, the test command, and "do not push secrets; do not call production." Prefer a PR over a direct push to `main`. A ready-to-paste brief for adding CliRunner dry-run tests is in [PROMPTS.md](PROMPTS.md#e-cursor-cloud-agent-brief-to-extend-the-cli).

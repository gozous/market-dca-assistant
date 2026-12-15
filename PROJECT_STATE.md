# PROJECT_STATE — Market DCA Assistant

**Updated:** 2026-12-15  
**Project repository:** https://github.com/gozous/market-dca-assistant  
**Current baseline:** `bfa0c2d56548a19b79df487a8e8e14dc46c5030f`  
**Preparation branch:** `security-migration-prep`  
**Preparation HEAD:** pending checkpoint commit  
**Governance:** operating system 1.8.0 · project instructions 1.1.0  
**Stage:** Security migration preparation

## Goal

Protect the full source repository and development history while retaining a publicly accessible, minimal GitHub Pages deployment at:

`https://gozous.github.io/market-dca-assistant/`

The user approved the split-repository migration on 2026-12-15. No repository visibility, repository rename, Pages configuration, token, secret, or variable has been changed by this work.

## Target architecture

- Private source repository: `gozous/market-dca-assistant-source` (rename of the current repository).
- Public Pages repository: initially `gozous/market-dca-assistant-pages-staging`, later renamed to `gozous/market-dca-assistant` after staging validation.
- Public Pages contents: `index.html` plus the six data files listed in `SECURITY_MIGRATION.md`.
- Source-to-Pages deployment: reusable GitHub Actions workflow; Fine-grained PAT scoped only to the public Pages repository.
- The public frontend's HTML/JavaScript remains inspectable because browsers must download it. Python engine, scripts, backtests, tests, and development history remain in the private source repository.

## Confirmed current state

- Existing repository is public; default branch is `main`.
- Existing Pages URL is `https://gozous.github.io/market-dca-assistant/`.
- Current workflow writes daily data to `docs/data` and uses `FRED_API_KEY` as an Actions secret.
- Current page fetches `latest.json`, `sell_rule_validation.json`, `buy_signal_validation.json`, `rule_recalibration.json`, `history_oos.csv`, and `history_oos_runs.csv`.
- `source_health.json`, legacy history files, Python source, API code, tests, and backtest code are not needed by the static page.
- Latest checked data snapshot was generated 2026-12-12 and contains S&P 500 data through 2026-12-11.
- Current `api/main.py` is not part of the Pages site; it has permissive CORS and must not be exposed as a live API without a separate security review.
- No actual API key value was found in the current files inspected. A complete historical Git-object secret scan has not yet been performed.

## Progress

- [x] Read current governance INDEX and relevant rules.
- [x] Confirmed governance version declarations: README / MASTER_RULES / CHANGELOG = 1.8.0.
- [x] Confirmed PROJECT_INSTRUCTIONS.txt = 1.1.0; matches the active project instruction version.
- [x] Inspected current repository structure, Pages source files, data dependencies, and daily workflow.
- [x] Created preparation branch `security-migration-prep`.
- [x] Added allowlisted Pages publishing workflow.
- [x] Pin existing daily workflow actions to verified full commit SHAs.
- [x] Add reusable publishing workflow with fixed file allowlist, target-repository validation, JSON/CSV schema checks, and basic credential-pattern scan.
- [x] Connect successful daily updates to the reusable publishing workflow.
- [x] Add deployment runbook and migration checkpoint.
- [x] Parse both workflow YAML files and check the deployment allowlist against the current page's data references.
- [ ] User-side GitHub administration: create public staging repository and enable Pages.
- [ ] Populate and validate staging before changing the existing source repository.
- [ ] Rename current repository to `market-dca-assistant-source` and make it private.
- [ ] Rename validated staging repository to `market-dca-assistant`.
- [ ] Create Fine-grained PAT; add source-repository secret and variable.
- [ ] Merge preparation branch to private source `main` and run deployment workflow.
- [ ] Validate final URL and automated data publishing.
- [ ] Validate final URL, data freshness, all tabs, and deployment automation.
- [ ] Perform independent QA and final security review.

## Blockers / external actions

The connected GitHub tools can read repositories and write files/branches, but do not expose repository creation, repository visibility/rename, GitHub Pages settings, Actions secrets, or Actions variables. Those administrative steps must be completed by the repository owner in GitHub Settings. Do not claim these settings have been changed until verified.

## Verification performed

- Workflow YAML syntax parsed successfully with PyYAML BaseLoader.
- Confirmed the page's six relative data references are all inside the deployment allowlist.
- Confirmed the current CSV headers satisfy the deployment schema checks.
- Verified the checkout/setup-python action refs resolve to full commit SHAs.
- The publishing workflow has not been executed: no staging repository, Pages configuration, deployment token, or Actions variable exists yet.
- Full historical Git-object secret scan is NOT RUN. A local `git clone` attempt was blocked because this execution environment cannot resolve `github.com`.
- Browser-level staging checks, Actions integration tests, and independent QA are NOT RUN.

## Next action

The repository owner must first create the public staging repository and enable Pages. The assistant can then populate and validate staging before the current source is renamed/private. After the staging site passes, the owner completes the final cutover and Actions secret/variable setup; then merge this branch, run the publishing workflow, perform the historical secret scan, and complete independent QA.

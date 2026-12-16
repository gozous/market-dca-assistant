# PROJECT_STATE — Market DCA Assistant

**Updated:** 2026-12-16  
**Project repository:** https://github.com/gozous/market-dca-assistant  
**Current baseline:** `bfa0c2d56548a19b79df487a8e8e14dc46c5030f`  
**Preparation branch:** `security-migration-prep`  
**Governance:** operating system 1.8.0 · project instructions 1.1.0  
**Stage:** Staging assets copied; Pages activation and independent QA blocked

## Goal

Protect the full source repository and development history while retaining a publicly accessible, minimal GitHub Pages deployment at:

`https://gozous.github.io/market-dca-assistant/`

The user approved the split-repository migration on 2026-12-15. No source-repository visibility, rename, Pages configuration, token, secret, or variable has been changed by this work. The user created the staging repository on 2026-12-16; approved static assets have been copied there.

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
- Latest checked data snapshot was generated 2026-12-15 15:35 UTC and contains S&P 500 data through 2026-12-14. The 2026-12-15 scheduled run succeeded, but the expected 2026-12-15 market close is not yet represented as of 2026-12-16 KST.
- Current `api/main.py` is not part of the Pages site; it has permissive CORS and must not be exposed as a live API without a separate security review.
- No actual API key value was found in the current files inspected. A complete historical Git-object secret scan has not yet been performed.

## Progress

- [x] Read current governance INDEX and relevant rules.
- [x] Confirmed governance version declarations: README / MASTER_RULES / CHANGELOG = 1.8.0.
- [x] Confirmed PROJECT_INSTRUCTIONS.txt = 1.1.0; matches the active project instruction version.
- [x] Inspected current repository structure, Pages source files, data dependencies, and daily workflow.
- [x] Created preparation branch `security-migration-prep`.
- [x] Added allowlisted Pages publishing workflow with an explicit owner-controlled enable gate.
- [x] Pin existing daily workflow actions to verified full commit SHAs.
- [x] Add reusable publishing workflow with fixed file allowlist, target-repository validation, JSON/CSV schema checks, and basic credential-pattern scan.
- [x] Connect successful daily updates to the reusable publishing workflow; publishing remains skipped until `PAGES_DEPLOY_ENABLED=true`.
- [x] Add push-triggered incremental and manual/weekly full-history Gitleaks scans using full-depth checkout, redaction, and no SARIF artifact/job summary.
- [x] Add deployment runbook and migration checkpoint.
- [x] Correct `DEPLOY.md` so GitHub Free's public-Pages requirement and public data boundary are explicit.
- [x] Add fail-closed deployment guards: reject target equal to source repository and verify the target is public before checkout/push.
- [x] Parse all three workflow YAML files, Bash run blocks, embedded Python, and check the deployment allowlist against the current page's data references.
- [ ] User-side GitHub administration: create public staging repository and enable Pages. Repository creation verified; Pages activation not verified (`has_pages=false`).
- [ ] Obtain independent QA review and merge preparation PR to current `main` (publishing gate remains disabled).
- [ ] Run full-history secret scan; resolve any findings.
- [ ] Investigate Daily Score Update schedule gap and refresh/verify current market data.
- [ ] Populate and validate staging before changing the existing source repository. Approved assets copied and all seven source blob SHAs match; live Pages/browser validation remains blocked.
- [ ] Rename current repository to `market-dca-assistant-source` and make it private.
- [ ] Rename validated staging repository to `market-dca-assistant`.
- [ ] Create Fine-grained PAT; add source-repository secret and `PAGES_DEPLOY_REPO` / `PAGES_DEPLOY_ENABLED` variables.
- [ ] Enable automated publishing and validate final URL / daily workflow.
- [ ] Validate final URL, data freshness, all tabs, and deployment automation.
- [ ] Perform independent QA and final security review.
- [ ] Record manual independent QA approval outside GitHub's required-review controls: GitHub Free personal accounts do not support protected branches/rulesets on private repositories; current `main` is unprotected. Upgrade to Pro only if enforceable private-branch review gates are required.

## Blockers / external actions

The connected GitHub tools can read repositories and write files/branches, but do not expose repository creation, repository visibility/rename, GitHub Pages settings, Actions secrets, or Actions variables. Those administrative steps must be completed by the repository owner in GitHub Settings. Do not claim these settings have been changed until verified. GitHub Free personal accounts also do not support protected branches/rulesets on private repositories; independent QA cannot be enforced as a required review after privatization.

## Verification performed

- All three workflow YAML files parsed successfully with PyYAML BaseLoader; the repository secret-scan workflow was re-parsed after adding push, manual, and weekly triggers. All Bash run blocks passed `bash -n`, and the embedded deployment-validation Python block passed AST parsing. The new target-safety shell block passed `bash -n`; behavior tests passed for same-source rejection, private-target rejection, public-target acceptance (mocked GitHub API response), unapproved-target rejection, and missing-token rejection.
- Gitleaks Action v3.0.0 tag resolves to the pinned verified commit; action source confirms `--redact`, and SARIF artifact upload, job summary, and PR comments are disabled. Every branch push triggers an incremental scan; a full-history scan is configured for manual dispatch and every Monday at 04:17 UTC.
- Gitleaks v8.30.1 source confirms the default `detect` Git scan uses `git log --full-history --all`; with `fetch-depth: 0`, the workflow scans reachable history across fetched branches/tags.
- Checkout and setup-python pinned commits both declare Node 24 runtime, avoiding the retired Node 20 runtime.
- Confirmed the page's six relative data references are all inside the deployment allowlist.
- Confirmed the current CSV headers satisfy the deployment schema checks.
- Executed the deployment-validation Python block against a synthetic valid payload (PASS) and a synthetic GitHub-token-like value (correctly rejected).
- Checked the six deployment data files and `index.html` for common GitHub/AWS/OpenAI token, private-key, FRED-key assignment, and email patterns; no matches. Also searched the current default branch for common GitHub/AWS/Stripe/OpenAI/Slack/Google key prefixes, PEM private-key marker, and generic API key/secret/password assignments; no matches. These are limited current-tree checks, not a complete secret scan.
- Verified the checkout/setup-python action refs resolve to full commit SHAs.
- The automated publishing workflow has not been executed: the staging repository now exists, but Pages is not active according to repository metadata; deployment token and Actions configuration remain unverified. The same-repository/public-target guards passed isolated shell tests; the complete GitHub Actions workflow has not been executed and still requires staging runtime confirmation.
- All push-triggered Gitleaks runs observed during preparation completed successfully; each log shows a redacted commit-range scan and `No leaks detected`. These cover only newly pushed commits, not prior history.
- Full historical Git-object secret scan is NOT RUN. A local `git clone` attempt was blocked because this execution environment cannot resolve `github.com`.
- Supply-chain follow-up: `scripts/requirements.txt` uses lower-bound-only versions and the daily workflow installs `pytest` without a pin. `FRED_API_KEY` is injected only into the compute step, after package installation, but installed package code can persist into later Python execution. Lock all direct/transitive dependencies (ideally with hashes) and pin test tooling before claiming complete CI supply-chain hardening.
- Browser-level staging checks, Actions integration tests, and independent QA are NOT RUN.
- Operations observation (2026-12-15): the latest visible scheduled Daily Score Update run and data commit are dated 2026-12-12; `latest.json` contains S&P 500 data through 2026-12-11. No later scheduled run was found, despite the current weekday 21:30 UTC cron. This freshness/schedule gap must be investigated or manually corrected before staging can pass.

## Next action

The owner has created the public staging repository. Enable Pages from `main` / `/(root)` and verify its build. Obtain independent QA before merging PR #1. Run the redacted full-history secret scan, verify current market-data freshness, and complete staging browser validation. Only then privatize/rename the source, rename staging to the final Pages name, add narrowly scoped token/variables, enable publishing, and complete final independent QA.

## 2026-12-16 staging evidence

- Source snapshot: `698df92da739a7e1710bb899cd7f3d88bfdebd03` (already public). Staging repository: `gozous/market-dca-assistant-pages-staging`, public, default branch main; staging commit `491dd4fc64be7b7e5a4486b61c3ca22dd3f42bd6`.
- Performed preliminary staging copy before the PR merge and full-history scan, as a reversible independent task using only previously public, approved files; no source repository changes or cutover. All seven copied files are byte-identical to source (matching Git blob SHAs); the eighth file is .nojekyll. The staging tree contains no other files. The original placeholder README was removed. Four JSON files parsed, CSV headers checked, and common secret-pattern screening found no matches in those seven assets. This does not establish absence of historical secrets.
- Repository API reports `has_pages=false` and no staging Actions runs; public URL and latest.json URL could not be opened by the available web tool. Pages settings endpoint is unavailable, and browser connector lacks its originating browser context. No live functional pass claimed.
- Source scheduled update run 49577739570 succeeded on 2026-12-15 15:34 UTC. Market date still 2026-12-14; freshness gate remains open. Source PR #1 is draft, with no independent review. Full-history scan remains NOT RUN.
- Progress on existing checklist: 14/26 (53.8%) completed items; staging copy is partial completion of the existing staging task, not a separate completed gate. Independent QA remains BLOCKED.

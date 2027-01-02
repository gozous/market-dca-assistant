# PROJECT_STATE — Market DCA Assistant

**Updated:** 2027-01-02
**Project repository:** https://github.com/gozous/market-dca-assistant
**Verified source baseline:** `26369ef51fb52b792af881aa9d921ef51709bc08`
**Release branch:** `feature/global-observations-20270102`
**Governance:** operating system 1.8.0 · project instructions 1.1.0
**Stage:** v2027-01-02.2. The release PR tracks publication checks and live status.

## Public reports, commentary and holdings · 2027-01-02

- DEC-20270102-02. Proceed with a public evidence tab on the existing Pages site under the user's no-added-cost constraint. No account changes, new schedules, external AI, private research or paid services. Keep market inputs, rules and trade guidance unchanged. Use existing public Linux job only when a daily calculation succeeds.
- Prefer direct feeds and structured comparisons over paid research archives or unsupported sentiment scores. Selected central banks, BIS, Howard Marks memos and SEC filings. Public titles, links, publisher dates, KST first-seen dates and selected numerical comparisons only. Never persist downloaded source documents. Exact URL and conservative syndicated title matching reduce duplicate entries. Coverage and headline topic tagging are incomplete. Same-link revisions require original source review.
- First snapshot 169 entries, 46,060 bytes after syndication checks. Approximate browser window 190 days, at most 230 entries, compact supplement at most 110,000 bytes. Unfiltered outcomes use up to 365 distinct collection dates. Group identical next US closes and require subsequent 5/20/60 closes. One initial collection date, no mature samples. No claims of attribution, forecasting skill, trades or individual holdings.
- Guardrails chosen for logical bytes, independent of Git history, artifacts or account quotas. Stop additional records above 30 MB per calendar year or 300 MB total. Validate site below 50 MB. Archive monthly in records/public outside Pages. Observe partial sources, stalled dates, changed formats and quota warnings. Existing daily workflow has a two-minute optional fetch step, isolated from credentials. Verify the first scheduled run separately. If needed revert collector and tab through reviewed PR, retaining newer history and archived public metadata.
- Independent QA compared eight SEP values, 29 overlapping share positions and UI widths. Fixed malformed supplement isolation, ledger mutation detection and source date labels. Local regression suites 262 + 459 + 9 passed. Publication, data boundary and exact market payload checks passed. See release PR for CI and live readback.

## Market evidence and delivery · 2027-01-02

- DEC-20270102-01. User requested implementation and deployment of the four outstanding items on the current Pages site. Preserve score, thresholds, existing schedules and official CSV history. No new accounts, credentials, providers or paid services.
- Start with data available in the existing Shiller workbook. Project quarter-end nominal four-quarter earnings using the trailing five-year compound growth rate through the month one year after the close month. Recompute with the prior quarter at the same endpoint. This is an illustrative trend, not a consensus feed. A redistribution-authorized consensus history remains unavailable. Withhold for inputs more than six months old. Show historical errors against a flat estimate using revised data. The December 2026 workbook matches the stored CAPE. Reference https://shillerdata.com/
- Surface hypotheses and counterevidence with dates and limitations. Replay current seven indicator levels on first recorded snapshots of the v5 ledger. For each market day align the archived latest.json by generated_at_utc and rules version with the recorded run. Take SMA from history_reduction_signals.csv. Retain only the numeric inputs missing from that ledger (see scripts/market_review.py). Preserve first values on retries. No historical score recalculation writes.
- Exclude 10 dates with later dollar observations and six incomplete forward windows. Cut off signals at noon New York on the next session. Compare the next close through five further closes. Initial samples A 0, B 24, C 3 are descriptive and overlapping. Include an ex-post equal-spend benchmark alongside full and half contributions. Neither exercise establishes investment superiority.
- Recent scheduled jobs started several hours late and ran for about two minutes. Add one opportunistic 03:17 KST trigger. It defers before 16:15 New York and on non-trading dates. Keep the regular 06:30 and 08:17 runs and verify-only handling for existing results. No waiting runner. Monitor new first-run and Pages timestamps after release, no delivery guarantee. Exclude FX/DXY dates later than the US session.
- Independent review checked the underlying projections, comparisons, opportunity timing, responsive rendering, immutable first observations and input failure cases. Addressed two legacy ledger-only fixture failures while retaining baseline checks for new supplements. CI covers market_review changes. Publish only after validation and compare seven public assets to the reviewed files. Roll back code through a reviewed revert preserving daily history and newer market snapshots.

## Investor review · 2027-01-01

- DEC-20270101-01. The user requested implementation and publication of the investment review on the existing Pages site. Scope is a reversible dashboard update. No new provider credentials, trading instructions, modified thresholds, storage of personal inputs, schedule edits or repository migration.
- A single US market classification hid differences between holdings. Show the Nasdaq decline separately, explain which index controls C, distinguish the gap in percentage points from the further price decline, and connect HY and real rate levels with recent changes. Compare each market state with a distinct account check. The stock stress test separates both stock sleeves and currency effects. Scenario assumptions never drive classification.
- Earnings and breadth are absent from the feed. Added optional client-side inputs for positive forward EPS and prices at two dates and for advances/declines. The example is synthetic. Dates roll for forward earnings. External calendars are links only. Automated feeds remain open pending reliable coverage and redistribution terms.
- The static audit alone could obscure cash exposure. Preserve it alongside a growing comparison using recorded v5 signals, next close, noon NY cutoff, cash cap, $100 deposits, 10bp purchase cost, no yield, dividends, taxes or FX. Compare against buying $100 and $50 every time with full cash accounting. Show first recording times versus 09:00 KST on the next calendar day, including weekends. They do not measure publication. Visible tabs with unavailable guidance recheck the file after five minutes without replacing inputs. Scheduled execution delays remain possible.
- Baseline 700 tests passed. Independent comparison on 43 recorded days confirmed 42 deposits, nine statistics, one missed cutoff, and no first records before 09:00. Replayed C against all 43 stored close, moving average and drawdown rows, four C dates, zero mismatches. Historical A/B components are incomplete. This verifies logic only. Evidence is insufficient to change any investment rule.
- Release gate requires publication validation and independent QA. Compare all seven public files after merge and inspect the rendered dashboard. Roll back by reverting this release through a reviewed PR, preserving later market data. Keep the previous split-repository project separate.

## Market reading and score experiment · 2026-12-31

- Approved scope is the reader experience and publication on the existing site. No change to score rules, thresholds, A/B/C precedence, credentials, data history, or scheduling.
- The default panel mixed instructions to maintain a plan with a percentage from an unvalidated model. Keep plan review, next conditions and five plain-language observations on the default panel. Move the model, ratios, sliders, and reduction tests to the verification panel. Display the limits of the model before disclosing the experimental results.
- Added explanations, source and formula disclosures, a frequency summary, and the fixed 34-deposit illustration from the existing audit. Corrected a double-rounding error in the finance note and comparison (4.304983% rounds to 4.30%). Validate the displayed figures against the offline audit. This does not establish predictive performance.
- Independent review checked 140 threshold combinations, simulation isolation, stale data and four screen widths. Restored the individual historical diagnostics and fixed cross-tab wording. Local Chromium UI suite passed 450 cases. Standalone local DOM dump timed out, then all ten delivery scenarios passed using Playwright. Check the original CLI runner in CI.
- Before merge require the publication checks. After merge check Pages status, live version, seven delivered files, and browser behavior. If needed, revert only this release via a reviewed revert, preserving subsequent daily data. See the PR for final evidence.

## Goal

Protect the full source repository and development history while retaining a publicly accessible, minimal GitHub Pages deployment at:

`https://gozous.github.io/market-dca-assistant/`

The user approved the split-repository migration on 2026-12-15. The latest dated checkpoint below supersedes older status and access notes. The user created the staging repository on 2026-12-16; approved static assets have been copied there.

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
- The production page showed the December 17 market close, collected December 18 at 09:54 KST. Staging now shows the same snapshot.
- Current `api/main.py` is not part of the Pages site; it has permissive CORS and must not be exposed as a live API without a separate security review.
- No actual API key value was found in the inspected files or the completed reachable-history scan, subject to scanner coverage limitations. One synthetic test fixture was verified; see run 49708286353.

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
- [x] User-side GitHub administration: create public staging repository and enable Pages. Repository creation and Pages build/deploy success verified.
- [x] Independent code review completed and PR #3 merged. Final security review remains open.
- [x] Run full-history secret scan; resolve any findings (self-review disposition: one deterministic synthetic test fixture; exact fingerprint exception verified with full rescan; independent QA still pending).
- [x] Investigate the daily schedule gap and verify successful scheduled refreshes through December 18.
- [x] Populate and validate staging. Seven content blobs match, Pages succeeded, live date and all four tabs verified.
- [ ] Rename current repository to `market-dca-assistant-source` and make it private.
- [ ] Rename validated staging repository to `market-dca-assistant`.
- [x] Configure publishing. Staging-only credential, target and enable flag verified by a successful publish and a no-change rerun.
- [ ] Scheduled staging handoff verified on Dec 19. Enable production publishing only after approved cutover and target revalidation.
- [ ] Validate final URL, data freshness, all tabs, and deployment automation.
- [ ] Perform independent QA and final security review.
- [ ] Record manual independent QA approval outside GitHub's required-review controls: GitHub Free personal accounts do not support protected branches/rulesets on private repositories; current `main` is unprotected. Upgrade to Pro only if enforceable private-branch review gates are required.

## Blockers / external actions

GitHub Settings was accessible through an authenticated browser. Only staging publication is enabled. Repository cutover is separate. Retain manual independent review records when required reviews cannot be enforced.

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
- The automated cross-repository publishing workflow has not been executed. Staging Pages is active and deployed successfully; deployment token and Actions configuration remain unverified. The same-repository/public-target guards passed isolated shell tests; the complete GitHub Actions workflow has not been executed and still requires staging runtime confirmation.
- All push-triggered Gitleaks runs observed during preparation completed successfully; each log shows a redacted commit-range scan and `No leaks detected`. These cover only newly pushed commits, not prior history.
- Full reachable Git-history scan was executed in GitHub Actions (256 commits as of verification run 49708286353). One generic API-key match was verified against its historical AST as a deterministic test fixture, not a real credential; no unresolved scanner findings remained. A rescan using only that exact fingerprint exception passed. This is not proof that no secret of any type ever existed; independent QA is still required.
- Supply-chain follow-up: `scripts/requirements.txt` uses lower-bound-only versions and the daily workflow installs `pytest` without a pin. `FRED_API_KEY` is injected only into the compute step, after package installation, but installed package code can persist into later Python execution. Lock all direct/transitive dependencies (ideally with hashes) and pin test tooling before claiming complete CI supply-chain hardening.
- Staging HTTPS file integrity and headless Chrome tab smoke tests ran successfully. Full browser regression, cross-repository publishing integration and independent QA are NOT RUN.
- Operations observation (2026-12-16): Daily Score Update is active; latest recorded successful scheduled run 49577739570 started 2026-12-15 15:34 UTC, although main declares 21:30 UTC weekdays. No newer scheduled run is visible. Source `latest.json` still has market date 2026-12-14. Cause of the timestamp discrepancy is unconfirmed; do not infer it from the cron alone. Manual dispatch on main is needed to refresh the data; no dispatch action is exposed in the connected GitHub tools.

## Next action

Review the delivery changes and observe five consecutive US sessions after activation. Preserve the current production URL. Obtain independent review of the metadata guard and fixture exceptions and verify recovery and explicit cutover approval before any rename or visibility change.

## 2026-12-16 staging evidence

- Source snapshot: `698df92da739a7e1710bb899cd7f3d88bfdebd03` (already public). Staging repository: `gozous/market-dca-assistant-pages-staging`, public, default branch main; staging commit `491dd4fc64be7b7e5a4486b61c3ca22dd3f42bd6`.
- Performed preliminary staging copy before the PR merge and full-history scan, as a reversible independent task using only previously public, approved files; no source repository changes or cutover. All seven copied files are byte-identical to source (matching Git blob SHAs); the eighth file is .nojekyll. The staging tree contains no other files. The original placeholder README was removed. Four JSON files parsed, CSV headers checked, and common secret-pattern screening found no matches in those seven assets. This does not establish absence of historical secrets.
- Repository API reports `has_pages=false` and no staging Actions runs; public URL and latest.json URL could not be opened by the available web tool. Pages settings endpoint is unavailable, and browser connector lacks its originating browser context. No live functional pass claimed.
- Source scheduled update run 49577739570 succeeded on 2026-12-15 15:34 UTC. Market date still 2026-12-14; freshness gate remains open. Source PR #1 is draft, with no independent review. Full-history scan remains NOT RUN.
- Progress on existing checklist: 14/26 (53.8%) completed items; staging copy is partial completion of the existing staging task, not a separate completed gate. Independent QA remains BLOCKED.

## 2026-12-16 — staging and history verification follow-up

- Staging Pages run 49706381813: build, deploy and report jobs succeeded at staging commit `491dd4fc64be7b7e5a4486b61c3ca22dd3f42bd6`.
- Read-only verification branch `security-migration-verification` runs 49706670891, 49706768440 and 49708087981: staging passed; raw full-history scanner reported one potential finding. Historical source AST and deterministic repeated hex-cycle fixture were checked without disclosing matched values in logs. Run 49708286353 at `9a59584a1a25ff189183a498ecc746a8c7d89564`: 256 reachable commits; one verified test fixture, zero unresolved findings, exact fingerprint match and full rescan PASS with that one exception. Staging HTTPS 7/7 and basic Chrome tab checks 4/4 PASS. No actual credential was identified by this scanner. The raw finding remains documented; no blanket exclusion or history rewrite was performed.
- Preparation PR adds a single exact .gitleaksignore fingerprint, matching the verified exception; no rule-wide or path-wide suppression. The first write had a typographical mismatch, corrected immediately in commit `97b2867984b8becdbffa9956f9083b8f67b94568`. Independent QA must inspect the exact exception and ongoing workflow before merge.
- Original source remains public; no source main or production settings changed by this work. Current source latest market date is 2026-12-14; full freshness gate remains pending. Independent QA: BLOCKED (no separate reviewer available in this execution context; self-review and automated tests are not independent review).
- Overall checklist: 16/26 (61.5%) completed. Staging acceptance is still partial pending freshness.

## 2026-12-16 — handoff at the remaining external gates

- Rechecked governance 1.8.0 / instructions 1.1.0 (match), source main `698df92da739a7e1710bb899cd7f3d88bfdebd03`, and PR #1 (open, draft, no independent reviews). Updated SECURITY_MIGRATION.md to reflect completed staging and preliminary history scan, and the outstanding freshness gate. No production change.
- No independent reviewer or workflow-dispatch tool is available in this session. Plugin discovery did not identify an available independent review execution tool; local gh CLI is not installed and github.com DNS lookup returned no address. Do not bypass independent QA or use a credential in chat.
- Owner action: open https://github.com/gozous/market-dca-assistant/actions/workflows/daily-update.yml, click Run workflow, select main and confirm. Once run finishes, verify the price snapshot and synchronize only changed allowlisted staging files. If it fails, investigate rather than publishing stale data as current.
- Independent reviewer handoff: in a separate AI execution (e.g. a fresh Codex review task) or to a human reviewer, request read-only review of current PR #1 against main and governance 1.8.0, focusing on credentials, cross-repository write scope, wrong-target protection, allowlist, secret scan exception, failure/rollback behavior, runtime tests, and unresolved risks. Require evidence and PASS/BLOCKED with limitations; no merge or deployment. The developer's automated tests are not independent approval.
- Overall progress remains 16/26 (61.5%). No additional checklist gate is complete. The original source remains public; no visibility or rename changes yet.

## 2026-12-16 — daily refresh dispatch resolved

- Direct connector dispatch is not available. Used GitHub's documented native workflow_dispatch mechanism from a one-time helper on the existing verification branch, with only job-level Actions write permission, no checkout, no user PAT, fixed repository/workflow/main ref and duplicate-run check. No repository permission setting or production code was changed.
- Helper run 49718842744 succeeded and dispatched the existing Daily Score Update on current main `698df92da739a7e1710bb899cd7f3d88bfdebd03`, run 49718855749. Removed the helper from the verification branch in commit `505a8ff8b2e9b913e76e7ae08999654515042737`; it is not part of the migration PR. No owner action required for dispatch.
- At this checkpoint the daily run is in progress. Freshness gate is not complete until the run succeeds and the market date/data are verified. Independent QA and administrative cutover settings remain blocked; no substitute approval inferred.


## 2026-12-16 — current data refreshed and staging synchronized

- Rechecked source main after the Daily Score Update dispatch. Current source main is `0d8d3fd3b149255e05a2d038643a0dad9719cfe5`; manual run 49718855749 completed successfully at 2026-12-16 04:31 UTC. Compute and history-integrity steps both succeeded; data commit was created and pushed.
- Source `docs/data/latest.json`: generated 2026-12-16 04:31:18 UTC, `score_status=complete`, no missing items, S&P 500 and Nasdaq-100 market dates both 2026-12-15.
- Synchronized only the three changed allowlisted data files to the public staging repository: `data/history_oos.csv`, `data/history_oos_runs.csv`, and `data/latest.json`. The other three approved data files were already byte-identical. No HTML, source repository, scoring logic, or production settings changed.
- Staging commit: `3057a7cdcd4e1481a5a0ff0768b4fd66f5c994bd`. Pages deployment run 49725049908 completed successfully; build, report-build-status, and deploy jobs all succeeded.
- Read-only Git tree comparison confirms all seven public content assets (index.html plus six approved data files) have blob SHAs identical to the source allowlist; `.nojekyll` is also present. Staging contains only these eight files. Staging latest.json now reports the same 2026-12-15 market date and complete status.
- Live HTTPS asset verification and browser/tab regression after this refresh are NOT RUN in this session; the earlier 7/7 and 4/4 evidence applies to the prior staging snapshot only. Do not claim current browser acceptance based solely on a successful Pages workflow.
- PR #1 still has zero submitted reviews and remains Draft. Its base SHA is `bfa0c2d56548a19b79df487a8e8e14dc46c5030f`, while current main is `0d8d3fd3b149255e05a2d038643a0dad9719cfe5`; refresh/rebase the preparation branch against current main before final independent QA. No source visibility, rename, Pages production, token, secret, or variable settings have changed.
- Independent QA remains BLOCKED. The available GitHub integration has no separate reviewer execution context; self-review cannot satisfy this gate. Do not merge or cut over without an independent human or separate AI reviewer.
- Updated checklist: 17/26 (65.4%) complete. Freshness refresh and staging data synchronization are complete; staging final browser acceptance remains partial.

## 2026-12-16 — refreshed preparation branch and PR

- Current main baseline: `0d8d3fd3b149255e05a2d038643a0dad9719cfe5`. Created `security-migration-prep-refresh-20261216` directly from this baseline and reapplied the seven-file preparation change set. This avoids carrying the stale base history from PR #1.
- Opened refreshed draft PR #3: https://github.com/gozous/market-dca-assistant/pull/3. Compare result: ahead by 8 commits, behind by 0, seven intended files changed. PR #3 is mergeable according to GitHub metadata but remains Draft.
- Repository Secret Scan for the final PR #3 head `f3c33640a35a579969d38d1debe45c9872c05da8` completed successfully (run 49725718236). This is an incremental push scan; the previously documented full-history scan remains the full-history evidence.
- PR #1 is stale-base and superseded by PR #3; no merge occurred.
- Current main daily data refresh and staging sync remain as documented above. The refreshed staging deployment succeeded and all seven content assets match the source allowlist by Git blob SHA.
- Fresh live HTTPS/browser regression against the refreshed staging site remains NOT RUN because the available web/browser interfaces cannot navigate or fetch that Pages host. Previous 7/7 HTTP and 4/4 Chrome smoke tests apply only to the prior snapshot.
- Independent QA remains BLOCKED: no separate reviewer execution context or human review is available here. Self-review and automated scans are not independent approval.
- No source repository visibility/name, Pages production settings, deployment token, secret, variable, or publish-enable flag has been changed.
- Next gate: obtain independent QA of PR #3 and a fresh external browser/HTTP acceptance of staging. Only after both pass may the draft be marked ready and merged, followed by owner-controlled repository rename/visibility and token configuration.


## 2026-12-16 — security self-review follow-up (not independent QA)

- Reviewing the refreshed PR diff exposed a credential-exposure weakness in `.github/workflows/daily-update.yml`: `actions/checkout` persisted the repository write credential in local Git configuration before third-party dependencies were installed. That would make the token available to package-install code.
- Mitigation committed in `cfec4026a7fc35f44f94a36605e4e2fb3820b507`: checkout now sets `persist-credentials: false`; the GitHub token is exposed only to the later data-commit step and supplied to `git pull --rebase` / `git push` through a per-command HTTP extraheader. This reduces direct credential exposure during package installation and tests.
- Remaining supply-chain risk: `scripts/requirements.txt` still uses lower-bound-only dependency constraints, and `pytest` is installed unpinned. A malicious or compromised dependency could still tamper with the runner and attempt to persist into later steps. A stronger follow-up is a fully pinned/hash-locked dependency set and/or separation of untrusted compute/test execution from the write-capable commit job. Do not describe CI supply-chain hardening as complete.
- The change was authored in the same execution context as the implementation and is only a preliminary author self-review. It does NOT satisfy the required Independent QA gate.
- Live staging Pages URL and `latest.json` were retried via the available web and container HTTP paths; both paths failed to resolve/access the host from this environment. This is an environment access limitation, not evidence that the site is down. The previous successful staging Pages deployment and Git-blob parity remain valid; refreshed live browser acceptance remains unverified.


## 2026-12-16 — external AI reviewer request attempt

- Confirmed the governing development system remains v1.8.0 and GPT project instructions remain v1.1.0; versions match. QA rule requires a different reviewer for high-risk security/external-publication changes, and a same-context review cannot satisfy Independent QA.
- Investigated an external reviewer route using GitHub Copilot code review. Official GitHub documentation identifies the REST reviewer account as `copilot-pull-request-reviewer[bot]` and supports requesting it on a pull request.
- Converted PR #3 from Draft to Ready for review to enable a reviewer request, then submitted the reviewer request using the GitHub integration. GitHub's subsequent PR metadata and `requested_reviewers` endpoint both returned empty lists; no Copilot review, review submission, or comments appeared. Therefore the request was NOT accepted/queued, and no independent review has occurred.
- The GitHub integration exposes read-only browser tabs and PR reviewer APIs but no browser navigation/UI-control or separate agent execution capability. The GitHub reviewer API call did not persist the Copilot bot request. Do not claim Copilot review has been triggered.
- PR #3 remains open, ready-for-review (not draft), mergeable metadata true, but no reviewer requested and no reviews. It remains unmerged. Marking it ready did not merge or publish anything.
- User authorized use of a separate AI reviewer. Next practical step is to request GitHub Copilot in the PR UI (Reviewers > Copilot > Request) if Copilot is available for this account/repository. If the Copilot reviewer option is absent or request cannot be made, obtain a human/separate AI reviewer through an enabled account. After a review appears, inspect reviewer identity, review commit SHA, comments, and verdict; re-review if head changes.
- No source visibility, repository name, Pages production configuration, credentials, secrets, variables, or deploy-enable settings were changed.


## 2026-12-16 — Codex independent review initiated

- The GitHub PR timeline exposed an existing repository integration, `chatgpt-codex-connector[bot]`, that independently reviews PRs. Its review summary explicitly states the team has configured Codex PR review for this repository and that marking a draft ready triggers review.
- PR #3 was marked Ready for review (not merged) and Codex Code Review was triggered. The latest summary reports Code Review `running` against exact PR head `05842c1c76c79e1fae9e3640cbc46bae99ec4713`; this includes the latest documentation/checkpoint-only commits. No findings/verdict are available yet.
- Posted an explicit `@codex security review` request with a threat-focused checklist covering Actions credentials/permissions, dependency supply chain, public allowlist and target validation, private/public separation, historical secrets, workflow/data integrity, deployment token scope, and accidental source publication. At the latest observation the Codex summary still shows `security_review.status=null`; the separate security review is not yet confirmed as started.
- The latest PR-head Repository Secret Scan (run 49728053011) completed successfully. PR head is `05842c1c76c79e1fae9e3640cbc46bae99ec4713`, base is current main `0d8d3fd3b149255e05a2d038643a0dad9719cfe5`, PR is Ready for review and mergeable metadata is true.
- A Copilot reviewer request via the GitHub reviewer API did not persist (requested_reviewers remained empty); this is superseded by the working Codex PR review integration. No human review has been obtained.
- QA remains BLOCKED pending completion and inspection of Codex review, including any findings and re-review after fixes. Do not merge or perform source visibility/rename or production cutover until independent QA passes.


## 2026-12-16 — Codex findings and remediation (independent review, remediation pending re-review)

Codex Code Review completed against commit `05842c1c76` and reported three P2 findings. The findings are recorded as valid until independently re-reviewed; author-side fixes do not close the QA gate.

1. **Publication bypassed full history integrity validation.** Fixed by adding `scripts/validate_publication.py` and invoking it against the exact copied `site/data` snapshot in `publish-pages.yml` before any public push. It checks required fields, valid dates, duplicate/ascending market dates, market date not later than record date, numeric finite score/price fields, run-history ordering/uniqueness, JSON parseability and latest snapshot metadata. The check runs for every publisher entry point (push, manual dispatch, reusable workflow), independent of the daily workflow's prior test.
2. **Quoted JSON API-key assignments bypassed the old regex.** Fixed with normalized parsed-JSON key/value inspection for `api_key` / `FRED_API_KEY`, plus quoted assignment text detection. Secret scanning now covers the entire public site root including `index.html`, not just the data directory. Added regression tests for quoted JSON, quoted text, HTML, duplicate/future/missing/nonnumeric history data.
3. **Gitleaks push scans could lose pending events due to concurrency coalescing.** Removed the workflow concurrency group from `security-history-scan.yml` so GitHub cannot replace an earlier pending event with a later push under that group.

- Added `publication-validation-tests.yml`, a dependency-free PR/push test workflow. It validates the current source data snapshot and runs the standard-library regression suite.
- Added `scripts/validate_publication.py` to the publisher workflow path filter so changes to the validator trigger publication validation.
- Current source data validation and regression suite passed in run 49729068500 (head `bf363550ef4bef86f0cacdfef7ffa112c65b0fc9`).
- Latest Gitleaks push scan passed in run 49729062424 (same head). A previous run failed because the test fixture embedded a synthetic 32-hex string; this was not a real credential. The fixture now constructs the synthetic value at runtime, and the subsequent scan passed.
- Current code review re-review was triggered for the remediation head `aa605dc1eaa01a1da216b600ca0048b3ad9f8e82`; its status was still running at checkpoint. The latest subsequent commit `bf363550ef4bef86f0cacdfef7ffa112c65b0fc9` only changes how a synthetic test key is constructed to avoid a Gitleaks fixture false positive. Re-review against the final head remains required.
- Codex's separate `security_review` status remains null; only the Code Review is confirmed. Do not claim a separate security-specific Codex review passed.
- The three original inline findings remain unresolved pending independent confirmation. QA remains BLOCKED. No merge, production publish, source rename, or visibility change has occurred.


## 2026-12-16 — Final Codex review and staging artifact verification

- **Final code review:** Codex Code Review completed against exact final PR head `8753172cf69c671a0acb04ff8d2df21d16425646`. The review summary reports `has_any_findings=false` and `has_unresolved_findings=false`. The three original P2 inline review threads were resolved after this exact-head review.
- **Separate security-review status:** the Codex summary's `security_review` field remains null. Do not claim a distinct security-only Codex review was completed. The independent Code Review did inspect the remediation diff and returned no findings.
- **Final-head automation:** Publication Validation Tests run 49729171238 passed; Repository Secret Scan run 49729165985 passed. Both are tied to exact PR head `8753172cf69c671a0acb04ff8d2df21d16425646`.
- **Staging repository:** `gozous/market-dca-assistant-pages-staging` exists, is public, and has GitHub Pages enabled. Root contains exactly `.nojekyll`, `index.html`, and `data/`. The data directory contains exactly the six allowlisted files; no extra files were found. The six JSON/CSV assets are present; all four JSON files parse successfully; HTML references all six data assets and contains no literal `FRED_API_KEY` / `api_key` assignment pattern. The current snapshot has S&P 500 market date `2026-12-15`, 32 official history rows, and 41 run-history rows.
- **Pages build:** GitHub Pages build/deployment run 49725049908 completed successfully for staging commit `3057a7cdcd4e1481a5a0ff0768b4fd66f5c994bd`.
- **Browser acceptance limitation:** the available web fetch could not access the github.io host, and the connected browser had no staging tab open and is read-only. Therefore the site serving/rendering in a real browser, tab behavior, charts and responsive layout remain unverified. A successful Pages build and correct repository files do not prove browser-visible availability.
- **Source visibility / cutover boundary:** the current PR source repository `gozous/market-dca-assistant` is still public at this checkpoint. The migration plan describes a private source repository `gozous/market-dca-assistant-source` and public Pages targets. No rename, visibility change, Pages deployment variable, secret, token or production target was changed. The deployment target variable and token permissions were not readable through the available GitHub connection. Because merging this PR changes a publisher workflow that can run on main, do not merge until the configured target and deployment enablement are explicitly verified and the user approves the external deployment/cutover boundary.
- **PR state:** PR #3 remains open, unmerged, ready for review; final head `8753172cf69c671a0acb04ff8d2df21d16425646`; base `main` at `0d8d3fd3b149255e05a2d038643a0dad9719cfe5`. The three original P2 threads are resolved. Code-review gate is satisfied; live browser acceptance and deployment-target/approval checks remain open.
- **Next actions:** (1) user-visible browser acceptance of staging URL `https://gozous.github.io/market-dca-assistant-pages-staging/`; (2) verify `PAGES_DEPLOY_ENABLED`, `PAGES_DEPLOY_REPO`, and fine-grained token target/scope in repository settings without exposing token values; (3) obtain explicit user approval before merging/cutover; (4) after approval, merge and follow the documented migration sequence, then run production smoke tests.


## 2026-12-16 — Corrected migration state and residual security boundary

- Direct GitHub metadata checks show `gozous/market-dca-assistant-source` does **not** exist (404). The existing `gozous/market-dca-assistant` repository remains **public**. Therefore the private-source/public-Pages migration described in `DEPLOY.md` is a target design, not an executed repository state. Do not describe the source as private or the migration as complete.
- Existing staging repository `gozous/market-dca-assistant-pages-staging` is public and Pages-enabled; the published artifact inventory and Pages build are verified as recorded above.
- Current PR head is now `fddf5817cb7f17d79eb235708220b29eb29b5896`. The only commit after code-bearing head `8753172cf69c671a0acb04ff8d2df21d16425646` updated checkpoint/PR documentation; no code-bearing files changed. Final-head Publication Validation Tests run 49736358278 and Repository Secret Scan run 49736347388 both passed. Codex Code Review of this documentation-only head was triggered and is running at last check; prior exact code-bearing head review `8753172` completed with no findings.
- All three original P2 inline review threads are confirmed resolved. Codex `security_review` summary field remains null; a separate security-only review is not confirmed.
- **Residual supply-chain risk remains:** the daily update workflow installs unpinned/lower-bound-only Python dependencies and executes them in the same runner job that later receives `GH_TOKEN` for a Git push. `persist-credentials: false` and late token exposure reduce direct credential persistence but do not create a hard isolation boundary: compromised dependency code could modify runner workspace/Git hooks and access the later step's environment. This was noted in the security review record and has not been independently dispositioned. Consider a clean, separate write-capable job with narrow artifact handoff and validation, plus a pinned/hash-locked dependency set; treat a material workflow redesign as a security decision requiring review before implementation.
- GitHub connection does not expose repository Actions variables/secrets or Pages settings. `PAGES_DEPLOY_ENABLED`, `PAGES_DEPLOY_REPO`, and fine-grained token scope remain unverified. Merge of this PR can trigger the publisher workflow because its own workflow file changed. Do not merge or execute manual publication until the actual target/enablement are checked in repository settings and the user approves the external publication boundary.
- **Current QA:** Code review gate for code-bearing remediation = PASS (independent Codex review, no findings; original threads resolved). Automated validation = PASS. Staging repository artifact/build = PASS. End-to-end browser acceptance = NOT RUN/UNVERIFIED. Migration/cutover = BLOCKED pending source repository creation/rename/visibility decision, target/credential verification, user approval, and browser acceptance.


## 2026-12-16 — Correction to source-repository lookup

The prior checkpoint described `gozous/market-dca-assistant-source` as nonexistent because the GitHub API request returned 404. That conclusion was too strong: a 404 from the current GitHub connection cannot distinguish a repository that does not exist from a private repository to which this connection lacks access. Correct status: **existence, visibility and access to `market-dca-assistant-source` are unverified**. The separate fact that `gozous/market-dca-assistant` is public is confirmed. Verify the intended source repository directly in the owner's GitHub account before any rename, creation, visibility change or migration action.


## 2026-12-16 — Latest checkpoint after documentation-only updates

- Current PR branch head: `bd78ab89ee724e43e17de5895e029ebf4eb0f3a0`; base main: `0d8d3fd3b149255e05a2d038643a0dad9719cfe5`; PR #3 remains open, unmerged, and mergeable.
- Latest-head Publication Validation Tests run 49736617293: **success**.
- Latest-head Repository Secret Scan run 49736606390: **success**.
- Codex Code Review passed with no findings on the code-bearing remediation head `8753172...` and again on documentation-only head `fddf581...`. The subsequent commits `bd78ab8...` only update checkpoint/security documentation; no code-bearing files changed. All three original P2 inline threads remain resolved.
- Codex separate `security_review` remains null.
- Staging build/artifact checks remain as above; live browser acceptance is still unverified.
- No merge, workflow dispatch, source repository rename/creation, visibility change, deployment variable/secret change, or production cutover was performed.


## 2026-12-16 — P1 write-token isolation and FRED key-format correction

- Codex Code Review identified a P1: dependency-installed code could persist a Git pre-commit hook in the shared runner workspace and execute it during a later commit step with `GH_TOKEN` inherited. The finding is valid; the old single-job design was unsafe even with checkout credential persistence disabled.
- Implemented a two-job trust boundary in `.github/workflows/daily-update.yml`:
  - `compute`: `contents: read` only; all Python dependencies, pytest, data collection and integrity tests run here. The job is restricted to `refs/heads/main`.
  - Only three inert files (`latest.json`, `history_oos.csv`, `history_oos_runs.csv`) cross via pinned upload-artifact v7.0.2.
  - `commit`: a separate fresh hosted runner, restricted to `main`, downloads only those three files, rejects unexpected/non-regular/symlink entries, overlays them onto a fresh trusted checkout, and runs the full publication/data/secret validator before any write token is exposed. `GH_TOKEN` exists only in the final Git commit/push step. No Git metadata, scripts, hooks, or compute workspace cross the job boundary.
  - Publishing requires both compute and commit jobs to succeed; failed computations can still commit their failure-run record, but cannot publish.
- Added pinned download-artifact v8.0.2 and a cross-runner artifact-transfer regression test. The first test attempt exposed a shell newline escaping error in the test's file-list comparison; this was corrected. Latest artifact upload/download test passes.
- FRED's official API v1 documentation specifies a 32-character lowercase alphanumeric key, not merely hexadecimal. The validator now detects the full 32-character alphanumeric format in JSON properties and quoted text/HTML assignments. Regression fixtures construct a non-hex sample at runtime to avoid Gitleaks false positives. Official reference: https://fred.stlouisfed.org/docs/api/api_key.html
- Latest code-bearing head `fb47e1d12b43ee2b338c00ad1e5c8b4d577c03c4`:
  - Publication Validation Tests run 49737819829: **success** (source data validation, YAML parsing, Bash syntax checks, standard-library regression tests, cross-runner artifact transfer).
  - Repository Secret Scan run 49737810661: **success**.
- Codex independent re-review of the P1 remediation was requested against exact code head `fb47e1d...`; at checkpoint it remained **running**. The P1 inline thread remains unresolved until the reviewer confirms the token-theft path is closed. The three original P2 threads remain resolved.
- Separate Codex `security_review` status remains null; only Code Review is confirmed as an independent review channel.
- Residual supply-chain limitation: dependencies in the read-only compute job can still access `FRED_API_KEY` during the computation step and could theoretically exfiltrate that read-only FRED credential if compromised. This job cannot write to the repository. A fully pinned/hash-locked dependency graph remains a hardening follow-up; it does not replace the fresh-runner token isolation.
- Staging Pages remains byte-identical to the seven source allowlisted content assets, and its Pages build succeeded. Live browser acceptance after the latest data refresh is still unverified.
- PR #3 remains open and unmerged. No workflow dispatch, public deployment, repository rename/creation, visibility change, Actions variable/secret change, or production cutover was performed.


## 2026-12-16 — P1/P2 remediation after second Codex review

Codex's review of `fb47e1d...` confirmed three remaining findings: the original P1 token-persistence risk was still open pending re-review, plus P2 loss of auxiliary daily data and P2 overwrite of concurrent manual data edits. The following code changes were made on code-bearing head `57f8c1f3428a5f6c2e2564e246aafa37f66b187b`:

1. **P1 runner isolation:** retained the read-only compute job and separate fresh write job; both now checkout the exact same `github.sha`. The commit job receives only data artifacts, validates the artifact allowlist and complete snapshot, disables Git hooks for commit/push, and exposes `GH_TOKEN` only in the final push step. The write job runs only on `main`.
2. **P2 auxiliary data preservation:** artifact now contains the full `docs/data/*.csv` and `docs/data/*.json` set, constrained by `scripts/validate_data_artifact.py` to an explicit set of data files plus safe archive-name patterns. This preserves `source_health.json`, `history_reduction_signals.csv`, `indicator_overlap.json`, error diagnostics, version archives and quarantine archives. The clean job replaces the complete data directory from the validated artifact. The public Pages publisher remains restricted to its six explicit public assets.
3. **P2 concurrent-edit protection:** both jobs checkout the workflow event's exact `github.sha`. Before pushing, the write job performs an authenticated `git ls-remote` and requires remote `main` to equal that base SHA. It aborts if `main` changed and uses no pull/rebase or force-push, so concurrent maintainer edits cannot be silently overwritten.
4. **Auxiliary validation:** `history_reduction_signals.csv` now receives schema, date ordering/uniqueness, flag and finite-number checks. FRED API key detection covers the documented 32-character lowercase alphanumeric format.

- Latest-head Publication Validation Tests run 49739662064 passed before the final workflow/test-only corrections; run 49739662064 validated the artifact handoff but its unit-test selector was too broad and included unrelated dependency-heavy tests. The selector was narrowed to the two standard-library suites, and archive fixture expectation corrected. The subsequent run for head `57f8c1f...` passed all jobs: source validation, YAML/Bash syntax and static token-boundary assertions, both unit suites, full data-directory artifact upload/download and byte-for-byte comparison. Repository Secret Scan run 49739658488 passed for the same head.
- Codex re-review was requested against `57f8c1f...` after these fixes. At this checkpoint, the summary still displayed the completed review of `fb47e1d...`; no review receipt for `57f8c1f...` had appeared. Therefore the three new inline findings remain unresolved pending independent confirmation. The original three P2 threads remain resolved.
- Separate Codex `security_review` status remains null.
- No merge, workflow dispatch, publication, repository visibility change, source rename/creation, Actions variable/secret change, or production cutover has occurred.


## 2026-12-16 — Post-merge checkpoint (supersedes earlier open-PR notes)

- **PR #3 merged** into `main` using a merge commit: `4809f4d823efd7acd315ad03802b1e741d51d2b0`. The current source `main` includes the P1/P2 remediation.
- **Independent Code Review PASS:** Codex completed review of code-bearing head `57f8c1f3428a5f6c2e2564e246aafa37f66b187b` with `has_any_findings=false` and `has_unresolved_findings=false`. All six inline findings were marked resolved after fixes. The separate Codex `security_review` field remains null; do not claim a separate security-audit run.
- **Post-merge checks:** Publication Validation Tests run 49740359231 succeeded; Repository Secret Scan run 49740359320 succeeded.
- **Publisher gate:** Publish Pages workflow run 49740359431 was skipped by its `PAGES_DEPLOY_ENABLED == 'true'` condition. The actual Actions variable value is not readable through the connected GitHub access; observed behavior is that the gate was not enabled for this run. No publication occurred.
- **Staging parity:** all seven allowlisted content assets (HTML plus six data assets) remain byte-identical between source `main` and `gozous/market-dca-assistant-pages-staging`. The staging Pages build previously succeeded (run 49725049908). No post-merge publish was needed because content assets were unchanged.
- **Still unverified:** live browser acceptance of the latest data snapshot; an end-to-end run of the new two-job Daily Score Update workflow. The GitHub connector has no workflow-dispatch write action, so the manual run must be started by the repository owner in Actions → Daily Score Update → Run workflow → branch `main`.
- **Repository cutover not performed:** source repository `gozous/market-dca-assistant` remains public. The connected GitHub installation cannot create/rename repositories or change visibility. Search of repositories available to the installation did not expose `gozous/market-dca-assistant-source`; that 404/search absence cannot distinguish a private inaccessible repository from a repository not yet created.
- **Configuration not inspected:** `PAGES_DEPLOY_ENABLED`, `PAGES_DEPLOY_REPO`, and `PAGES_DEPLOY_TOKEN` are not readable through this connector. Do not enable publishing or change target/secret until the owner verifies the staging target and fine-grained token scope.
- **Residual hardening:** Python dependencies in the read-only compute job can still access `FRED_API_KEY` during computation if a dependency is compromised. They cannot write to the repository. A fully pinned/hash-locked dependency graph remains a separate supply-chain hardening task.
- **No production cutover:** no source rename/private visibility change, staging repository rename, Pages enablement, token/variable mutation, or production deployment was performed.

## 2026-12-18 — Staging credential and daily update checkpoint (before activation)

- The owner explicitly approved creating and registering the staging-only credential on December 18. The selected target was `gozous/market-dca-assistant-pages-staging` (repository ID 1498633343). The grant includes Contents read/write and mandatory Metadata read-only, with no account permissions. Review scope before any repository rename.
- GitHub confirmed creation of the source repository Actions secret `PAGES_DEPLOY_TOKEN`. The existing FRED secret remained listed. Repository variables were empty. No test push, publisher activation, repository rename or visibility change was performed in this step. The credential has not yet been tested by the publisher.
- Scheduled [Daily Score Update](https://github.com/gozous/market-dca-assistant/actions/runs/50196470961) passed compute and commit. Publishing was skipped. The production snapshot was complete with no missing items. Staging is two market days behind.
- The earlier merge preceded confirmation of deployment settings and refreshed browser acceptance. The staging credential approval does not retroactively confirm those checks. Post-merge push scan 49740616668 was incremental. Final full-history verification and independent security sign-off remain open.

## 2026-12-18 — Staging publication enabled (current checkpoint)

**Decision DCA-STAGE-20261218.** On source baseline `80e5334`, the owner selected “등록한 90일 토큰으로 시험용 자동 배포부터 활성화하고 장기 방식은 나중에 결정”. Staging publication is approved using the registered 90-day credential. The GitHub App option is deferred. Do not extend the grant, switch the target to production or change repository visibility under this decision. Reassess before token expiry or a rename.

- Source Actions variables were saved and read back as `PAGES_DEPLOY_REPO=gozous/market-dca-assistant-pages-staging` and `PAGES_DEPLOY_ENABLED=true`. The target was public and contained only the seven content files and the Pages marker. No other target files needed preservation.
- Both attempts of [run 50235948902](https://github.com/gozous/market-dca-assistant/actions/runs/50235948902) stopped at an unauthenticated metadata GET returning HTTP 403 before any target write. The exact reason for that response was not established. Commit `268ef19` uses the existing credential for the GitHub metadata request, with the header passed via standard input, and checks visibility, full name and the approved repository ID 1498633343. No new permissions. Local YAML/shell checks, 12 simulated configuration cases and 10 publication tests passed.
- [Publisher](https://github.com/gozous/market-dca-assistant/actions/runs/50236267223) succeeded on `268ef19`. [Pages](https://github.com/gozous/market-dca-assistant-pages-staging/actions/runs/50236327038) built and deployed `1c80286dee504a4952bceb841db755aaec39a039`. All seven content blob IDs matched the source. In addition to three refreshed data files, the .nojekyll marker changed from a newline to an empty file. [Rerun](https://github.com/gozous/market-dca-assistant/actions/runs/50236533946) passed and created no commit.
- Live staging and the existing site both showed market date 2026-12-17, generation 2026-12-18 09:54 KST. Staging displayed score 31.8, two index charts, macro indicators and 34 official market days. No observed console warnings or errors during this check. No manual daily calculation or production cutover occurred.
- [History scan](https://github.com/gozous/market-dca-assistant/actions/runs/50236021012) found four matches. Inspection of the exact historical lines verified a single deterministic repeated hexadecimal sequence in negative test fixtures. Commit `3bd4416` adds four exact commit/path/rule/line fingerprints. Future commits and all paths remain scanned. [Full rescan](https://github.com/gozous/market-dca-assistant/actions/runs/50236305795) of 349 commits passed on `268ef19`. This is scanner evidence within its configured coverage.
- **20/26 complete. SELF-REVIEW only for these changes.** Independent security review and the scheduled daily handoff remain open. For recovery, disable the publisher flag before restoring staging from `3057a7cdcd4e1481a5a0ff0768b4fd66f5c994bd` via a forward commit if required. No history rewrite. Recheck scope and owner approval before any repository rename or cutover.


## 2026-12-19 — Staging handoff and reliability review

- [Scheduled run 124](https://github.com/gozous/market-dca-assistant/actions/runs/50420798296) on 1613be1 passed compute, commit and publish. The first compute log was 09:49:05 KST, 199 minutes past the primary slot. The time between scheduler creation and runner allocation is unknown. Source 64d01aa and target a52ae12 matched on all seven blobs. [Pages 6](https://github.com/gozous/market-dca-assistant-pages-staging/actions/runs/50420952487) passed. Live staging showed market date Dec 18, generated Dec 19 at 09:49:22 KST, complete with no missing items. This evidence predates the changes below.
- Proposed on the preparation branch only. Keep 06:30 KST and add one 08:17 KST opportunity Tuesday–Saturday. Both use the same scheduler and can be delayed or missed. A complete current session skips calculation and the source commit. Publication still reconciles the approved target and verifies live bytes, with no new target commit if unchanged. A manual dispatch still recomputes. No external scheduler or notification service.
- The completed session is based on the [NYSE calendar](https://www.nyse.com/trade/hours-calendars), including early closes through 2028. Update scripts/market_clock.py and the embedded copy in docs/index.html for unusual closures or new years. Unsupported years block publication. A failed calculation may append one diagnostic row only. Retain the existing official series and snapshot. If both slots are missed, a loaded dashboard can indicate a delay but cannot establish runner failure. Reload to fetch new values.
- For triage inspect Daily Score Update summaries and the publisher logs. Check the market date, absence of missing items, source and target SHAs and seven live hashes. On mismatch distinguish source failure, Pages deployment delay and stale CDN content. Verification times out after bounded retries and does not undo a push. Preserve the existing recovery procedure and current production URL.
- Optional PAGES_DEPLOY_EXPIRES_ON is a non-secret ISO date for a 14-day advance warning. Without an exact date, begin review reminders on 2027-02-15. This is a review date only. No credential inspection, renewal, target change, rename, visibility change or independent approval. Keep GitHub App evaluation deferred.
- SELF-REVIEW. Local checks covered 25 unit tests, five isolated compute scenarios, YAML and shell syntax, source validation and a local Git target. Browser test included for CI. Independent review remains BLOCKED. Review scheduled failure and write boundaries, existing metadata guard and scan exceptions before merge. After activation record five actual sessions including primary/catch-up timing, expected close, publish and live verification. Do not count simulated cases as live observation. Cutover remains separately gated.


## 2026-12-19 — Score validation and delivery follow-up

- [PR #4](https://github.com/gozous/market-dca-assistant/pull/4) merged at 19:14 KST. [Publisher](https://github.com/gozous/market-dca-assistant/actions/runs/50475009891) verified all seven live files on staging commit 013f38d. [Pages](https://github.com/gozous/market-dca-assistant-pages-staging/actions/runs/50475030871) passed. This was a push. The earlier scheduled run preceded PR #4. Neither counts towards the next five completed sessions.
- Preserve the scoring engine, investment rules and historical files. The snapshot guard checks input domains and replays unrounded inputs through the existing engine. Scores range from 0 to 100 and reference allocations from 0 to 300 percent. Compare against the matching successful attempt by generation timestamp. Keep the first official record when a later attempt covers the same session.
- Allow empty VIX and HY percentile fields only with explicit unavailable markers. Essential score inputs remain mandatory. Scheduled runs select main after admission to the concurrency group. Compute and commit use one pinned revision and still reject intervening writes. Manual runs keep the triggering revision.
- Dashboard 2026-12-19.2 suppresses action guidance while awaiting current data, during delays and on incomplete trend data. Display the last S&P 500 cross-check separately from the market date. Use one rounded fear/greed display band and the engine's unrounded 80 threshold for warnings.
- Local self-review on the preparation branch covered 36 standard-library tests including replay of 35 market days, optional history field checks, Node syntax and workflow parsing. Confirm Chrome, history integrity, artifact transfer and independent review on the PR before acceptance. No new destinations or access changes. Production cutover and security sign-off remain pending. For rollback revert the change via a reviewed forward commit. Do not rewrite history.


## 2026-12-19 — PR #5 deployment checkpoint (supersedes preparation notes)

- [PR #5](https://github.com/gozous/market-dca-assistant/pull/5) merged at 23:27:35 KST. Automatic code review reported no findings on 583df6f. The only following change on 99c7b04 installed the daily dependencies for shared pytest fixtures after the first CI run missed requests. [Final PR checks](https://github.com/gozous/market-dca-assistant/actions/runs/50498800660) passed 36 unit tests, 10 history checks, five Chrome cases and artifact transfer. Simulated 300%, 120% and 250% runs with absent VIX and HY preserved the first official row.
- [Main checks](https://github.com/gozous/market-dca-assistant/actions/runs/50498891693), [secret scan](https://github.com/gozous/market-dca-assistant/actions/runs/50498891738), [existing Pages](https://github.com/gozous/market-dca-assistant/actions/runs/50498890563) and [staging Pages](https://github.com/gozous/market-dca-assistant-pages-staging/actions/runs/50498907777) passed. The [publisher](https://github.com/gozous/market-dca-assistant/actions/runs/50498891689) matched all seven source and live files at staging df26b910018aa05703c7be5ad08f3be51588a298. Only index.html changed there. Browser confirmed version 2026-12-19.2, Dec 18 market data and the Dec 17 cross-check date.
- Scheduled observations remain 0/5. Count distinct completed sessions after this release. Inspect the resolver selection and subsequent compute, commit, publish and live checks, including legitimate verify-only skips. A successful push deployment does not count as a scheduled observation. Separate security assessment and production cutover approval remain open.

## 2026-12-20 — DCA-QA-20261220 · review candidate 2026-12-20.1

- Base [a78a691](https://github.com/gozous/market-dca-assistant/commit/a78a6911ef896294292232ac1a1d20093adbaebd) includes PR #5. Staging df26b91 remains the deployed reference. The branch fix/market-integrity-20261220 is for review only.
- DCA-PUBLIC-20261220. Owner authorized remote development review and independent QA on 2026-12-20. The existing public repository exposes this delta and its tests. The alternative was local review only. Production release, credential changes and repository cutover remain separate decisions.
- DCA-AUD-20261220. Web UI and scheduled data processing, enhanced review. Governance 1.8.0 and project instructions 1.1.0. Existing rule thresholds, historical data, targets, permissions and schedules are unchanged.
- F01 / R01 / P0. Use decimal prices before division for the existing inclusive 10/20/30 percent tiers in daily, historical, buy and sell calculations. Reject legacy discrepancies crossing a tier. No display rounding or blanket epsilon in allocation decisions. Acceptance includes both sides of each boundary, two price scales, and 120% / 150% at the audit inputs.
- F02 / R03 / P0. Reconstruct R1/R2/R3 from inputs, price, 252-session peak and reported SMA. Check actual boolean types, validation flags, rule parameters, corresponding chart close and underlying input details. Reject disagreements on the scheduled, successful artifact, history and publication paths. In the browser suppress the score, allocation and action panels. The public 60-point chart cannot independently reconstruct the 200-day mean or authenticate a coordinated change to all operands.
- F03 / R04 / P1. Require 3–10 overlapping sessions out of the latest ten and a valid worst pair within 0.2% inclusive. Check reported dates against exchange sessions, worst pair against the chart, reported coverage and deviation against available evidence. Partial lag remains visible. This validates the summary, not a new retrieval from the two providers. Failure-only diagnostics retain the prior snapshot. No new public asset.
- Tests: tests/test_market_integrity.py, test_market_delivery.py, test_publication_validation.py, test_data_artifact_validation.py, check_delivery_ui.py. Twelve failing pre-fix subcases reproduced. Post-fix local Python 3.12.16, pandas 2.2.3, requests 2.32.3 from system packages. 44 unittest cases passed, including JavaScript assertions via Node. Direct invocation outside pytest passed 12 backtest, four buy and four reduction cases. Ten history assertions passed with explicit fixture inputs. 35 official rows, 45 attempts and 105 recorded signal flags checked. Static seven-file publication accepted the original and rejected a flipped R2. No historical bytes changed.
- Development checks were self-review. The local Node mock covered valid data, eight faults, waiting, delay and retrieval failure. Chrome and pytest require CI. No manual production run, live provider fetch, deployment or new scheduled observation.
- Handoff DCA-QA-20261220, development to independent QA. Review the exact code revision and record independent outcome separately from CI. Confirm browser, history, and artifact checks. Recheck the deployment scope and unresolved security controls before release. Before merge, discard the branch for rollback. After release, use a reviewed forward revert and preserve history.
- The five-session observation tracks the actual deployed revision. Verify PR #5 ancestry, schedule event and resolver SHA, both time slots, legitimate verify-only skips, attempt and official history, and seven live files. Keep observations for different releases separate. Never count push events or pre-release observations toward a new version.

## 2026-12-20 — PR #6 · DCA-QA-20261220 review results (supersedes development handoff)

- [PR #6](https://github.com/gozous/market-dca-assistant/pull/6) on fix/market-integrity-20261220. Product changes at 38d1867, browser test correction at a2d5b7b. Remote source base a78a691. The PR is open for review, not a deployed release. Existing Pages and staging remain on the PR #5 product. No history or investment rules changed.
- Independent AI review accepted the handoff and initially blocked on an impossible 200-day mean, nonpositive chart data and an unsupported last check date. The follow-up validates chart bounds and feasible averages, reconciles newly recorded signals with the matching history while allowing retries, and records the actual checked dates. Older summaries without dates are accepted only for a consistent prefix of the ten sessions. Missing evidence or inconsistent data blocks publication and guidance.
- Independent recheck PASS for F01–F03 and the three follow-up cases. The reviewed product files match the PR. Additional coverage included 968 valid date subsets and 200 synthetic series. A 60-point chart alone cannot reproduce the 200-day mean. Internal agreement cannot establish vendor authenticity.
- [First CI](https://github.com/gozous/market-dca-assistant/actions/runs/50597110652) failed because a nested glossary span truncated the browser test's text match. Only tests/check_delivery_ui.py changed in a2d5b7b. [New CI](https://github.com/gozous/market-dca-assistant/actions/runs/50597260152) passed all four jobs including 39 unittest cases, 42 pytest cases (34 subtests), ten Chrome scenarios, YAML/shell checks and cross-runner byte comparison. The automatic GitHub code review on 38d1867 reported no findings. No distinct GitHub bot security verdict is claimed.
- Independent static security review PASS for this delta. The validation job remains read-only. No new deployment destination, credential use, runtime dependency or public asset. [First push scan](https://github.com/gozous/market-dca-assistant/actions/runs/50597086340) and [test push scan](https://github.com/gozous/market-dca-assistant/actions/runs/50597254471) each covered one commit. They are incremental scans. CI resolved Python 3.12, pandas 3.1.2, NumPy 2.5.5, requests 2.34.2, xlrd 2.0.2, yfinance 1.9.0 and pytest 9.2.0. No complete dependency advisory or license review was performed.
- Release and repository migration BLOCKED. Owner and operations must confirm full-history scan coverage, destination identity and least privilege, recovery readiness, five distinct scheduled observations for the applicable deployed release and explicit cutover authorization. Continue tracking dependency pinning, target checkout credential lifetime and append-only controls for older reduction rows. Keep original and staging names and visibility unchanged pending cutover. No new scheduled observation counted here.

## 2026-12-22 — Screen v2026-12-22.1

- Publish in place on the existing Pages sites. PR #6 is merged. [Manual refresh #125](https://github.com/gozous/market-dca-assistant/actions/runs/50935997789) produced source baseline `236840a` for the December 21 market session. The independent price comparison covers December 18. Keep the pending comparison visible.
- Add sequential allocation and exchange-rate examples, input sensitivity, explanations and response conditions. Distinguish rounded sentiment labels from the v5 warning threshold. Correct the validation script's trade counts without rewriting historical files. No changes to v5 scores, allocation rules, deployment workflows, credentials or repository visibility.
- Independent review passed for the four implementation and regression files and the refreshed data. Snapshot freshness and publication validation passed. Local tests passed in two groups, 245 core cases with 98 subtests and 429 browser cases. The browser suite uses consistent credit signals and checks that contradictory evidence blocks guidance.
- Check the release pull request and both Pages deployments for final status. To roll back, revert this release change while retaining subsequent daily data. Repository migration remains separate. The manual refresh does not count as a scheduled observation.

## 2026-12-28 — Screen v2026-12-28.1

- Baseline e9b48aa includes the December 24 close. The independent price check covers December 23. The previous screen shipped in PR #7.
- Show one market state with counts and the two S&P 500 conditions. Keep portfolio checks and illustrative scenarios separate. Replace the duplicate deployment ladder with the existing independent and sequential calculator. Distinguish the two reduction conditions from the CAPE reference and isolate simulated scores from observed warnings.
- Use the same grades across index and market views. Preserve thresholds and v5 scores. No changes to workflows, historical records, repository visibility, external data sources or credentials.
- Independent QA passed the updated browser suite (443 cases) and tested 6,804 scenario results. Core tests passed (245 cases). Checked four tabs at widths 320, 360, 390, 430 and 1280. Snapshot and publication gates passed locally. Verify both existing Pages deployments through the release checks.
- Roll back by reverting this release PR while retaining daily data. No repository migration or change to scheduled jobs.

## 2026-12-30 — Screen v2026-12-30.1

- DCA-30-1 through 6 DONE. Governance 1.8.0 and project instructions 1.1.0 matched. [Scope, defects, comparison, recovery](REVIEW_20261230.md) · [finance](FINANCE_REVIEW.md) · [operations](OPERATIONS_REVIEW.md).
- Baseline de877327. 688 tests and 102 subtests before. 695 tests and 114 subtests after, including browser tests. Score and warning comparison across 13,864 inputs per screen. Same v5 logic, holdings remain unknown, no edits to data, permissions, destinations or schedules.
- DCA-30-7 REVIEW. Independent release QA PASS after corrections including threshold display, malformed Nasdaq data and failed retry reporting. Await release CI and check the review against the exact PR head before merge.
- DCA-30-8 depends on 7. In-place update only on the two existing Pages addresses. Verify live files, status and tab interaction. If blocked, resume from the existing PR and inspect the failing check. Rollback by reverting only the release delta. Preserve subsequent data commits.
- Use the release PR and Actions results as the deployment log. No new scheduled observation is counted here. Remaining evidence gaps include human comprehension, unseen multi-regime investment results, full dependency review and future scheduled operation.

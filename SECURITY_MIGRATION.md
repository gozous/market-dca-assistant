# Security Migration — Market DCA Assistant

**Decision:** User-approved on 2026-12-15  
**Account tier:** GitHub Free  
**Migration strategy:** private source repository + public allowlisted Pages repository

## 1. Why the repositories must be split

GitHub Free does not provide GitHub Pages publishing from a private repository. The current repository must not simply be made private, because that would stop the existing Pages site.

The approved target is:
- Private source: `gozous/market-dca-assistant-source`
- Temporary public staging: `gozous/market-dca-assistant-pages-staging`
- Final public Pages repository: `gozous/market-dca-assistant`
- Final public URL: `https://gozous.github.io/market-dca-assistant/`

The staging site is validated before the existing repository is privatized. This avoids taking down the current site before a working replacement exists.

## 2. Public deployment allowlist

Only these files are copied from the private source repository to the public Pages repository:

```text
index.html
.nojekyll
data/
  latest.json
  sell_rule_validation.json
  buy_signal_validation.json
  rule_recalibration.json
  history_oos.csv
  history_oos_runs.csv
```

The page currently fetches these six data files. Do not publish the rest of `docs/data` by copying the entire directory.

Do not publish:
- Python source, API code, score engine, backtest, scripts, tests
- source health diagnostics and legacy/archived CSV files
- workflow files, project notes, local configuration, or credentials
- `api/requirements.txt` or `scripts/requirements.txt`

The page's frontend HTML/JavaScript is necessarily public. Moving the repository to private does not hide JavaScript that is sent to visitors. Keeping the Python engine private is possible; hiding the browser-side logic would require moving that logic to an authenticated server-side service.

## 3. Repository owner actions and safe cutover

The connected GitHub integration cannot administer repository creation, visibility, rename, Pages settings, Actions secrets, or Actions variables. The owner must complete the GitHub UI steps. The assistant can populate and test the staging repository after it exists, if the connected GitHub installation has access to it.

### A. Create the public staging Pages repository first

Create a new repository:
- Name: `market-dca-assistant-pages-staging`
- Owner: `gozous`
- Visibility: **Public**
- Initialize with a README so that the `main` branch exists.

In the new repository, open **Settings → Pages**:
- Build and deployment: **Deploy from a branch**
- Branch: `main`
- Folder: `/(root)`
- Save.

The staging URL will be:
`https://gozous.github.io/market-dca-assistant-pages-staging/`

Do not rename or privatize the current source repository yet.

### B. Review and merge the preparation PR

The refreshed draft PR is:
`https://github.com/gozous/market-dca-assistant/pull/3`

Before merging, obtain the required independent QA review of the workflow changes. This is a security-sensitive deployment change; the implementation author's self-review is not an independent QA approval.

The PR adds a gate:
- `PAGES_DEPLOY_ENABLED` is unset/false by default.
- Until the owner explicitly sets it to `true`, publishing jobs are skipped.
- No deployment token is required while the gate is disabled.

After the independent review passes, mark the PR ready and merge it into the current repository's `main`. The existing site remains on its current Pages source.

### C. Scan the complete Git history for secrets

A preliminary full-history scan was already completed on the dedicated verification branch (run 49708286353, 256 reachable commits). One deterministic test fixture was verified by exact fingerprint and historical source, and the rescan with only that exception passed. After independent review and PR merge, open **Actions → Repository Secret Scan → Run workflow** to verify the operational scan on the final source baseline. The workflow also scans each pushed branch's new commit range and repeats a full-history scan every Monday at 04:17 UTC.

The workflow:
- scans the newly pushed commit range on every branch push
- supports manual full-history execution and a weekly full-history schedule (Monday 04:17 UTC)
- checks out all branch/tag history (`fetch-depth: 0`)
- uses Gitleaks Action v3.0.0 pinned to its verified full commit SHA and Gitleaks version 8.30.1
- on `workflow_dispatch` and `schedule`, Gitleaks' default Git scan uses `git log --full-history --all`, covering reachable history across fetched refs; push events use the action's commit-range scan
- invokes Gitleaks with secret redaction
- disables SARIF artifact upload and job summary to avoid publishing a report containing sensitive findings

If findings exist:
- identify the credential owner and whether it is still active
- revoke/rotate any active key immediately
- update the replacement only in the private source repository's Actions secrets
- assess whether the exposed value must be removed from Git history; rotation is mandatory for active credentials because making the repository private does not undo prior exposure

Do not treat a failed, skipped, or incomplete scan as a clean result.

### D. Populate and validate staging before cutover

The approved static assets have already been copied from the public source snapshot to the staging repository. Staging Pages build/deployment, HTTP integrity of all seven content assets, and four browser tab smoke tests passed. Before final cutover, refresh the source data, synchronize any changed allowlisted assets to staging, and repeat the required checks.

The staging site must pass:
- all page tabs and data-dependent sections render
- all six JSON/CSV requests return successfully
- current data timestamp and market date are plausible
- verify the existing Daily Score Update schedule is firing: the latest observed successful scheduled run was 2026-12-15 15:34 UTC, with S&P 500 data through 2026-12-14. Its timestamp does not match the declared 21:30 UTC cron; the reason is unconfirmed. As of 2026-12-16 KST the 2026-12-15 market close is not represented. Trigger Daily Score Update on main through the GitHub Actions UI and confirm fresh data before final cutover.
- the staging repository contains only `index.html`, `.nojekyll`, and the six approved data files
- no source code, workflows, tests, API, backtest, legacy data, or credentials are present

If staging fails, leave the existing source repository and website unchanged.

### E. Rename and privatize the current source repository

Only after the secret scan is complete and staging passes, in `https://github.com/gozous/market-dca-assistant/settings`:

1. Open **General**.
2. Under **Repository name**, rename `market-dca-assistant` to `market-dca-assistant-source`.
3. Under **Danger Zone → Change repository visibility**, change it to **Private**.
4. Confirm GitHub's prompts.

This preserves the source repository's commits and branches. Do not delete it or recreate it from a ZIP. GitHub Free automatically unpublishes Pages from a repository when it becomes private.

### F. Rename the validated staging repository to the final Pages name

1. Rename `market-dca-assistant-pages-staging` to `market-dca-assistant`.
2. Confirm Settings → Pages still points to `main` / `/(root)`.
3. The target URL should now be `https://gozous.github.io/market-dca-assistant/`.

This ordering means the replacement site is already built and tested before the old Pages source is made private. Some propagation delay after repository rename or Pages publication is still possible.

### G. Create a narrowly scoped deployment token

Create a Fine-grained personal access token:
- Resource owner: `gozous`
- Repository access: **Only select repositories**
- Selected repository: `market-dca-assistant`
- Repository permission: **Contents — Read and write**
- Leave Administration, Actions, Workflows, Secrets, and all unrelated permissions disabled.
- Set an expiry (90 days is a reasonable initial limit).

The token is used only to push the allowlisted static files to the public Pages repository. Never put it in a file, commit, URL, or chat message.

### H. Add source-repository Actions configuration

In the renamed private source repository:
**Settings → Secrets and variables → Actions**

Add repository secret:
- Name: `PAGES_DEPLOY_TOKEN`
- Value: the Fine-grained token created above.

Add repository variables:
- `PAGES_DEPLOY_REPO = gozous/market-dca-assistant`
- `PAGES_DEPLOY_ENABLED = true`

Keep the existing `FRED_API_KEY` secret in the private source repository. Do not copy it to the Pages repository.

### I. Run and verify automated publishing

1. Open **Actions → Publish GitHub Pages → Run workflow**.
2. Confirm the run succeeds and the final URL loads.
3. Run **Daily Score Update** manually once, then confirm its publish job succeeds.
4. Confirm a later push to `docs/index.html` or one of the six allowlisted data files triggers publishing.

The daily-update workflow calls the reusable Pages publishing workflow after a successful calculation and history-integrity test. Direct pushes to the relevant page/data files also trigger publishing.

## 4. Security controls and known limits

- The FRED API key remains only in private-source Actions secrets.
- The deployment token has write access to one public repository only.
- The publishing workflow copies a fixed allowlist, not the entire `docs/data` folder.
- Before checkout/push, the workflow rejects a target equal to `GITHUB_REPOSITORY` and verifies through GitHub's public repository API that the target is public. This prevents a misconfigured deployment from overwriting the source repository.
- The workflow parses JSON and checks required CSV columns before publishing.
- The target-safety shell guard passed syntax validation and isolated behavior tests: same-source, private-target, unapproved-target, and missing-token cases are rejected; a public staging target is accepted with a mocked public GitHub API response. Full Actions execution remains pending.
- The workflow scans deployment files for common token/private-key/FRED-key patterns. This is a useful guard, not a replacement for the full Git-history scan. It also rejects the source repository as a deployment target and fails unless the target is public.
- The current static page uses Google Fonts from `fonts.googleapis.com`; visitors' browsers make a third-party request to Google. Consider removing or self-hosting the fonts if minimizing third-party requests is a requirement.
- Existing `scripts/requirements.txt` uses lower-bound-only dependency versions and `daily-update.yml` installs `pytest` without a pin. The FRED key is scoped only to the compute step after installation, but malicious package code could persist into later Python execution. Pin/lock all direct and transitive CI dependencies (preferably with hashes) as a separate high-priority supply-chain hardening task; do not claim the migration alone resolves this risk.
- `api/main.py` currently allows all CORS origins. It is not deployed by GitHub Pages and must not be exposed as a live API without a separate authentication/CORS/rate-limit review.
- GitHub Free for personal accounts does not provide protected branches or repository rulesets for private repositories; the current `main` branch is also unprotected. After source privatization, GitHub cannot enforce required PR approvals/status checks on that private `main`. Independent QA must therefore be recorded and enforced as a separate manual process. If enforceable private-branch protections are required, GitHub Pro or a platform/plan that supports them is necessary. Keep the workflow minimal and token scope narrow.
- A public Pages site necessarily exposes its HTML, CSS, JavaScript, and the allowlisted data files.
- A repository privacy change does not revoke copies, screenshots, or forks made while the source repository was public. No forks were visible in the initial repository metadata check; that is not proof that no external copies exist.
- The six public data files and `index.html` were checked for common GitHub/AWS/OpenAI token, private-key, FRED-key assignment, and email patterns; no matches were found. This limited pattern check is not a substitute for the full historical scan.
- Preliminary reachable-history scan and exact-fingerprint rescan succeeded as described above; independent QA and operational scan on the final source baseline remain outstanding.
- The GitHub integration available in this session does not support repository creation/rename/visibility, Pages configuration, Actions secret management, or Actions variable management. Those owner actions cannot be performed or verified by the assistant in this session.

## 5. Rollback

If staging validation fails:
- Do not privatize/rename the current source repository.
- Keep the existing site and current repository untouched.
- Fix the staging files and repeat validation.

If the final site fails after cutover:
- Keep the private source repository.
- Correct the Pages repository or revert the last deployment commit.
- Do not make the source repository public again merely to restore Pages.


## 6. 2026-12-16 — refreshed staging follow-up

This section supersedes the earlier freshness and staging-data status above where they conflict.

- Daily Score Update manual run 49718855749 on current source main succeeded. The compute and history-integrity checks passed, and the updated data was committed to source main. The snapshot was generated at 2026-12-16 04:31:18 UTC; both S&P 500 and Nasdaq-100 market dates are 2026-12-15; `score_status=complete`; `missing_items=[]`.
- Only the three changed files in the approved public allowlist were synchronized to staging: `data/history_oos.csv`, `data/history_oos_runs.csv`, and `data/latest.json`. The other three approved data files were already identical.
- Staging Pages deployment run 49725049908 succeeded across build, report-build-status, and deploy jobs. The staging Git tree confirms all seven content assets (index.html and six approved data files) match the corresponding source Git blob SHAs; `.nojekyll` is present and no additional files are present.
- Staging latest.json reports the same 2026-12-15 market dates and complete status as source.
- This proves repository-level asset identity and successful Pages deployment, but not a fresh post-deployment browser/HTTP check. The earlier 7/7 HTTP asset and 4/4 Chrome checks were against the previous staging snapshot. Repeat live HTTPS and browser checks against the refreshed staging URL before cutover.
- PR #1 has no submitted independent reviews. The preparation branch base is behind source main (PR base SHA `bfa0c2d56548a19b79df487a8e8e14dc46c5030f`; current main `0d8d3fd3b149255e05a2d038643a0dad9719cfe5`). Refresh/rebase it and rerun applicable scans/checks before independent QA.
- The source repository remains public and unchanged in visibility/name; no final Pages rename, deployment token, Actions secret/variable, or production publishing configuration has been changed.


## 7. Refreshed preparation PR and current gate status

- The original draft PR #1 uses an obsolete base commit and is superseded by refreshed draft PR #3: https://github.com/gozous/market-dca-assistant/pull/3.
- PR #3 is based on current main `0d8d3fd3b149255e05a2d038643a0dad9719cfe5`, is ahead by eight commits with zero commits behind, and contains the same seven intended files.
- Push-triggered Repository Secret Scan for the final PR #3 head `f3c33640a35a579969d38d1debe45c9872c05da8` completed successfully (run 49725718236).
- The public staging deployment succeeded and its Git tree is byte-identical to the source allowlist. However, a fresh live HTTPS/browser regression after the 2026-12-16 data refresh could not be performed with the currently available browser/web access; do not mark that gate passed.
- No independent reviewer has approved PR #3. It remains draft. Do not merge or execute the cutover until independent QA and fresh staging runtime acceptance are obtained.
- No source repository visibility/name, production Pages configuration, token, secret, variable, or deployment enablement setting has been changed.


## 8. 2026-12-16 — credential handling review

- Preliminary author self-review found that the daily workflow originally used the default `actions/checkout` credential persistence while installing third-party Python packages. This would leave the repository write token in local Git configuration during package installation.
- Mitigation is now included in refreshed PR #3: `persist-credentials: false` on the source checkout; the GitHub token is exposed only in the later commit/push step and supplied to the two Git network commands using a temporary HTTP extraheader.
- This is a reduction in direct token exposure, not a complete isolation boundary. Python dependencies remain lower-bound-only in `scripts/requirements.txt`, and `pytest` is installed without a version/hash lock. Malicious package code could still tamper with the runner and persist into later steps. Pin and hash-lock the complete dependency graph, and consider moving the write-capable commit to a separate clean job after compute/test.
- This finding and mitigation were identified by the implementation context; they are not independent QA. The independent reviewer must specifically inspect the token flow and supply-chain exposure.
- A live staging URL and `latest.json` check was attempted using the available web and container HTTP paths but the host could not be resolved/accessed from this environment. This is not a site-down finding. Fresh browser acceptance remains open.


## 9. External AI review request attempt (2026-12-16)

- Official GitHub documentation supports requesting Copilot code review on a pull request through reviewer account `copilot-pull-request-reviewer[bot]`.
- PR #3 was moved from Draft to Ready for review, then the GitHub integration's reviewer-request action was called with that exact bot account. The normalized PR response and a subsequent direct read of `/pulls/3/requested_reviewers` both returned empty reviewer lists. No Copilot review or comments appeared. Treat the request as not accepted/queued.
- The available browser connector can only list/read open tabs; it cannot navigate to GitHub or click the Reviewers UI. No separate agent-execution tool is available in this environment.
- PR #3 is open and ready-for-review, but remains unreviewed and unmerged. The Independent QA gate remains BLOCKED. Do not infer that moving a PR to Ready for review means it passed QA.
- Next action requires a user with access to the GitHub PR UI to select Reviewers > Copilot > Request, if that option is available. Otherwise a human or separately enabled AI reviewer must be assigned. Verify the resulting reviewer identity and review commit SHA before relying on its findings.


## 10. Codex independent PR review initiated (2026-12-16)

- The repository's existing `chatgpt-codex-connector[bot]` posts a Codex Review Summary and explicitly reports that Codex PR review is configured for this repository.
- PR #3 was marked Ready for review. Codex Code Review is running against PR head `05842c1c76c79e1fae9e3640cbc46bae99ec4713`. At checkpoint time, no final findings/verdict were available.
- A separate `@codex security review` request was posted with an explicit threat checklist. The latest summary still reported `security_review.status=null`; do not claim that the security-specific review has started or passed until the summary changes and results are inspected.
- Latest PR-head Repository Secret Scan run 49728053011 completed successfully.
- PR #3 is Ready for review and mergeable metadata is true, but not merged. Independent QA remains BLOCKED until Codex review completes, findings are resolved or dispositioned, and the exact reviewed head is verified. No source visibility or production cutover actions have occurred.


## 11. Codex P2 findings and remediation status (2026-12-16)

Codex Code Review of commit `05842c1c76` completed with three P2 findings. Author-side remediations are implemented, but the findings remain open pending independent re-review:

- **Exact publication snapshot integrity:** `scripts/validate_publication.py` now validates the exact copied `site/data` snapshot before every publishing path. Checks include required/nonempty values, valid and ordered dates, duplicate market days, future market dates, finite numeric score/price fields, run history uniqueness/order, JSON validity and latest metadata. It is invoked after allowlisted copy and before public push.
- **Quoted JSON API-key detection:** recursively inspect parsed JSON property names and values (normalized `api_key` / `FRED_API_KEY`) and scan quoted assignment text. Scan the entire public site root, including HTML. Regression tests cover JSON, text and HTML examples.
- **Incremental secret scan event retention:** removed concurrency grouping from the Gitleaks workflow to prevent GitHub from replacing earlier pending runs with newer pushes.
- Added a dependency-free pull-request validation workflow that checks the current source snapshot and executes regression tests. Added validator path to publisher trigger filters.
- Validation run 49729068500 passed against head `bf363550ef4bef86f0cacdfef7ffa112c65b0fc9`; Gitleaks run 49729062424 also passed. A previous Gitleaks failure was a false positive from a synthetic test key written contiguously in test source; the fixture was changed to construct the value at runtime, and the latest scan passed.
- Codex Code Review re-review was running against `aa605dc1eaa01a1da216b600ca0048b3ad9f8e82` at last check. The final head adds only a test-fixture construction change; re-review of the exact final head is still required.
- Codex security-specific review status remains null. The code-review findings are independent evidence, but do not imply a separate security-review run.
- Do not resolve inline findings, mark QA PASS, merge or cut over until Codex has reviewed the final head and all findings are confirmed addressed. Fresh staging live browser acceptance also remains open.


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

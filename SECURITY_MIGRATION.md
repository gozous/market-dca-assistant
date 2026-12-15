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

Then tell the assistant the repository has been created. The assistant will copy only the seven allowlisted site files from the current source and validate the staging URL. Do not privatize or rename the current repository yet.

### B. Validate staging before cutover

The staging site must pass:
- all page tabs and data-dependent sections render
- all six JSON/CSV requests return successfully
- current data timestamp and market date are plausible
- the staging repository contains only `index.html`, `.nojekyll`, and the six approved data files
- no source code, workflows, tests, API, backtest, legacy data, or credentials are present

If staging fails, leave the existing source repository and existing website unchanged.

### C. Rename and privatize the current source repository

Only after staging passes, in `https://github.com/gozous/market-dca-assistant/settings`:

1. Open **General**.
2. Under **Repository name**, rename `market-dca-assistant` to `market-dca-assistant-source`.
3. Under **Danger Zone → Change repository visibility**, change it to **Private**.
4. Confirm GitHub's prompts.

This preserves the source repository's commits and branches. Do not delete it or recreate it from a ZIP. GitHub Free automatically unpublishes Pages from a repository when it becomes private.

### D. Rename the validated staging repository to the final Pages name

1. Rename `market-dca-assistant-pages-staging` to `market-dca-assistant`.
2. Confirm Settings → Pages still points to `main` / `/(root)`.
3. The target URL should now be `https://gozous.github.io/market-dca-assistant/`.

This ordering means the replacement site is already built and tested before the old Pages source is made private. Some propagation delay after repository rename or Pages publication is still possible.

### E. Create a narrowly scoped deployment token

Create a Fine-grained personal access token:
- Resource owner: `gozous`
- Repository access: **Only select repositories**
- Selected repository: `market-dca-assistant`
- Repository permission: **Contents — Read and write**
- Leave Administration, Actions, Workflows, Secrets, and all unrelated permissions disabled.
- Set an expiry (90 days is a reasonable initial limit).

The token is used only to push the allowlisted static files to the public Pages repository. Never put it in a file, commit, URL, or chat message.

### F. Add source-repository Actions configuration

In the renamed private source repository:
**Settings → Secrets and variables → Actions**

Add:

Repository secret:
- Name: `PAGES_DEPLOY_TOKEN`
- Value: the Fine-grained token created above.

Repository variable:
- Name: `PAGES_DEPLOY_REPO`
- Value: `gozous/market-dca-assistant`

Keep the existing `FRED_API_KEY` secret in the private source repository. Do not copy it to the Pages repository.

### G. Merge and enable automated publishing

After A–F are complete:

1. Open the `security-migration-prep` branch or draft PR in the renamed private source repository.
2. Review and merge it into `main`.
3. Open **Actions → Publish GitHub Pages → Run workflow**.
4. Confirm the run succeeds and the final URL loads.
5. Run **Daily Score Update** manually once, then confirm its publish job succeeds.
6. Confirm a later push to `docs/index.html` or one of the six allowlisted data files triggers publishing.

The daily-update workflow calls the reusable Pages publishing workflow after a successful calculation and history-integrity test. Direct pushes to the relevant page/data files also trigger publishing.

## 4. Security controls and known limits

- The FRED API key remains only in private-source Actions secrets.
- The deployment token has write access to one public repository only.
- The publishing workflow copies a fixed allowlist, not the entire `docs/data` folder.
- The workflow parses JSON and checks required CSV columns before publishing.
- The workflow scans deployment files for common token/private-key/FRED-key patterns. This is a useful guard, not a complete secret scanner.
- The current static page uses Google Fonts from `fonts.googleapis.com`; visitors' browsers make a third-party request to Google. Consider removing or self-hosting the fonts if minimizing third-party requests is a requirement.
- `api/main.py` currently allows all CORS origins. It is not deployed by GitHub Pages and must not be exposed as a live API without a separate authentication/CORS/rate-limit review.
- GitHub Free has limited branch protection and deployment-environment controls for private repositories. Keep the workflow minimal and token scope narrow.
- A public Pages site necessarily exposes its HTML, CSS, JavaScript, and the allowlisted data files.
- A repository privacy change does not revoke copies, screenshots, or forks made while the source repository was public. No forks were visible in the initial repository metadata check; that is not proof that no external copies exist.
- No API-key value was found in the current files inspected. Full historical Git-object secret scanning remains outstanding and should be run after the source repository is private, before treating the source history as fully audited.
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

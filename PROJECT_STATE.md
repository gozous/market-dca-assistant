# PROJECT_STATE — Market DCA Assistant

**Updated:** 2026-12-16  
**Status:** Execution policy proposal in review; security migration remains unmerged  
**Current source main:** `0d8d3fd3b149255e05a2d038643a0dad9719cfe5`

## Project purpose

Personal market DCA decision-support dashboard with daily market-data updates, score calculation, validation and historical analysis. This checkpoint records engineering/operations status; it does not provide investment recommendations.

## Confirmed operational baseline

- Daily Score Update run `49718855749` completed successfully on 2026-12-16 UTC.
- Source `docs/data/latest.json`: generated `2026-12-16T04:31:18.869649+00:00`; S&P 500 market date `2026-12-15`; `score_status=complete`.
- The run was dispatched against the previously verified `main` commit `698df92da739a7e1710bb899cd7f3d88bfdebd03`; the resulting current source main is `0d8d3fd3b149255e05a2d038643a0dad9719cfe5`.
- Staging repository `gozous/market-dca-assistant-pages-staging` still has market date `2026-12-14` (generated `2026-12-15T15:35:09.802288+00:00`). It has not yet been synchronized to the newer source snapshot.
- Security migration PR #1 is open and Draft; no independent review has been recorded. It remains separate from this policy change and must not be merged or treated as approved by this PR.
- The main branch did not contain a `PROJECT_STATE.md` at this checkpoint; this file establishes the product-level continuity record.

## Current change

- Branch: `docs/ai-execution-policy-2026-12-16`
- Proposed artifact: `AI_EXECUTION_POLICY.md`
- Scope: agent tool discovery, safe fallback execution, limited main-branch exceptions, Daily Score Update dispatch and verification, temporary runner controls, mutation tests, Independent QA gates and reporting.
- No runtime code, score thresholds, scoring logic, market data, workflow, secret, repository setting, visibility or deployment configuration is changed by this policy branch.

## Governance dependency

- Governance repository: `gozous/ai-development-governance`
- Current governance main at authoring: version `1.8.0`; proposed common execution protocol release `1.9.0` is on a separate review branch.
- GPT project instructions remain `1.1.0`; the instruction file itself is not changed by this work.
- The product policy should be reviewed against governance `1.9.0` before approval/merge.

## Next actions

1. Independently review the governance protocol change and the product policy.
2. Resolve review findings; do not describe self-review as Independent QA.
3. Merge the governance change before treating version 1.9.0 as current.
4. Review security migration PR #1 independently, refresh/rebase it against current main if required, and complete its own security and deployment gates.
5. Only after those gates, synchronize the approved staging allowlist and verify data freshness, asset integrity and browser behavior.
6. Obtain explicit Major approval before repository visibility/name, Pages access, credentials, cross-repository publishing or production cutover changes.

## Review handoff

- Product policy PR: [#2](https://github.com/gozous/market-dca-assistant/pull/2), open Draft.
- Common governance PR: [#5](https://github.com/gozous/ai-development-governance/pull/5), open Draft; proposed governance version 1.9.0.
- Both PRs passed structural/self-consistency checks. No runtime test suite was run because changes are documentation-only. Independent QA has not been performed; both remain Draft.
- Existing security migration PR #1 is a separate open Draft and has no recorded independent reviews. It is not included in PR #2.

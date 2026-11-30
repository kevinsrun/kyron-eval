# Canonical repository and protected deployment

The canonical branch is `main`; GitHub's default branch now points to it. Canonical local worktree: `kyron-eval-main`. Production dashboard: **https://kyron-eval.vercel.app**. Vercel Authentication protects all deployment URLs, including production. Sign in with the owning Vercel account before the interview; reviewers need explicitly granted Vercel access. No public authentication exception was created.

## Branch audit and consolidation

All feature branches form one linear history. Creating `main` from `7da0d57` included every compatible implementation without artificial merge commits, cherry-picks, conflicts or dropped branch commits.

| Checkpoint | SHA | Included implementation |
|---|---|---|
| `codex/kyron-eval` | `78b7b84` | Original workbench, EHR abstraction, mock/FHIR and text-agent mode |
| `codex/openemr-integration` | `40b8130` | Actual isolated OpenEMR APIs, capability boundaries and readback |
| `feature/guava-voice-integration` | `0f1714f` | Guava SDK simulation/service integration; historical unsafe implementation retained in history |
| `codex/review-pr1-voice-safety` | `1b2f0d5` | Consent/identity, idempotency, truthful escalation and evidence fixes |
| `codex/live-voice-demo` | `20fd724` | Genuine WebRTC, triage routing, CARE-Bench evaluation and saved evidence |
| `codex/receptionist-p0` | `79e4d2b` | Name/DOB plus additional-factor verification, appointment display/calendar |
| `codex/booking-email` | `99c319c` | Latest dashboard, guarded PSTN booking, independent readback and email evidence |
| `codex/postdeadline-booking-recovery` | `7da0d57` | Free-text screening request, natural confirmation recovery and actual booking 97 |

`codex/live-voice-demo` was missing from GitHub because its branch ref had no upstream and did not exist remotely. Its commits were already present inside later pushed descendants. Its original checkpoint, along with the other missing checkpoints, is now pushed and tracking the corresponding origin branch. The previous GitHub default was the older OpenEMR checkpoint. Original PR #1 was not merged as-is.

All 427 previously tracked artifacts at the recovery tip remain byte-identical. The frozen ZIP retains SHA-256 `31e585866ea046c71d61473a56d29f4ba1aaebcd930b771878a0d41799f355ea`. The original voice worktree still contains its sole uncommitted `uv.lock`, preserved unchanged, with a private patch backup. That different resolution includes untested websockets 17.4; main retains the existing frozen, tested 15.0.1 dependency instead of silently upgrading it. The pre-existing missing/prunable temporary worktree metadata was not removed. Full audit: `artifacts/consolidation-20261130/repository-audit.json`.

## Deployment boundary

This is the existing Python/Jinja app, with a deployment adapter rather than a new application. `app.py` exports `create_hosted_app`. A strict staging script copies application source, frozen dependencies and selected scanned JSON only. The hosted archive contains 87 genuine prior runs, four byte-exact human labels, scorer outputs, operational audits, synthetic triage replays and redacted booking proof. It excludes private raw calls, environment files, tokens, local EHR configuration, Docker files and dataset source clinical context. The metadata-only CARE comparisons keep actual labels, failures and provenance; Sen2Med context remains withheld.

Archived inspection is immutable. Deterministic A/B evaluations execute now against request-scoped mock fixtures, return complete traces and results, and can be downloaded. They do not append shared serverless history. External EHR/FHIR probes, live model/voice calls, notifications and annotation writes are blocked online. Optional local modes remain in the source and their original worktrees. No local EHR is publicly proxied.

Target: `kevinsruns-projects/kyron-eval`, project `prj_szCamB9HyleieApPN4e8TBQtyveA`, Python 3.12 / FastAPI, production in iad1. Account plan: active Hobby. Authentication: all deployments. No paid database, infrastructure, model invocation, plan change or custom domain was provisioned. Hobby quotas and short log retention remain limits.

## Verification

- Initial date-sensitive baseline: 249 passed, 33 failed, 11 skipped. The failures were fixed November 24 appointment fixtures becoming past-dated. A test-only fixed clock restores reproducibility; production expiry/clock checks remain unchanged.
- Complete available regression suite after consolidation: **299 passed, 11 skipped**, with one existing Starlette/httpx deprecation warning. The skips are explicit real local OpenEMR integration tests; Docker and that environment are stopped. Historical successful real EHR tests are preserved, not relabeled as current verification.
- Ruff lint and formatting pass.
- Production build and archive SHA gate pass. The first Mac build hook incorrectly imported Linux binary dependencies; it now uses standard-library-only bundle validation, with runtime/schema behavior checked separately.
- Playwright: **5/5 local staging tests and 5/5 protected production tests pass**. Coverage includes scenario/trace/tool/state inspection, actual online mock execution/download, benchmark comparison, archived appointment/voice evidence, calibration and external-integration rejection.
- Protected production smoke checks return 200 for Overview, run inspection, Triage Evaluation, Appointments, run/benchmark/calibration APIs and architecture. Archive API reports 87 runs, zero artifact errors, and 609 development label comparisons.
- Anonymous production access is rejected by Vercel authentication. Owner-authenticated verification used CLI 68 and an origin-scoped private session cookie; no token or cookie was committed. The older CLI 59 access path did not work. No Trusted Sources permission expansion or protection disabling was needed.
- Local ports 8000, 8003, 8006, 9310, 9325 and 9326 were all closed during the production browser tests; Docker daemon was stopped. The dashboard therefore does not depend on local services.
- Browser checks at 1440×900 show no horizontal overflow and no page exceptions. Recent deployment-scoped error/fatal log query returned no groups. No paid log drain was added.

The first verified production deployment is `dpl_5XyQjMoiNbgDPXRU2GCbqv77rBjE`, sourced from application commit `1f6b7e80c2f3519afcb92662b6f96bff1f15e9b3`. The final evidence/documentation commit is redeployed to the same stable production URL. The hosted `/api/hosted/manifest` identifies the exact deployed commit, and Vercel deployment metadata records its `githubCommitSha`.

## Reproduce deployment

From `kyron-eval-main`, run `uv sync --frozen`, `uv run pytest`, `npm ci`, and the Playwright suite. Produce a fresh staging directory with `uv run python scripts/prepare_vercel.py /tmp/kyron-vercel-stage-UNIQUE`. Link that directory explicitly to `kyron-eval` in `kevinsruns-projects`, verify with `vercel project inspect`, and use CLI 68.0.0 to deploy that directory to production. Do not deploy the complete workstation checkout. The source deployment reruns the hash gate on Vercel/Linux. A prebuilt upload stalled before creating a deployment record and was stopped; source deployment completed successfully.

For production Playwright, obtain an owner-authenticated session through `vercel curl` with `x-vercel-set-bypass-cookie`, keep the origin-scoped browser storage state private, then run with `KYRON_E2E_URL=https://kyron-eval.vercel.app` and `KYRON_E2E_STORAGE_STATE` pointing to that ignored/private file. Do not put secrets in URLs, commands, Git or test reports. `playwright.config.js` supports that private state file and the tests scope any optional OIDC header to the intended origin.

## Interview and optional local modes

The actual architecture defense, three-minute sequence, model/triage limitations and exact optional startup commands are in [hosted-interview.md](hosted-interview.md). The same guide is available at `/architecture` online. No new live call or booking was performed during deployment. Historical synthetic appointment times are in the past and both approved slots were consumed; a new local booking demo requires fresh approved inventory. Original clinical policies remain unreviewed and no clinical certification is asserted.

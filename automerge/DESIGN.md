# The proof-automerge writer: design (disabled; not in force)

- **Base:** main `e5329eb2213e293d71142e0241fc2e0d67fc7835`.
- **Code:** `scripts/automerge_writer.py`, with `automerge/enable.json` and `.github/workflows/automerge-writer.yml`.
- **State:** nothing is enabled. `enable.json` has `enabled: false` and an allowance of 0. The workflow's only trigger is a manual dispatch, its send job is `if: false`, and its permissions are read-only.

## a. Scope

The writer may act on one kind of pull request only. It must:
- target `main`, be open and not a draft, and come from someone other than a maintainer;
- add exactly one file, either `QPCP/Proofs/S<N>.lean` (a proof) or `QPCP/Refutations/S<N>.lean` (a refutation). The checker stores refutations in `QPCP/Refutations/` (`scripts/check.py`), so that is the second directory;
- concern an `S` step whose statement exists at the captured main, whose status is positively `open`, and which is neither retired nor disputed.

This scope is the model's `PATH` and `refuse` rules, reused unchanged (`scripts/automerge_model.py`). The writer never acts on:
- statements, lemma steps or definitions;
- workflows, scripts, tests or dependencies;
- policy or the registry;
- a maintainer's pull request;
- any other file.

## b. Eligibility inputs and how each is bound

Every input below comes from the decision model's closed snapshot. The model returns `wait` for anything missing, partial, stale, ambiguous or contradictory, and the writer sends only on `would-merge`.

| Input | Bound by |
|---|---|
| Repository | Numeric id, checked against `step-issues.json`'s `repository_id`. |
| Pull request | Number plus lifecycle generation (`opened:`/`reopened:` event). Never a branch name. |
| Step | Its id from the file path. The issue comes from the reviewed `step-issues.json` at M, never from a title. |
| Head and files | Head sha H, which must be the last commit listed. The added file's blob comes from Git trees at M and at the tested merge [M, H]. |
| Verified base | The captured main M. The evidence's base must equal M, and its merge parents must be exactly [M, H]. |
| Checker run | `.github/workflows/check.yml` at main's blob, with run id and attempt. Every required job must succeed **in that attempt** (`route`, `pull request`, every `attack-tests` leg, `check`). |
| ACCEPTED artifact | A `contribution-verdict` artifact from that run: artifact id, digest, verdict `ACCEPTED`, path, blob, H and M. **No producer exists today** (`check.yml` uploads only `statement-preview`), so this input is always missing. Adding the producer is a separate checker change. |
| Reviews and holds | All reviews, read twice. Changes requested, or a `disputed` / `needs-maintainer` label, means manual. |
| Claims | The full replay (`triage.compute`), with a watermark, observation time and expiry. The step is unheld, or held by the author. |
| Closing issues | Exactly the step's issue. A closing keyword in a commit message means manual. |

## c. The base guarantee

The merge API's `sha` parameter is documented as the "SHA that pull request head must match": it guards only the head. Strict up-to-date checking is not an equality test against the base that was verified. Main can advance to a proper ancestor of H and still pass.

**Mechanism: GitHub's merge queue.**
- The writer's only mutation is `enqueuePullRequest` with `expectedHeadOid = H`.
- The queue builds the group commit G from the current tip B and H, and runs the required `check` on G (`merge_group`).
- With the queue required, nothing else can update main.
- `check.yml`'s `group` job already refuses a group whose base is not main's tip, or whose parents are not exactly [B, H] for that one pull request.

The guarantee is therefore that the commit landing on main is the one the required checker tested, on the base it was actually tested against.

**Evidence today: the queue is not on.** The ruleset `protect-main` has no merge-queue rule, and `strict_required_status_checks_policy` is false. Immediately before every send, the writer reads the ruleset and requires all of:
- a merge-queue rule;
- method `MERGE`;
- group size 1 and 1;
- build concurrency 1;
- `check` required;
- no bypass actors.

If any is missing, there is no send. Being enqueued is not a merge. The receipt is:
- the observed merge commit;
- its parents [B, H] and its tree;
- the successful `merge_group` run on that commit, with every job in one attempt.

## d. Permissions and where code runs

- **Every job** checks out main with `persist-credentials: false` and runs only main's scripts. No contributed file is checked out, built or imported. Contributed Lean is compiled only by `check.yml`'s sandboxed jobs, which hold a read-only token.
- **`plan` (read-only):** contents, pull-requests, issues and actions read. It builds the snapshot and the decision.
- **`send` (intended; read-only and `if: false` in this package):**
  - contents write, for the ledger ref only; the protect-main ruleset still forbids direct writes to main;
  - pull-requests write, to enqueue;
  - actions write, to dispatch the follow-ups.

  The default workflow token is read-only, and it cannot approve reviews.

## e. After a merge

GitHub documents that events triggered by `GITHUB_TOKEN` "will not create a new workflow run", except `workflow_dispatch` and `repository_dispatch`. Whether a merge-queue merge starts `push` workflows is not documented; it goes to the rehearsal.

The writer therefore owes three dispatches for each merge:
- `verify-main.yml`;
- `status.yml`;
- `triage.yml` with `pr` and `event=merged`.

A follow-up is confirmed only by reads:
- a `verify-main` run whose head sha **equals** the merge commit, with every job successful;
- `records/<merge>.json` on `site-data`;
- a `status` run that completed after the record;
- triage's merged handling for that pull request.

A dispatch acknowledgement, or a green run on another commit, is not confirmation. If main moved before `verify-main` ran, the exact receipt is missing. Missing, failed or still-owed follow-ups block every further send until the maintainer records an assessment.

## f. Stop and budget

- **The enable decision** is `automerge/enable.json` on main:
  - an `authorization` id (never reused);
  - an `allowance`;
  - `enabled`.

  It is read at main's tip immediately before the reservation and again immediately before the send.
- **The ledger** is the persistent record:
  - it lives on the ref `refs/heads/automerge-ledger`;
  - it is updated only by fast-forward, which acts as a compare-and-swap: the new commit's parent is the version that was read;
  - it records each authorization's charges and the retired authorizations.
- **The allowance:**
  - a charge is taken at reservation and is never refunded;
  - the remaining allowance is the authorization's allowance minus its charges, so closing or failing does not refill it.
- **Retirement:** an authorization is retired the first time it is seen disabled or replaced, and a retired id is never honoured again. A new enable never revives a reservation made under an old one.
- **One at a time:** at most one operation is open, from reservation through follow-ups. A second worker loses the compare-and-swap.
- **Stop:**
  1. set `enabled: false`;
  2. the next run dequeues any entry the writer enqueued and records it;
  3. if an entry was already merging, its merge and follow-ups are still recorded and owed.

  Disabling the workflow is not taken as proof that nothing remains in flight.

## g. Lost or uncertain responses

- A timeout, a connection error, a 5xx response or an unparsable reply leaves the operation `unresolved`. It is never retried.
- Each later run only reconciles, by reads: is the pull request in the queue, merged, or neither?
- While any operation is unresolved, nothing else is sent.
- A pull request seen merged after being recorded as not merged is an incident, and stops the writer.

## h. Reuse

**Reused unchanged:**
- `automerge_model.decide`, `loads_strict` and the closed snapshot schema;
- the shadow's complete, twice-read listings and its request budget;
- `step_issues.py` as the issue authority;
- `triage.compute` for claims.

**Not reused:** `automerge.py`. It has no write path and describes the old rules; it stays a report.

**Findings from the earlier writer design that still apply:**
- that strict mode is not a base compare-and-swap (answered here by the queue);
- that a blocked result must prove the request was attempted;
- per-mutation stops;
- pinned destinations and credentials in any rehearsal;
- append-only evidence;
- the timestamp-resolution limit on close and reopen;
- the indefinite hold an unresolved operation causes, which is accepted here and needs a manual reconciliation path.

**No longer needed:** the clock-bucket quota and the historical-base inference, because the allowance is cumulative and the base guarantee comes from the queue.

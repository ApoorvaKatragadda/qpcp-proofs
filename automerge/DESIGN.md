# The proof-automerge writer: design (disabled; not in force)

- **Base:** main `e5329eb2213e293d71142e0241fc2e0d67fc7835`.
- **Code:** `scripts/automerge_writer.py`, with `automerge/enable.json` and `.github/workflows/automerge-writer.yml`.
- **State:** nothing is enabled. `enable.json` has `enabled: false` and an allowance of 0. `automerge/canary.json` does not exist. The workflow's only trigger is a manual dispatch, its send job is `if: false`, and its permissions are read-only.

## a. Scope

Only one kind of pull request qualifies. It must:
- target `main`, be open and not a draft, and come from someone other than a maintainer;
- add exactly one file, either `QPCP/Proofs/S<N>.lean` (a proof) or `QPCP/Refutations/S<N>.lean` (a refutation). The checker stores refutations in `QPCP/Refutations/` (`scripts/check.py`), so that is the second directory;
- concern an `S` step whose statement exists at the captured main, whose status is positively `open`, and which is neither retired nor disputed.

This is the model's `PATH` and `refuse` rules, unchanged (`scripts/automerge_model.py`). Statements, lemma steps, definitions, workflows, scripts, tests, dependencies, policy, the registry, maintainers' pull requests and any other file are refused.

## b. Eligibility inputs and how each is bound

Every input below comes from the decision model's closed snapshot. The model returns `wait` for anything missing, partial, stale, ambiguous or contradictory, and the writer sends only on `would-merge`.

| Input | Bound by |
|---|---|
| Repository | Numeric id, checked against `step-issues.json`'s `repository_id`. |
| Pull request | Number plus lifecycle generation (`opened:`/`reopened:` event). Never a branch name. |
| Step | Its id from the file path. The issue comes from the reviewed `step-issues.json` at M, never from a title. |
| Head and files | Head sha H, which must be the last commit listed. The added file's blob comes from Git trees at M and at the tested merge [M, H]. |
| Verified base | The captured main M. The evidence's base must equal M, and its merge parents must be exactly [M, H]. |
| Checker run | `.github/workflows/check.yml` at main's blob, with run id and attempt. The expected jobs come from that file's own final gate, for the route an outside author's contribution takes. `route`, `pull request` and `check` must succeed in that attempt. Jobs of other routes (`research record`, every `attack-tests` leg) are not required: they may be absent or skipped, but never anything else. `merge group` does nothing on a pull request, and `route` needs it, so it may be absent there; if listed, it must have succeeded. A job the file does not define fails. |
| ACCEPTED artifact | A `contribution-verdict` artifact from that run, judged from its downloaded bytes: the digest is a complete `sha256:` of 64 hex digits and equals the hash of the bytes; the archive holds exactly the verdict file; the verdict names `ACCEPTED`, the repository id, pull request, lifecycle generation, path, blob, H, M, run and attempt. **No producer exists today** (`check.yml` uploads only `statement-preview`), so this input is always missing. Adding the producer is a separate checker change. |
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

These are judged for **`main`**, the pull request's actual base, and not for a ruleset's name. The writer is main-only:
- the protection view is bound to the snapshot: its repository id must equal the snapshot's, and the pull request's base ref must be `main`;
- a default branch other than `main` is refused explicitly. The live reader does not follow another default branch: `main_tip()` and the effective-rules read both name `main`;
- every ruleset is listed completely (all pages, including rulesets inherited from the organization), with each one read in full;
- a ruleset counts only if it is active, targets branches, its include patterns cover `refs/heads/main` and its exclude patterns do not; a condition the reader does not understand stops the send;
- `check` must be bound to the GitHub Actions app as its source, so another app cannot report it;
- the effective rules of `main` are listed as a cross-check. For each ruleset and rule type (merge queue, required checks), the safety-relevant parameters are normalized in both views and compared: the queue's method, group sizes and build concurrency, and each required check's context with its source integration. A missing parameter in either view, a rule present in one view only, or any disagreement stops the send.

A ruleset that excludes main, or one that targets tags, gives no guarantee.

If any requirement is missing, there is no send. Being enqueued is not a merge. The receipt is:
- the observed merge commit;
- its parents [B, H] and its tree;
- the successful `merge_group` run of `check.yml` on that commit, in one attempt, under the same rule as above, except that `merge group` is required and must have succeeded (it is the job that checks the group's base and parents).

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

The writer therefore owes three follow-ups for each merge, delivered automatically or dispatched:
- `verify-main.yml`;
- `status.yml`;
- `triage.yml` with `pr` and `event=merged`.

Before dispatching, the writer looks for **automatic delivery** of each follow-up:
- a completed, successful run that is this merge's (below) is recorded as delivered, with its run id, and is not dispatched;
- such a run still in progress is awaited;
- such a run that failed holds for a manual assessment;
- only work with no such run gets a new intent and a dispatch.

A run is this merge's only if it is in the same repository, of the follow-up's workflow file, with that file's blob at the merge commit, and started by one of that file's own automatic triggers. For `verify-main` (`push`, `schedule`) its head must be the merge commit. For `status` (`schedule`, `push`, `issues`, `pull_request_target`, `release`, and `workflow_run` after `verify-main`) it must have started after the verification record. For `triage` (`pull_request_target`) it must list this pull request and have started at or after the merge. The run listing's live shape is not confirmed; in particular, the listing does not say which `pull_request_target` action started a run. A dispatched run must be a `workflow_dispatch` run on the merge commit with exactly the intended inputs.

A follow-up is confirmed only by reads:
- a `verify-main` run whose head sha **equals** the merge commit, with every job successful;
- `records/<merge>.json` on `site-data`;
- a `status` run that completed after the record;
- triage's merged handling for that pull request.

A dispatch acknowledgement, or a green run on another commit, is not confirmation. If main moved before `verify-main` ran, the exact receipt is missing. Missing, failed or still-owed follow-ups block every further send until the maintainer records an assessment.

**Dispatch discipline.**
- Before each dispatch, the writer records a pending intent for that workflow (a fresh nonce, the time, the inputs) in the ledger. If that write fails, nothing is dispatched.
- The dispatch response's run id is recorded as durable evidence, and the next run validates that run against the repository, the workflow and its version, the event, the head and the inputs. A run that does not match holds for a manual assessment.
- A run is never adopted by workflow, time and head alone. If the response is lost (an uncertain dispatch, or a lost write after it), the intent stays pending and the writer holds for a **manual receipt** bound to it: the intent's nonce, the run id, who, when and the SHA-256 of the evidence. The named run is then validated like a returned one. A nonce kept only in the ledger is not sent to GitHub, so it cannot identify a run by itself. A pending intent is never dispatched a second time.
- **A merged operation with a follow-up still pending** has two supported exits. The intent-level one is the manual receipt above. Otherwise an assessment attached to the operation is consumed, never ignored: `incident-recorded` moves it to `incident`, a held state that keeps the follow-ups and their duties; `merged-accepted` closes it only with an explicit `handoff` listing exactly the follow-ups still owed. `no-effect` is refused for a merged operation. Closing an incident that has a merge commit needs the same handoff. After a handoff, every later send waits until reads confirm the handed-off publication for that exact merge commit.
- The order is fixed: `verify-main` first; `status` only once the verification record of that merge commit exists; then `triage`.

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
- **A cumulative ceiling** of ten charges across every authorization ever recorded in this ledger, the canary's included. After the canary's one charge, at most nine more remain. A new id cannot refill it.
- **One at a time:** one open operation, from reservation through follow-ups. A second worker loses the compare-and-swap.
- **Ledger discipline:**
  - every write is a single-parent transition carrying a unique transition id;
  - a conflict is never rebased or overwritten;
  - a write whose reply is lost is settled by reading the ledger back and looking for that transition id;
  - the maintainer initializes the ledger once; a missing or deleted ledger is a fault, never an empty allowance;
  - the ref is written by the writer's identity only, and separately protected against deletion and non-fast-forward updates.
- **Stop:** two levers, used together.
  1. The **stop latch**, written by the maintainer straight into the ledger, outside the queue and without waiting for a merge to main. Its levels allow exactly these action classes (`STOP_ACTIONS` in the code):

     | Level | Reads | Ledger writes | Reserve | Enqueue | Dequeue own entry | Dispatch follow-ups |
     |---|---|---|---|---|---|---|
     | none | yes | yes | yes | yes | yes | yes |
     | `no-new` | yes | yes | no | no | yes | yes |
     | `all` | yes | yes | no | no | yes | no (publication stays owed) |

     Ledger writes are transitions that record observations, receipts, assessments and retirements, and the durable intent of an allowed action. `all` is therefore not "no mutation of any kind": it still dequeues the writer's own entry and writes the ledger. How the latch itself is written, and how that write is protected, is not designed yet.
  2. `enabled: false` in `enable.json`, which retires the authorization.

  The next run then dequeues any entry the writer enqueued. A pending dequeue intent is recorded first, and an uncertain dequeue is never repeated. An entry that was already merging is still recorded, and its follow-ups stay owed. Disabling the workflow is not taken as proof that nothing remains in flight, so send-capable runs are also cancelled and their state read back.

## g. Lost or uncertain responses

- **The reservation's identity.** A reservation records everything the decision rested on: repository id, pull request, lifecycle generation, head, base, kind, step, path and blob, the run, attempt and workflow blob, the verdict artifact's id and digest, the authorization, and hashes of the enable decision and of the protection view. The reread just before the send must give exactly the same identity. A difference, even one where the new lifecycle is internally consistent, records `not-sent`; a new lifecycle needs a new decision.
- **The send intent.** The worker that reserved an operation owns it. Before the send, the owner records `sending`; if that write fails, nothing is sent. While an operation is `reserved` or `sending`, its owner may still act, so any other run stops, writes nothing about it, and asks for a manual assessment. Reconciliation therefore never races the send.
- **Uncertain replies.** A timeout, a connection error, a 5xx response or an unparsable reply leaves the operation `unresolved`. It is never retried.
- **Only positive observations resolve.** An unresolved or enqueued operation moves on only when it is seen queued, or seen merged with a valid receipt. Seeing it neither queued nor merged settles nothing, because the request may still take effect later. The operation stays unresolved and the writer stops for a manual assessment.
- **No resend.** A pull request that was sent once under an authorization is never sent again under it, whether in this operation or a fresh one.
- **Manual assessment.** An assessment is bound to the operation's id and to the state it assessed, with who, when, an outcome and a hash of its evidence. It usually makes the operation terminal; a bare `true` is refused. Before an assessment of an operation with no recorded merge is accepted, the pull request is read, and a merge found there is recorded. On an operation with a merge commit, an assessment never drops publication (section e): `incident-recorded` on a merged operation holds it as an incident, and closing needs the explicit handoff.
- **Late effects.** Every operation assessed as having had no effect is re-read on every run, with no cutoff by age or count. Seeing it queued or merged later is an incident, and stops the writer.

## h. Reuse

**Reused unchanged:**
- `automerge_model.decide`, `loads_strict` and the closed snapshot schema;
- the shadow's complete, twice-read listings and its request budget;
- `step_issues.py` as the issue authority;
- `triage.compute` for claims.

`automerge.py` is not reused: it has no write path and describes the old rules.

**Findings from the earlier writer design that still apply:**
- that strict mode is not a base compare-and-swap (answered here by the queue);
- that a blocked result must prove the request was attempted;
- per-mutation stops;
- pinned destinations and credentials in any rehearsal;
- append-only evidence;
- the timestamp-resolution limit on close and reopen;
- the indefinite hold an unresolved operation causes, which is accepted here and needs a manual reconciliation path.

**No longer needed:** the clock-bucket quota and the historical-base inference, because the allowance is cumulative and the base guarantee comes from the queue.

## i. The first canary

The first live use is one attended canary, not a window. It is bound to one fixed tuple:
- repository id, pull request number and lifecycle generation;
- head H and base M;
- the one added path and its blob;
- the authorization id, a deadline, and a single charge (allowance one).

Before it starts, the merge queue is empty. The maintainer attends a bounded window, ending at the deadline. Any change to a bound value (a new head, a moved base, a new lifecycle, a changed rule or decision) cancels the canary; the inputs are captured again under a new decision. The dequeue path and the stop latch are exercised in rehearsal before the canary is allowed.

The canary may use inputs the writer cannot yet collect itself. The maintainer captures them by hand and binds each one by hash:
- the issue mapping, the step's standing, the lifecycle event history, reviews and holds, closing links, and the claims replay;
- the trees, the blob, and the workflow and checker versions;
- the pull request's run evidence and the verifier's result;
- the stop state and the authorization, and the final fresh observations.

These form a separate evidence type, `maintainer-captured-canary`. It never enters through the artifact interface: there is no made-up artifact id, no fixture marked as real, and no hand-typed ACCEPTED verdict posing as an artifact.

**As implemented (tests only; nothing reads it live).**
- **Route selection.** Only `automerge/canary.json` on main selects the canary route (schema `qpcp-automerge-canary/1`). It names the tuple (repository id, pull request, generation, head H, base M, path, blob), the authorization, a deadline, and the SHA-256 of the capture. It is absent as shipped. The enable decision must name the same authorization with allowance 1. The only candidate is the named pull request.
- **The capture.** The writer reads the capture's bytes through its own method, never through `verdict()`, and requires their SHA-256 to be the bound one. The capture holds the tuple, who and when, the captured closed snapshot, and the verifier's result for exactly that tuple and run. The snapshot's evidence is marked producer `maintainer-captured-canary` and not synthetic. The decision model runs unchanged on the snapshot. The outcome must be `eligible`, and its only activation reason may be that the evidence is not from the trusted producer.
- **Fresh reads.** Main's tip must be M. The pull request must be open, not a draft, into main, with head H and the same generation, and without a project hold (a hold label or a review requesting changes). The protection of section c applies, and the deadline must not have passed.
- **The reservation and the final reread** bind all of this, the hashes of `canary.json` and of the capture included. The final reread also compares `canary.json` itself.
- **While queued.** Every run re-assesses the canary and compares its identity. A passed deadline, a moved base, a new head or lifecycle, a project hold, or a changed or removed `canary.json` dequeues it, with a durable intent first.
- **The receipt.** A canary merge whose first parent is not M is not a canary receipt; it is an incident.
- **The general route** keeps the queue's rule, where the group is rebuilt on the current tip B. It is unchanged and deferred.
- **Not done.** The server's trusted group gate (`check.yml`'s `group` job) does not know the tuple or the deadline. Between two writer runs, the queue could still merge after a change. Afterwards the writer can see only some changes: another first parent, a merge time after the deadline, another lifecycle, or a hold still labelled. Any of these makes the merge an incident, not a receipt. A change that came and went between two runs is not seen. A server-side tuple gate is open.

## j. Settled design questions

1. **Scope.** Proofs and refutations of S steps only. Lemma statements stay out. Rehearse both kinds.
2. **Queue settings.** The settings in section c are right for testing. Requiring the queue also changes how hand merges work, so switching it on in production is a separate maintainer decision, with recovery written down. There is no silent bypass.
3. **Evidence.** The pull request's run shows it is ready to enqueue, and the group run shows the integration that was actually tested. Both are needed.
4. **Inputs the live adapter cannot produce yet.** Holding on them is correct. A separate read-only collector will produce them later. For the canary only, a bounded manual capture (section i) is allowed.
5. **The ledger.** A Git ref is enough, under the discipline in section f.
6. **Permissions.** The minimum is found with the intended credential in a disposable repository. Contents write is not limited to one branch, so a dedicated writer identity is preferred.
7. **Follow-ups.**
   - A verification of a later main is not a receipt for this merge.
   - Other merges wait until the receipts are complete.
   - Each receipt binds the run, attempt, target, record, feed and triage.
   - Automatic delivery is checked first; only what is still owed is dispatched, each with a durable intent. A returned run id is validated; a lost response holds for a bound manual receipt (section e).
8. **Stop.** An immediate stop that does not go through the queue: the latch, cancelling send-capable runs, dequeue, and reading back. Stopping new enqueues is distinct from the cleanup and publication still allowed afterwards.
9. **Incidents.** An incident may hold the writer indefinitely. A written, unchangeable manual assessment is enough to record it. Resuming needs an assessment bound to that operation, never a bare flag.
10. **Residual risk.** The gap between the last read and the send cannot be closed. A lifecycle change still invalidates the decision, an unclear lifecycle holds, and a later hand merge is an incident. A second send after one negative read is not acceptable.
11. **Allowance.** The canary is one pull request, one head, one attempt, allowance one. Any later window also has the cumulative ceiling of section f across every authorization. It is unrelated to any other lane's allowance.

## k. Decision record

- **The canary:** allowance one. It names a single pull request with its head, base, lifecycle, path and blob; it is attempted once, before a fixed deadline. The exact values go in the later start card; this policy does not choose them.
- **The ceiling:** ten charges in total, the canary included, across every authorization ever recorded in this ledger. After the canary, at most nine more remain. This is the reviewed limit for the initial rollout. It is unrelated to any other lane's allowance. Charges spent in a disposable rehearsal repository do not count here, and authorize nothing here.
- **Charges:** a reservation spends a charge whatever its outcome (not sent, refused, uncertain). There is no refund. The ledger is never deleted, and ids are never rotated, to refill it.
- **Scope:** one added proof or refutation of an `S` step, from outside authors only. Anything else (a statement, a definition, a workflow, policy, any other file) is out.
- **Activation:** opening, reviewing or merging this disabled code activates nothing. A successful canary does not open a later window.
- **A later window** needs its own decision: exact code and base, permissions, stop and evidence. It comes after the canary's merge and publication duties are accounted for.
- **Stops and uncertainty:** the owner of each stop level and the actions it allows are those of section f. Uncertainty stays held until its bound assessment.

## l. Still open

- No trusted verdict producer and no live snapshot, claims or lifecycle collector exist. The general route therefore always holds.
- The canary is implemented against the fake gateway only. The live adapter does not read `canary.json`, the capture or a fresh pull request, and holds instead. The server-side tuple and deadline gate is not implemented (section i).
- The canary's step standing, claims, reviews beyond the labels and changes-requested state, and closing links come only from the maintainer's capture. The deadline bounds them, but they are not re-read live.
- The live shapes of run listings, dispatch responses and skipped matrix jobs are not confirmed. In particular, whether a run's dispatch inputs can be read back is not established.
- Live ruleset and effective-rules reads have not been tried.
- How the stop latch is written, and how that write is protected, is not designed.
- The rehearsal (`REHEARSAL.md`) is a template; none of it has run.

**Landing order.**
1. This disabled code and its tests, run by the read-only CI.
2. Review of the evidence boundaries.
3. Review of the ledger, the gateway, the stop and the receipts, together with a disposable command package.
4. A deliberate change to the production rules, with the writer still off.
5. A precise start card for the canary.


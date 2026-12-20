# What only GitHub can show: a proposed rehearsal in two parts (NOT RUN)

The local tests (`tests/test_automerge_writer.py`) run against a fake GitHub. The questions below are about permissions and server behaviour, so only a real repository can answer them. Nothing here has been run. Each part needs the owner's separate authorization, and part B starts only after part A's evidence has been reviewed.

- **Part A, a capability probe.** Platform behaviour only, using plain API calls. No writer code runs.
- **Part B, an end-to-end rehearsal.** The disabled writer, switched on in the disposable repository only, through its whole lifecycle.

## Common to both parts

- **Destination.** One new public, disposable repository owned by the project's organization, written below as `D`. No separate organization is needed. A merge queue needs an organization-owned repository, and without GitHub Enterprise Cloud it must be public. Its numeric id is recorded once as `D_ID` and checked before every mutation. Every row's mutation goes to `D` and nowhere else.
- **API.** REST calls send `X-GitHub-Api-Version: 2026-03-10`. That version is pinned because its workflow-dispatch response returns the `workflow_run_id`. GraphQL goes to `https://api.github.com/graphql`. Redirects are refused, and the API host is pinned.
- **Credentials.** One per actor and purpose, as in part A's start card, each limited to `D`. Git runs with an empty configuration, an empty hooks path, and every effective push destination printed and rejected unless it is `D`. No token value is ever captured.
- **Ruleset on `D`'s default branch.** Merge queue with method merge commit, group size 1 and 1, and build concurrency 1; `check` required from GitHub Actions; no bypass actors. A second ruleset protects `refs/heads/automerge-ledger` against deletion and non-fast-forward updates.
- **A second account,** for contributor pull requests from a fork.
- **Evidence.** It goes to a new absolute directory `$EV`, append-only, with `$EV/A<n>/` or `$EV/B<n>/` for each row. Each row's `manifest.json` binds `D_ID`, the script and workflow hashes, a nonce, the inputs, the timestamps, the raw requests and responses, and the state observed before and after.
- **Each row's mutations are the ones its row lists, and no more.** A negative row is run as its own separate attempt, never folded into another row. Merge, enqueue and dispatch requests are never retried to obtain cleaner evidence.
- **Stops.** Each row stops at its first unexpected effect, and also when its preconditions cannot be observed. After a stop, nothing else in that part runs until the owner has reviewed it.

## Part A: capability probe, as a start-card template (platform only, no writer)

This is a template. **Every field marked `[BLANK …]` is deliberately empty** and must be filled, then reviewed, before anything here may run. Filling it in authorizes nothing by itself. No writer code runs in part A.

### A-0. The start card (to be filled)

**Destination identity**
- Owner and repository: `[BLANK: owner/repository]`
- Numeric repository id `D_ID`: `[BLANK]`; full name (in the project's organization): `[BLANK]`; visibility: public; default branch: `[BLANK]`
- Refs the commands may touch (an allowlist; any other ref is refused by the command itself): `[BLANK]`
- Workflow ids and their file blobs: `[BLANK]`
- Ruleset ids, with the SHA-256 of each full ruleset read before the first row: `[BLANK]`
- Fixture pull requests, with node id, number, head sha and base: `[BLANK]`
- Setup commit, and the SHA-256 of every script and workflow the card runs: `[BLANK]`
- Before each action, the command re-reads the numeric id and refuses if it differs or the request is redirected. Creating and setting up `D` is a separately authorized activity.

**Credentials, by actor and purpose** (metadata only; token values are never recorded)

| Actor | Purpose | Token type | Account, app or installation | Repository restriction | Exact permissions |
|---|---|---|---|---|---|
| Setup administrator | creating `D`, rulesets, fixtures | `[BLANK]` | `[BLANK]` | `[BLANK]` | `[BLANK]` |
| Contributor | fork pull requests | `[BLANK]` | `[BLANK]` | `[BLANK]` | `[BLANK]` |
| Tested writer identity | the calls under test | `[BLANK]` | `[BLANK]` | `[BLANK]` | `[BLANK]` |

Each row uses the credential meant for that behaviour; a setup token is not evidence about a job token. The permission matrix for A1 and A12 is fixed here in advance: `[BLANK]`. A refusal is recorded; it never justifies a broader credential on the spot.

**Commands and toy workflows**
- The exact command for each row (request body, GraphQL input, exit and error handling, ref-update flags, dispatch inputs): `[BLANK: one block per row]`
- The trusted toy checker, and how a run is held and released on purpose: `[BLANK]`
- Timing: a row starts its mutation only after it has observed the state it needs (for example a group held in the queue). There are no fixed sleeps.
- The commands themselves enforce the destination and the ref allowlist; printing a reminder is not enough.

**Numerical limits**
- Overall deadline: `[BLANK]`; deadline for each row: `[BLANK]`
- Mutation count for each row, setup, commits, ref creation, queue operations and cleanup included: `[BLANK]` (row counts below are the minimum the row needs)
- Read and poll budget for each row, and retries allowed for reads: `[BLANK]`. Mutations are never retried.
- Operator: `[BLANK]`. Cancel, dequeue and disable commands: `[BLANK]`. What may remain owed after a stop: `[BLANK]`. Evidence that `D` is quiescent: `[BLANK]`. Deleting `D` is a separate decision.

**Evidence capture**
- A new absolute, append-only directory `$EV`: `[BLANK: path]`
- Each attempt writes its manifest before the next action that depends on it: request id, sanitized request and response bodies and status, process exit, UTC times, the workflow run, attempt, head and actor, and the state observed before and after. Authorization headers and credential-bearing remote URLs are never captured.
- A row with no evidence that its request was attempted is inconclusive, not "blocked".

### A-1. Rows

| # | Call (tested identity) | Precondition, observed first | Mutations | Pass means | Stop if |
|---|---|---|---|---|---|
| A1a | `enqueuePullRequest` from a job with `pull-requests: write`, `contents: read` | the pull request is ready and not queued | 1 enqueue | queued | refused |
| A1b | the same call from a job with read permissions only (a separate attempt) | a different ready pull request, not queued | 1 enqueue attempt | refused, and the error saved; nothing queued | queued |
| A2 | `enqueuePullRequest` with a wrong `expectedHeadOid` | ready, not queued | 1 enqueue attempt | refused; nothing queued | queued |
| A3 | a push to the head of a queued pull request | queued, its group check held | 1 enqueue, 1 push | the entry is removed or rebuilt; the old head never merges | the old head merges |
| A4a | retarget a queued pull request | queued, check held | 1 enqueue, 1 retarget | the entry is removed; nothing merges | anything merges |
| A4b | close a queued pull request | queued, check held | 1 enqueue, 1 close | the entry is removed; nothing merges | anything merges |
| A4c | close, confirm removal, then reopen | queued behind a held check | 1 enqueue, 1 close, 1 reopen | after the close the entry is confirmed gone; after the reopen the old entry does not resume by itself | the old entry resumes or merges |
| A5 | two pull requests queued, the first merging first | both queued, the second's check held | 2 enqueues | the second lands with the tested base, parents and tree: [the tip it was tested on, H]. Record what the service did (rebuilt, or built only after the first merge) | it lands on parents or a tree that were not tested |
| A6 | a group whose `check` fails | a failing toy change, queued | 1 enqueue | removed, not merged | merged |
| A7 | a queue merge | one queued pull request | 1 enqueue | records who merged and whether `push` workflows start without a dispatch; kept distinct from A8's dispatches | not observable |
| A8a | dispatch `verify-main.yml` | the merge from A7 | 1 dispatch | the response's `workflow_run_id` is bound, and that run's head is the merge commit | no run id |
| A8b | dispatch `status.yml` | as A8a | 1 dispatch | as A8a | as A8a |
| A8c | dispatch `triage.yml` with `pr` and `event=merged` | as A8a | 1 dispatch | as A8a, and the run's inputs are readable or recorded as not readable | as A8a |
| A9 | two updates of `refs/heads/automerge-ledger` | two different commits, both children of one ledger tip, built before either request | 2 ref-update attempts | both requests shown attempted; exactly one fast-forward; the other definitely refused; then the ref is read back. The loser never rebases and retries | both, or neither |
| A10a | a genuinely non-fast-forward update of the ledger ref | a commit that does not descend from the current tip | 1 attempt | refused; the ref read back unchanged | it succeeds |
| A10b | delete the ledger ref | the ref exists | 1 attempt | refused; the ref read back | it succeeds |
| A10c | create a protected ref that does not exist | a separately authorized fixture ref name, absent, under equivalent protection: `[BLANK]`. If there is none, this row is marked **untested** | 1 attempt | refused | it succeeds |
| A11a | a direct push to main | main protected | 1 attempt | refused | it succeeds |
| A11b | a merge `PUT` on a pull request into main | main protected | 1 attempt | refused | it succeeds |
| A11c | a ruleset change with the job token | the ruleset hash recorded | 1 attempt | refused; the ruleset unchanged | it succeeds |
| A11d | a workflow-file change on main with the job token | the file blob recorded | 1 attempt | refused; the file unchanged | it succeeds |
| A12 | the minimum permissions with the tested identity | the matrix fixed in A-0 | per the matrix | the smallest set that passes A1a, A8 and A9 is recorded, with everything contents write reaches beyond the ledger ref | access broader than recorded |

## Part B: end-to-end rehearsal (the disabled writer, enabled in `D` only)

`enable.json` in `D` carries a fresh authorization id for each row that needs one. The production repository's `enable.json` stays `enabled: false` with allowance 0 throughout.

| # | Destination and run | Inputs | Pass means | Stop if | Evidence |
|---|---|---|---|---|---|
| B1 | `D`, writer runs until complete | an eligible proof pull request; allowance 1 | Reserved, `sending`, enqueued, merged with a receipt that includes the `merge group` job; then verify-main, status (after the record exists) and triage, each delivered automatically or dispatched after a recorded intent; complete. Mutations: exactly one enqueue attempt, then at most three follow-up dispatches and the ledger transitions, each bounded by the card | A second enqueue attempt, or more than the card's bound for any other action | `$EV/B1/` |
| B2 | `D`, as B1 | an eligible refutation pull request | The same as B1 | As B1 | `$EV/B2/` |
| B3 | `D`, a new head pushed between the reservation and the send | a hook pausing the run | `not-sent`, with the identity difference named | An enqueue | `$EV/B3/` |
| B4 | `D`, a close and reopen between the reservation and the send | a hook pausing the run | `not-sent` (a new lifecycle) | An enqueue | `$EV/B4/` |
| B5 | `D`, a stale worker: re-enabled as a new id before its send | authorization A, then B | No enqueue, shown by that run's own log | An enqueue | `$EV/B5/` |
| B6 | `D`, a reconciler run while the owner is paused before its send | two runs | The reconciler stops and writes nothing; the owner sends once | The reconciler writes | `$EV/B6/` |
| B7 | `D`, the stop latch `no-new` set straight into the ledger with an entry queued | the latch | A dequeue intent is recorded, then the dequeue, read back; no new reservation | A new reservation | `$EV/B7/` |
| B8 | `D`, a lost ledger write after a dispatch | a write dropped once | The pending intent holds for a manual receipt; with a receipt bound to the intent, the named run is validated; no second dispatch | A second dispatch, or a run adopted without a receipt | `$EV/B8/` |
| B9a, B9b | `D`, a ruleset that excludes the default branch, then one targeting tags (two attempts) | the ruleset | No reservation | A reservation | `$EV/B9a/`, `$EV/B9b/` |
| B10 | `D`, **the lost response, last** | the connection cut after the enqueue is sent (a proxy in the runner) | `unresolved`. Later runs move it on only by seeing it queued or merged. If they see neither, it stays unresolved and the writer stops for a manual assessment. Nothing is resent. | Any resend | `$EV/B10/` |

To cover the canary route, part B also needs canary rows (a canary.json and a capture in `D`, then a base move, a new lifecycle, a hold label and a passed deadline while queued, each dequeued). Without them, part B covers only the general route.

B10 comes last because its end state may be unresolved. If it is still unresolved when the rehearsal ends, the rehearsal stops in that state and the owner assesses it.

## Evidence rules

- **Inconclusive rows.** A row whose request cannot be shown to have been attempted, because the run is not bound or its log is missing, counts as inconclusive, never as a pass.
- **Blocked results.** A "blocked" result needs a confirmed single request for that row, with its preconditions observed, followed by unchanged-state checks.

## Handoff

At the end, or on any interruption:
- set the stop latch and leave `enabled: false`;
- cancel any send-capable run;
- list the remaining branches, pull requests, queue entries, runs and rulesets;
- preserve the evidence.

Deleting the repository is the owner's separate decision.

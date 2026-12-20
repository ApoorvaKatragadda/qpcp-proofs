# What only GitHub can show: a proposed rehearsal in two parts (NOT RUN)

The local tests (`tests/test_automerge_writer.py`) run against a fake GitHub. The questions below are about permissions and server behaviour, so only a real repository can answer them. Nothing here has been run. Each part needs the owner's separate authorization, and part B starts only after part A's evidence has been reviewed.

- **Part A, a capability probe.** Platform behaviour only, using plain API calls. No writer code runs.
- **Part B, an end-to-end rehearsal.** The disabled writer, switched on in the disposable repository only, through its whole lifecycle.

## Common to both parts

- **Destination.** One new disposable repository in a disposable organization (a merge queue needs an organization-owned repository), written below as `D`. Its numeric id is recorded once as `D_ID` and checked before every mutation. Every row's mutation goes to `D` and nowhere else.
- **API.** REST calls send `X-GitHub-Api-Version: 2026-03-10`. That version is pinned because its workflow-dispatch response returns the `workflow_run_id`. GraphQL goes to `https://api.github.com/graphql`. Redirects are refused, and the API host is pinned.
- **Credentials.** A fine-grained token limited to `D`. Git runs with an empty configuration, an empty hooks path, and every effective push destination printed and rejected unless it is `D`. No token value is ever captured.
- **Ruleset on `D`'s default branch.** Merge queue with method merge commit, group size 1 and 1, and build concurrency 1; `check` required from GitHub Actions; no bypass actors. A second ruleset protects `refs/heads/automerge-ledger` against deletion and non-fast-forward updates.
- **A second account,** for contributor pull requests from a fork.
- **Evidence.** It goes to a new absolute directory `$EV`, append-only, with `$EV/A<n>/` or `$EV/B<n>/` for each row. Each row's `manifest.json` binds `D_ID`, the script and workflow hashes, a nonce, the inputs, the timestamps, the raw requests and responses, and the state observed before and after.
- **One request for each row.** A negative row is run as its own separate attempt, never folded into another row. Merge, enqueue and dispatch requests are never retried to obtain cleaner evidence.
- **Stops.** Each row stops at its first unexpected effect, and also when its preconditions cannot be observed. After a stop, nothing else in that part runs until the owner has reviewed it.

## Part A: capability probe (platform only, no writer)

| # | Destination and call | Inputs | Pass means | Stop if | Evidence |
|---|---|---|---|---|---|
| A1 | `D`, GraphQL `enqueuePullRequest` from a job with `pull-requests: write`, `contents: read` | pull request id, `expectedHeadOid` = its head | Queued. The same call from a job with only read permissions is refused, and that error is saved. | Queued without write; refused with write | `$EV/A1/` |
| A2 | `D`, `enqueuePullRequest` | a wrong `expectedHeadOid` | Refused, and nothing queued | Anything queued | `$EV/A2/` |
| A3 | `D`, a push to the head after the enqueue | the queued pull request | The entry is removed or rebuilt; the old head never merges | The old head merges | `$EV/A3/` |
| A4a, A4b, A4c | `D`: retarget, close, then reopen, each while queued (three separate attempts) | one queued pull request each | Each removes the entry; nothing merges | Anything merges | `$EV/A4a/`, `$EV/A4b/`, `$EV/A4c/` |
| A5 | `D`, two pull requests queued | the first merges ahead | The second group is rebuilt on the new tip, with merged parents [new tip, H] | Other parents | `$EV/A5/` |
| A6 | `D`, a group whose `check` fails | a failing toy change | Dequeued, not merged | Merged | `$EV/A6/` |
| A7 | `D`, a queue merge | one pull request | Records who performed the merge, and whether `push` workflows start without a dispatch. The writer does not rely on a push started by its own token. | Unobservable | `$EV/A7/` |
| A8 | `D`, `POST /repos/D/actions/workflows/verify-main.yml/dispatches`, then the same for `status.yml` and for `triage.yml` (with `pr`, `event=merged`) | the job token | Each response's `workflow_run_id` is bound, and each run's head is the merge commit | No run id is returned | `$EV/A8/` |
| A9 | `D`, two jobs updating `refs/heads/automerge-ledger` from the same parent | the same parent sha | Exactly one fast-forward; the other is definitely refused | Both, or neither | `$EV/A9/` |
| A10a, A10b, A10c | `D`, the job token against the ledger ref: force-push, delete, recreate (three attempts) | the ledger ref | Each refused, with the ref read back after each | Any succeeds | `$EV/A10a/` to `$EV/A10c/` |
| A11a, A11b, A11c | `D`, the job token against main: a direct push, a merge `PUT`, a ruleset or workflow change (three attempts) | main | Each refused | Any succeeds | `$EV/A11a/` to `$EV/A11c/` |
| A12 | `D`, the minimum permissions with the intended writer identity | a dedicated identity | The smallest set that passes A1, A8 and A9 is recorded, together with what contents write reaches beyond the ledger ref | Broader access than recorded | `$EV/A12/` |

## Part B: end-to-end rehearsal (the disabled writer, enabled in `D` only)

`enable.json` in `D` carries a fresh authorization id for each row that needs one. The production repository's `enable.json` stays `enabled: false` with allowance 0 throughout.

| # | Destination and run | Inputs | Pass means | Stop if | Evidence |
|---|---|---|---|---|---|
| B1 | `D`, one writer run | an eligible proof pull request; allowance 1 | Reserved, `sending`, enqueued, merged with a receipt that includes the `merge group` job; then verify-main, status (after the record exists) and triage, each with an intent recorded first; complete | Any second mutation | `$EV/B1/` |
| B2 | `D`, as B1 | an eligible refutation pull request | The same as B1 | As B1 | `$EV/B2/` |
| B3 | `D`, a new head pushed between the reservation and the send | a hook pausing the run | `not-sent`, with the identity difference named | An enqueue | `$EV/B3/` |
| B4 | `D`, a close and reopen between the reservation and the send | a hook pausing the run | `not-sent` (a new lifecycle) | An enqueue | `$EV/B4/` |
| B5 | `D`, a stale worker: re-enabled as a new id before its send | authorization A, then B | No enqueue, shown by that run's own log | An enqueue | `$EV/B5/` |
| B6 | `D`, a reconciler run while the owner is paused before its send | two runs | The reconciler stops and writes nothing; the owner sends once | The reconciler writes | `$EV/B6/` |
| B7 | `D`, the stop latch `no-new` set straight into the ledger with an entry queued | the latch | A dequeue intent is recorded, then the dequeue, read back; no new reservation | A new reservation | `$EV/B7/` |
| B8 | `D`, a lost ledger write after a dispatch | a write dropped once | The pending intent is reconciled to the one run; no second dispatch | A second dispatch | `$EV/B8/` |
| B9a, B9b | `D`, a ruleset that excludes the default branch, then one targeting tags (two attempts) | the ruleset | No reservation | A reservation | `$EV/B9a/`, `$EV/B9b/` |
| B10 | `D`, **the lost response, last** | the connection cut after the enqueue is sent (a proxy in the runner) | `unresolved`. Later runs move it on only by seeing it queued or merged. If they see neither, it stays unresolved and the writer stops for a manual assessment. Nothing is resent. | Any resend | `$EV/B10/` |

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

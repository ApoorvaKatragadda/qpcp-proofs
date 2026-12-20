# What only GitHub can show: a proposed disposable-repository rehearsal (NOT RUN)

The local tests (`tests/test_automerge_writer.py`) run against a fake GitHub. The questions below are about permissions and server behaviour, so only a real repository can answer them. This plan has **not** been run, and running it needs the owner's separate authorization.

## Setup (owner's acts, recorded)

1. **The repository.**
   - A new disposable repository in a disposable organization; a merge queue needs an organization-owned repository.
   - Record its numeric id once, and re-check it before every mutation.
   - Seed it with copies of `check.yml` (a toy checker job named `check`, plus a `merge group` job), `verify-main.yml`, `status.yml`, `triage.yml` and the writer.
2. **The ruleset on its default branch.**
   - Merge queue with method merge commit, group size 1 and 1, and build concurrency 1.
   - `check` required.
   - No bypass actors.
   - A second ruleset protects `refs/heads/automerge-ledger` against deletion and non-fast-forward updates.
3. **A second account,** for contributor pull requests from a fork.
4. **Credentials.**
   - The owner's token is fine-grained and limited to this repository.
   - Git runs with an empty configuration, an empty hooks path and a pinned API host.
   - Every effective push destination is printed and rejected unless it is the disposable repository.
   - Redirects are refused.
5. **Evidence.**
   - It goes to a new absolute directory, append-only, with one subdirectory per row.
   - Each row has a manifest binding the repository id, the script and workflow hashes, a nonce, the inputs, the timestamps and the raw responses.
   - No token value is ever captured.

## Rows (each: preconditions observed, one mutation, response, state after; stop on any unexpected effect)

| # | Question | Pass means |
|---|---|---|
| 1 | Can a job with `pull-requests: write` enqueue with `enqueuePullRequest(expectedHeadOid)`? Which permission does it need, and does `contents: read` suffice? | The enqueue succeeds with the minimal set; a job with less is refused. Save the exact error. |
| 2 | A wrong `expectedHeadOid` | Refused, and nothing queued. |
| 3 | A head pushed after the enqueue | The entry is removed or rebuilt, and the old head never merges. |
| 4 | Retarget, close, reopen while queued | Each removes the entry; nothing merges. |
| 5 | Main advances while queued (another queued pull request merges first) | The group is rebuilt on the new tip, and the merged commit's parents are [new tip, H]. |
| 6 | A failing `check` on the group commit | Dequeued, not merged. |
| 7 | **Who performs the queue's merge, and does it trigger `push` workflows?** | The actor is recorded, along with whether `verify-main`/`status` start without a dispatch. |
| 8 | Dispatching `verify-main`, `status` and `triage` with the job token | The response's run id is bound, and each run's head sha equals the merge commit. |
| 9 | Ledger compare-and-swap: two jobs update `automerge-ledger` from the same parent | Exactly one fast-forward succeeds; the other gets a definite refusal. |
| 10 | Ledger protection | Force-push, delete and recreate by the job token: each refused, checked after each attempt. |
| 11 | The job token against main | A direct push, a merge `PUT`, or a ruleset or workflow change: each refused. |
| 12 | Stop with an entry queued | `enabled: false` on main, then the writer run dequeues it; record whether a merge already in progress completes. |
| 13 | A stale worker | A run holding authorization A, re-enabled as B before its send: no enqueue. Proven by that run's own log. |
| 14 | A lost response | The connection is cut after the enqueue is sent (a proxy in the runner). The run records it as unresolved, and the next run reconciles by reads without resending. |
| 15 | Both kinds | One proof and one refutation pull request, each through rows 1, 5 and 8. |

## Evidence rules

- **Inconclusive rows.** A row whose request cannot be shown to have been attempted, because the run is not bound or its log is missing, counts as inconclusive, never as a pass.
- **Blocked results.** A "blocked" result needs a confirmed single request for that row, with its preconditions observed, followed by unchanged-state checks.
- **No retries.** Merge and enqueue requests are never retried to obtain cleaner evidence.

## Handoff

At the end, or on any interruption:
- stop any outstanding runs and leave `enabled: false`;
- list the remaining branches, pull requests, runs and rulesets;
- preserve the evidence.

Deleting the repository is the owner's separate decision.

# Historical accounting through a fixed cutoff (agent-review pilot activation)

**Status.** Prepared; not enabled until the dated enabling decision. This is a read-only accounting, made for the
activation package. It changes no setting, enables nothing and declares no attempt on anyone's behalf.

## Cutoff and reads

- **Cutoff: 2026-12-20T16:59:00Z.** It was planned for 17:00:00Z. The first read began at 16:59:57Z, so the cutoff
  was moved before every read. Nothing read was created between the two times.
- **Reads.** 761 REST `GET` calls through `gh api`, from 2026-12-20T16:59:57Z to 17:07:48Z, plus `git fetch` of
  every pull request head (`refs/pull/*/head`) and of each commit id named by an event. `main` was
  `d6c42a81e574a6a22d348575773584425cee6fb5` before and after. **No read failed** and no page was skipped: each
  listing was paginated to its end, and a pull request's listed commits and files were compared with the counts
  the pull request reports.
- **Not used.** GraphQL was not used. The items it alone would return are listed as **unread** below, not as
  unavailable.

## Coverage

| What | Read | Result |
|---|---|---|
| Item numbering | `issues?state=all` | 339 items, numbers 1–339, contiguous; 156 issues, 183 pull requests; none created after the cutoff (latest #339, 2026-12-20T07:47:26Z) |
| Pull request commits | `pulls/<n>/commits` for all 183 | 391 listed (375 distinct), each equal to the pull request's own count; every one fetched |
| Pull request files | `pulls/<n>/files` for all 183 | every listing equal to `changed_files` |
| Pull request heads | `refs/pull/*/head` | all 183 fetched |
| Force pushes | issue events and timelines | 19 events, on #183 (4), #184 (4), #218, #231 (5), #278, #286, #294 and #296 (2); every new head fetched; one replaced head recovered (#296, `26a3c1d6…`, from a repository push event) |
| Issue events | `issues/events` | 1,417 events, 2026-11-23T23:57:23Z to 2026-12-20T16:55:50Z; no `proposal` label event; no `transferred`, `deleted` or discussion conversion; one rename since the effective instant (#337's title, not proposal-like) |
| Comments | `issues/comments`, `pulls/comments`, reviews | 338 issue comments, 0 review comments, 1 review; 13 comments since the effective instant; no comment from an account other than the maintainer's and the bots was ever edited |
| Labels | `labels` | the `proposal` label is on no item |

**Contents.** Every commit reachable from a pull request head or a fetched force-push head (586 commits; 391 not
on `main`) was read for its changed paths and its added lines:
- The only path ever added under `QPCP/Lemmas/` is `QPCP/Lemmas/.gitkeep` (#92).
- 24 commits not on `main` add lines with a statement marker (`PLAIN:`, `PROGRAM:`, `QPCP.Lemma`, `QPCP/Lemmas/L<N>`).
  Each is listed only in a pull request the maintainer's account opened. Each changes the project's own tooling,
  documentation or test fixtures (`tests/…`), never a `QPCP/Lemmas/L<N>.lean` file.
- Items #315–#339, all opened after the effective instant, were opened by the maintainer's account. None adds a
  file under `QPCP/Lemmas/`, carries the `proposal` label or has a title starting "Proposal".
- No body or comment from another account contains a statement marker.

## Unread accessible items (not "unavailable")

These exist and could be read; this GET-only read did not reach them. They do **not** qualify for the one-time
treatment of genuinely unavailable history, and count-dependent work stays held until they are read.

1. **Eighteen replaced heads.** Each force push below is known by its event id and by the head it installed, which
   was read; the head it replaced is not named by the REST events, and the repository event listing starts at
   2026-12-03T07:04:48Z. GraphQL (`HeadRefForcePushedEvent.beforeCommit`) names them.
   - #183: events 37619045512, 37622615740, 37664666113, 37666631510
   - #184: events 37619047320, 37622617862, 37664669588, 37666634859
   - #218: event 37720356185
   - #231: events 37870772203, 37916212457, 37932769576, 37947793398, 37963656610
   - #278: event 37951761380
   - #286: event 37982922265
   - #294: event 38022123596
   - #296: event 38023778971
2. **Earlier versions of two edited comments**, both from the maintainer's account: 7253079001 on #170 and
   7253079256 on #173. REST returns only the current text; GraphQL (`userContentEdits`) returns the edits.

## Genuinely unavailable categories

- Comments, review comments and reviews deleted before the read: no interface returns them.
- Work never on GitHub: private or local drafts. This is the declared inventory (H1), not a search result.
- Commit objects GitHub no longer serves: none was found. Every listed commit and every head named by an event was
  fetched.

## The eight search hits for "rehearsal"

The earlier scan listed these by opener only. Each was read in full: body, comments and, for a pull request, its
files.

| Item | Kind, numeric id, opened (UTC) | What it actually contains | Statement or statement-admission rehearsal | Counted | Reason |
|---|---|---|---|---|---|
| #160 | issue, 6636795002, 2026-11-26T23:30:00Z | the design issue for contributed statements; its comments set the rehearsal boundary and carry the 5 December amendment; its `PLAIN:`/`PROGRAM:`/`QPCP.Lemma` mentions are rule text | no | no | rule text that uses the word; no candidate statement |
| #168 | pull request, 6647792187, 2026-11-27T13:53:13Z | a guide change; its practice run was checked in a network-free rehearsal machine | no | no | a rehearsal of the guide, with practice proofs of an existing step |
| #171 | pull request, 6662805322, 2026-11-28T09:40:16Z | a guide revision; clean-Mac and route (b) rehearsals; a relayed proof of S031 | no | no | guide rehearsals; a proof is not a statement proposal |
| #173 | issue, 6664977667, 2026-11-28T12:24:16Z | follow-up items on the guide, with notes from its rehearsals | no | no | guide notes |
| #174 | pull request, 6665717604, 2026-11-28T13:31:53Z | a guide revision; notes from the guide rehearsals | no | no | guide notes |
| #176 | issue, 6673873488, 2026-11-29T02:23:47Z | the lanes design; its section 4 defines a statement rehearsal draft and says it counts; no candidate in the issue or its four comments | no | no | it defines the rule; it holds no draft |
| #191 | pull request, 6677026991, 2026-11-29T09:18:29Z | a guide revision; onboarding rehearsals whose practice proofs were deleted, never submitted | no | no | guide rehearsals; proofs, not statements |
| #297 | pull request, 6767284797, 2026-12-03T11:22:30Z | the `merge_group` check; "rehearsal" names a future merge-queue trial | no | no | an infrastructure trial |

No item has statement bytes to identify, so no byte identity or opening time is entered.
- **Alias rules:** applied; no issue and pull request pair, continuation or orphan arises.
- **The pre-instant exception:** no real proposal was opened before the effective instant after a rehearsal, so the
  exception has no case. Nothing was merged into another attempt.

## Result

- **Accounted openings found in what was read: 0.** This is an accounted figure under the drafted historical rule
  (`AMENDMENT.md`, P11), not a verified total of everything ever opened.
- It is conditional on:
  - the maintainer's own dated inventory declaration (H1), which may add items;
  - the twenty unread items above.
- Until both are settled, no remaining-slot figure is in force.

The raw responses are kept with the maintainer, outside the repository.

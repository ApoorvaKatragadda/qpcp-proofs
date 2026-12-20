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
- **Second read.** The first read used no GraphQL, so twenty accessible items were left unread. They were read
  afterwards through ten read-only GraphQL queries, run on 2026-12-20 at about 22:48 UTC, and `git fetch` of each commit it
  named (register entry E7). The section "The twenty items first left unread" below gives the result.

## Coverage

| What | Read | Result |
|---|---|---|
| Item numbering | `issues?state=all` | 339 items, numbers 1–339, contiguous; 156 issues, 183 pull requests; none created after the cutoff (latest #339, 2026-12-20T07:47:26Z) |
| Pull request commits | `pulls/<n>/commits` for all 183 | 391 listed (375 distinct), each equal to the pull request's own count; every one fetched |
| Pull request files | `pulls/<n>/files` for all 183 | every listing equal to `changed_files` |
| Pull request heads | `refs/pull/*/head` | all 183 fetched |
| Force pushes | issue events and timelines | 19 events, on #183 (4), #184 (4), #218, #231 (5), #278, #286, #294 and #296 (2); every new head fetched; one replaced head recovered (#296, `26a3c1d6…`, from a repository push event), and all nineteen replaced heads in the second read (E7) |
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

## The twenty items first left unread (now read)

The first read could not reach these items, so they were listed as unread, not as unavailable. All twenty have now
been read (register entry E7). **Nothing remains unread.**

1. **Eighteen replaced heads.** The REST events name only the head a force push installed, so GraphQL
   (`HeadRefForcePushedEvent.beforeCommit`) was read for every force-push event on the eight pull requests. That
   gave nineteen events (the eighteen below, plus #296's second, whose replaced head the first read had already
   recovered). Each was matched to its event id by its installed head and time, and every replaced head was
   fetched; GitHub still serves all of them.

   | Pull request | Events | Replaced heads | Counted |
   |---|---|---|---|
   | #183 | 37619045512, 37622615740, 37664666113, 37666631510 | `5da5937e`, `ff49ecc4`, `28b5e39d`, `5648b6b4` | none |
   | #184 | 37619047320, 37622617862, 37664669588, 37666634859 | `3fa1834b`, `47a46064`, `7c19f4b1`, `cf9d23cc` | none |
   | #218 | 37720356185 | `518dc8a1` | none |
   | #231 | 37870772203, 37916212457, 37932769576, 37947793398, 37963656610 | `9a4bfb79`, `3c457285`, `caadb6b3`, `f8728ac9`, `ec12cbb9` | none |
   | #278 | 37951761380 | `388b91a9` | none |
   | #286 | 37982922265 | `ded1a4b0` | none |
   | #294 | 38022123596 | `815610ed` | none |
   | #296 | 38023778971 | `c35bd21b` | none |

   Each replaced head was read against its merge base with `main`, for the paths it changes and the lines added by
   every commit not on `main`:
   - each tree holds only `QPCP/Lemmas/.gitkeep` under `QPCP/Lemmas/`, and none adds or changes a file there or
     any `.lean` file;
   - each changes the project's own workflows, scripts, tests, site pages or archive files;
   - no added line carries a statement marker.

   None is an opening under the counting rule.
2. **Earlier versions of two edited comments**, both from the maintainer's account: 7253079001 on #170 and
   7253079256 on #173. Each has two edit records, which is its complete history:
   - the first record is the original text, recorded when the comment was created;
   - the only later edit prepends a correction note and keeps the original text below it, unchanged.

   Neither version of either comment contains a contributed statement or a rehearsal of statement admission. #170
   reports a guide route and mentions a proof of an existing step, which is not a statement. #173's classification
   below rests on text present in both versions. Neither changes what H1 relies on.

## Genuinely unavailable categories

- Comments, review comments and reviews deleted before the read: no interface returns them.
- Work never on GitHub: private or local drafts. This is the declared inventory (H1), not a search result.
- Commit objects GitHub no longer serves: none was found. Every listed commit, every head named by an event and every
  replaced head was fetched.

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
  (`AMENDMENT.md`, P11), not a verified total.
- On what was read, that leaves **10 remaining slots**. It is an accounted total under this rule, not a verified
  total.
- Nothing accessible remains unread. The figure is still conditional on the maintainer's own dated inventory
  declaration (H1), which may add items.
- Until that declaration is posted and the register update is merged, no remaining-slot figure is in force.

The raw responses are kept with the maintainer, outside the repository.

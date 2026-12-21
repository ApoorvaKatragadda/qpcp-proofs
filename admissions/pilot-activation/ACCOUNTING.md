# Historical accounting through a fixed cutoff (agent-review pilot activation)

**Status.** Prepared; not enabled until the dated enabling decision (policy adopted; admission remains off pending the dated enabling decision). This is a read-only accounting, made for the
activation package. It changes no setting, enables nothing and declares no attempt on anyone's behalf.

## Cutoff and reads

- **Cutoff: 2026-12-20T16:59:00Z (corrected from the planned 17:00:00Z).** The cutoff was planned for
  2026-12-20T17:00:00Z, and the raw read log, kept as written, still records that planned value. The first read
  began at 16:59:57Z, before the planned cutoff, so a cutoff at 17:00:00Z would have fallen inside the reads. The
  cutoff was therefore fixed at 16:59:00Z, before every read. Nothing read (no item, event or comment) was created
  between the two times, so no result changed; only the stated cutoff did. The correction is recorded here and in
  register entry E5, not by rewriting the read log.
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
| Comments | `issues/comments`, `pulls/comments`, reviews | 338 issue comments, 0 review comments, 1 review; 13 comments since the effective instant; in the comments read, none from an account other than the maintainer's and the bots shows an edit |
| Labels | `labels` | the `proposal` label is on no item |

**Contents.** Every commit reachable from a pull request head or a fetched force-push head (586 commits; 391 not
on `main`) was read for its changed paths and its added lines. The statements below cover those commits, the
replaced heads read in E7 and the item versions read, and nothing else: deleted, transferred or unretrieved
history and private work (H1) are outside them.
- In the commits and versions examined, the only path added under `QPCP/Lemmas/` is `QPCP/Lemmas/.gitkeep` (#92).
- 24 commits not on `main` add lines with a statement marker (`PLAIN:`, `PROGRAM:`, `QPCP.Lemma`, `QPCP/Lemmas/L<N>`).
  Each is listed only in a pull request the maintainer's account opened. Each changes the project's own tooling,
  documentation or test fixtures (`tests/…`), never a `QPCP/Lemmas/L<N>.lean` file.
- Items #315–#339, all opened after the effective instant, were opened by the maintainer's account. None adds a
  file under `QPCP/Lemmas/`, carries the `proposal` label or has a title starting "Proposal".
- No body or comment from another account, in the versions read, contains a statement marker.

## The twenty items first left unread (now read)

The first read could not reach these items, so they were listed as unread, not as unavailable. All twenty have now
been read (register entry E7). **None of the twenty remains unread.** This is scoped to that list and the
cutoff; anything opened after the cutoff is for the closing update.

1. **Eighteen replaced heads.** The REST events name only the head a force push installed, so GraphQL
   (`HeadRefForcePushedEvent.beforeCommit`) was read for every force-push event on the eight pull requests. That
   gave nineteen events (the eighteen below, plus #296's second, whose replaced head the first read had already
   recovered). Each was matched to its event id by its installed head and time, and every replaced head was
   fetched; GitHub still serves all of them.

   **Force-push events: the head before each push and the head after it.** One table, keyed by pull request and
   event. *Head after the push* is the head the push installed, named by the REST events and fetched in the first
   read. *Head before the push* is the head it replaced, named by GraphQL (`beforeCommit`) and fetched in the
   second read; for #296's second event the first read had already recovered it from a repository push event.
   The two columns are two different heads, read once each, not two confirmations of one head.

   | Pull request | Event | Time (UTC) | Head before the push (replaced) | Head after the push (installed) | Counted |
   |---|---|---|---|---|---|
   | #183 | 37619045512 | 2026-11-29T15:47:28Z | `5da5937ec9bb` | `ff49ecc41961` | no |
   | #183 | 37622615740 | 2026-11-29T16:59:48Z | `ff49ecc41961` | `28b5e39d9eea` | no |
   | #183 | 37664666113 | 2026-11-30T06:25:23Z | `28b5e39d9eea` | `5648b6b4c02f` | no |
   | #183 | 37666631510 | 2026-11-30T06:53:55Z | `5648b6b4c02f` | `f4b29a3748e2` | no |
   | #184 | 37619047320 | 2026-11-29T15:47:31Z | `3fa1834bba87` | `5ca47e15da31` | no |
   | #184 | 37622617862 | 2026-11-29T16:59:51Z | `47a4606402cf` | `7c19f4b148ea` | no |
   | #184 | 37664669588 | 2026-11-30T06:25:26Z | `7c19f4b148ea` | `cf9d23cc7e4b` | no |
   | #184 | 37666634859 | 2026-11-30T06:53:57Z | `cf9d23cc7e4b` | `ac6afae33fa6` | no |
   | #218 | 37720356185 | 2026-11-30T16:07:39Z | `518dc8a1f7d4` | `11099498e936` | no |
   | #231 | 37870772203 | 2026-12-01T19:17:34Z | `9a4bfb79a1e2` | `3c4572853323` | no |
   | #231 | 37916212457 | 2026-12-02T04:41:09Z | `3c4572853323` | `caadb6b34498` | no |
   | #231 | 37932769576 | 2026-12-02T08:22:36Z | `caadb6b34498` | `f8728ac9b205` | no |
   | #231 | 37947793398 | 2026-12-02T10:54:01Z | `f8728ac9b205` | `ec12cbb932d1` | no |
   | #231 | 37963656610 | 2026-12-02T13:34:24Z | `ec12cbb932d1` | `98aaaa586ac7` | no |
   | #278 | 37951761380 | 2026-12-02T11:35:58Z | `388b91a974ce` | `642180e7ff90` | no |
   | #286 | 37982922265 | 2026-12-02T16:23:28Z | `ded1a4b03875` | `ad300e42ea87` | no |
   | #294 | 38022123596 | 2026-12-02T23:24:35Z | `815610edc074` | `9b17baec9a90` | no |
   | #296 | 38023778971 | 2026-12-02T23:46:20Z | `c35bd21b7d24` | `26a3c1d6afae` | no |
   | #296 | 38054936174 | 2026-12-03T07:06:19Z | `26a3c1d6afae` | `ccbe5229af18` | no |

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

- Comments, review comments and reviews deleted before the read: none of the interfaces read returns them.
- Issues or pull requests deleted or transferred out: none is known; contiguous numbering and the absence of a
  transfer or deletion event are evidence, not proof.
- Earlier versions of edited issue or pull request bodies and comments that the reads did not retrieve (the two
  comment histories read in E7 are complete and are not in this category).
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

- **Zero found in the material examined; a remainder of ten.** This is an accounted total under the historical rule
  of the adopted amendment (its P11; register E9), not a verified total.
- No item on the unread list remains unread. The maintainer's own dated inventory declaration (register E8, which
  resolves H1 within its stated knowledge and basis) declares no item for either interval. The residual-history
  treatment is adopted (P11, register E9), and the closing update (register E10) covers the cutoff to
  2026-12-21T12:53:50Z.
- The register states the figure (section 7, entry E11): 0 accounted openings and 10 remaining slots through
  2026-12-21T12:53:50Z. The interval after that is read again before enabling. A later discovery keeps its original
  opening time and its charge.

The raw responses are kept with the maintainer, outside the repository.

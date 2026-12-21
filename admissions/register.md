# Admissions register

The register of attempts on the manual admission route for contributed statements
(#160 amendment, section 4). The amendment fixes what the register records. It does
not fix a file layout. The layout below (numbered sections, tables, entry ids `E<n>`)
is this file's own; where the amendment is silent, the choice is labelled as such.

- **Admission is not enabled.** Posting the amendment enabled nothing (amendment §10).
  Only a later dated comment that links every §10 prerequisite does that. None has
  been posted.
- **No program is in effect,** so admission stays off in any case (§3). The adopted pilot amendment (E9) selects
  `gap` (its P5); the dated enabling decision names it again.
- **The agent-review pilot: policy adopted; admission remains off pending the dated enabling decision** (prepared; not enabled until the dated enabling decision). Its adopted text is
  comment 7912557648 on #160 (E9). The activation package (`admissions/pilot-activation/`) keeps the earlier draft, the declaration
  templates and the prepared register rows; only the entries in section 3 are records.
- **Append-only, by discipline (§4.1).** This file changes only through reviewed
  maintainer pull requests. A change adds entries; an old entry is never edited or
  deleted, and a mistake is corrected by a new dated entry in section 9. Git history
  keeps every earlier version. This is not tamper-proof storage.

## 1. Governing policy and effective instant

- **Policy:** "Amendment: a manual admission route for contributed statements",
  <https://github.com/nareshgoud274/qpcp-proofs/issues/160#issuecomment-7436767460>
  (comment id 7436767460, author id 40625465, the maintainer's account; created 2026-12-05T10:52:40Z;
  not edited when the comments were read at 2026-12-05T11:01:19Z, after the instant:
  `updated_at` equals `created_at`, and its body was identical to a copy read at 10:56:08Z).
- **Effective instant: the stated-time reading.** The comment states a time, and this
  register reads that stated time. Each part of the reading is recorded on its own line:
  - Source line, verbatim: `**Effective from Dec 5, 7:00 PM SGT (date, time and time zone of posting).**`
    (the first sentence of the comment's first paragraph, Markdown markers included).
  - Comment created_at: 2026-12-05T10:52:40Z
  - Year: 2026, inferred from the comment's created_at; the source line states no year.
  - Reading: Dec 5, 2026, 7:00 PM SGT (+08:00)
  - Effective instant (UTC): 2026-12-05T11:00:00Z
  - Discrepancy, preserved: 7 min 20 s. The stated time is that long after the comment's
    created_at, although the line calls it the time "of posting". The register reads the
    stated time, and the maintainer's clarification (next line) confirms that reading; the
    discrepancy itself is kept as recorded. So events from 10:52:40Z up to
    11:00:00Z precede the instant: the amendment governs events at or after the instant,
    and only those (its opening paragraph). Section 8 records what this scan found in that
    interval (nothing but the comment itself).
  - Maintainer clarification: <https://github.com/nareshgoud274/qpcp-proofs/issues/160#issuecomment-7441238057>
    (comment id 7441238057, author id 40625465, the maintainer's account; created
    2026-12-05T16:21:23Z; not edited when read at 2026-12-05T16:37:03Z: `updated_at` equals
    `created_at`; recorded by entry E4). It states that the effective time is 5 December
    2026, 19:00 SGT (UTC+08:00), i.e. 2026-12-05T11:00:00Z; that the instant is
    deliberately later than the comment's creation at 2026-12-05T10:52:40Z and the
    parenthetical "of posting" was imprecise; that the omitted year is 2026; and that it
    confirms the stated effective instant, changes no earlier record or counted opening,
    and does not enable admission. The amendment comment itself is unchanged.
    The clarification agrees with the reading above, so no correction entry is needed.

## 2. How to read this register

- **Attempt id `A<n>`** is assigned when the attempt is entered (§4.2). The number says
  nothing about order. Order is by opening time, then by the numeric GitHub id of the
  item that opened it (§4.3). An attempt's aliases are its proposal issue, its statement
  pull request, on admission the lemma id its file uses, and for a rehearsal the
  rehearsal record. An issue and its pull request are one attempt and use one slot.
- **Opening time** of a GitHub opening is the earliest GitHub `created_at` among the
  attempt's aliases, with that item's numeric GitHub id; a rehearsal's is its declared
  opening time (§4.6; ties, below). It does not depend on an "opened" event being returned
  and does not change if the title is later edited (§4.3, §4.4).
- **Opening identity** (section 4's column; the forms are this file's own convention,
  from §4.3 and §4.6). Exactly one of:
  - a GitHub opening: `github issue #<n>, id <numeric id>` or
    `github pull request #<n>, id <numeric id>`, optionally followed by `, node <node id>`.
    Its opening time is that item's `created_at`, written as a plain UTC time. Event ids
    are entered where GitHub returns them, otherwise `—`.
  - a rehearsal never on GitHub (§4.6): `local sha256 <64 lowercase hex digits>, no GitHub item`,
    the SHA-256 of its bytes as the maintainer declares them. Its opening time is the
    declared one, written `<UTC time> (declared)`. It has no GitHub id and no event ids
    (`—`); none is invented, and `0` is not used as one.
  - a rehearsal identified by commit and blob (§4.6): `git commit <hex>, blob <hex>, no GitHub item`
    (full 40- or 64-digit object ids), with a declared opening time as above, no GitHub id
    and no event ids.

  A rehearsal later proposed for real keeps its opening identity and opening time (§4.6);
  the continuation's issue or pull request is added to its aliases, with a transition
  recording the link.
- **Ties** (this file's own convention). Equal opening times are ordered by the opening
  item's numeric GitHub id only when both openings are GitHub openings. A tie involving a
  local or commit-and-blob opening is not ordered: every count-dependent decision it
  affects is `held (unresolved tie)` until a dated entry resolves it. No GitHub id is
  invented to order it.
- **Late processing.** An event processed late is entered with its own time and the time
  it was observed; order uses the event's own time (§4.3).
- **States** (§4.5): active `opened`, `statement-pr-open`, `awaiting-decision`,
  `held (<reason>)`; counted but not active `rehearsal (archival)`; terminal `admitted`,
  `declined (<reason>)`, `withdrawn`, `stale-closed`, `refused (<reason>)`, `over-cap`.
  Every transition is entered in section 5 with its time and the event it came from.
- **Entry ids `E<n>`** (this file's own convention; the amendment is silent) number the
  entries of section 3 in the order they were written, so that an attempt, a transition,
  a hold's resolution or a correction can cite one. They are not attempt ids.
- **Entry kinds** (this file's own convention): `scan` (a dated read and its result),
  `opening` and `transition` (sections 4 and 5), `hold` (the hold status at a version),
  `inventory` (a declared inventory, H1), `correction` (section 9), `note` (a dated
  observation that resolves nothing), and `policy`. A `policy` entry records a posted policy
  treatment that resolves a hold by treatment, not by evidence (for example the pilot
  amendment's one-time historical rule). It must cite the adopted amendment: its comment id,
  its author's numeric id, the SHA-256 of the captured text, and its effective instant
  (`effective <UTC time>`). The row records that posting; it does not itself enact a draft.
- **Records and views.** The entries (section 3), the opening rows (section 4, except
  their Aliases and State columns), the transitions (section 5), the scans (section 8)
  and the corrections (section 9) are records: once merged, they are never edited. Three
  kinds of column are current-state views: an attempt's Aliases and State (section 4) and
  a hold's Status, Entry and "What would resolve it, or how it was resolved" (section 6). A view changes only in the pull request that
  appends the dated record behind the change: a transition row for a state or a recorded
  alias or continuation, a resolving entry for a hold. The view is never the only record
  of a change; an attempt's State is the `To` state of its last transition, when it has
  one.
- **Times** are UTC, `YYYY-MM-DDTHH:MM:SSZ`, real calendar times. A declared opening time
  of a rehearsal is written `<UTC time> (declared)`.

## 3. Entries

| Entry | Written (UTC) | Kind | Summary |
|---|---|---|---|
| E1 | 2026-12-05T11:12:27Z | `note` | Day-one evidence as the amendment states it (§4.9): read-only on 2026-12-02 at about 23:45 +08:00, against `main` 99458038; items 1–292 (145 pull requests), no title starting `Proposal:`, no `proposal` label on any item, no `proposal` label event or proposal-like rename among 1,120 issue events, only `QPCP/Lemmas/.gitkeep` under `QPCP/Lemmas/` (in #92), no rehearsal draft found. Copied from the amendment, not re-derived here. |
| E2 | 2026-12-05T11:12:27Z | `scan` | Read-only re-read through the effective instant (section 8): items 1–314, all created before 2026-12-05T11:00:00Z; every item from #293 to #314 classified; no proposal-like item, label, label event, rename, file or comment found; no read failed. No attempt is entered from it. |
| E4 | 2026-12-05T16:37:03Z | `note` | The maintainer's clarification of the effective instant, comment 7441238057 on #160 (created 2026-12-05T16:21:23Z, not edited when read): 5 December 2026, 19:00 SGT = 2026-12-05T11:00:00Z, deliberately later than the posting; "of posting" imprecise; year 2026; it changes no earlier record or counted opening and enables nothing. It confirms the reading of section 1; it resolves no hold and enters no attempt. |
| E3 | 2026-12-05T11:12:27Z | `hold` | Hold status at this version (section 6): H2 resolved by E2; H1, H3 and H4 open. |
| E5 | 2026-12-20T17:20:00Z | `scan` | Read-only accounting through the cutoff 2026-12-20T16:59:00Z (section 8, "E5"): items 1–339, contiguous; every pull request's commits, files and head, and every head installed by a force push; no read failed. No attempt or counted rehearsal found. Twenty accessible items were not read (eighteen replaced heads, earlier versions of two comments) and are listed there. No attempt is entered from it. |
| E6 | 2026-12-20T17:20:00Z | `note` | The eight `rehearsal` search hits of E2 (#160, #168, #171, #173, #174, #176, #191, #297), each read in full: none contains a contributed statement or a rehearsal of statement admission; none is counted (section 8, "E5", and `admissions/pilot-activation/ACCOUNTING.md`). It resolves no hold. |
| E7 | 2026-12-20T22:55:00Z | `scan` | The twenty accessible items E5 did not read (section 8, "E7"), read through ten read-only GraphQL queries run on 2026-12-20 at about 22:48 UTC: the heads replaced by all nineteen force pushes, each fetched; and the complete edit history of comment 7253079001 on #170 and of comment 7253079256 on #173. No replaced head adds a file under `QPCP/Lemmas/` or carries a statement marker; no earlier comment version contains a statement. No attempt or counted rehearsal found; nothing was unavailable. It narrows H4 and resolves no hold. No attempt is entered from it. |
| E8 | 2026-12-20T23:20:18Z | `inventory` | The maintainer's own inventory declaration (H1), comment 7896554891 on #160 (https://github.com/qpcpconjecture/qpcp-proofs/issues/160#issuecomment-7896554891; author id 40625465, author association MEMBER; created 2026-12-20T23:18:31Z, not edited when captured: `updated_at` equals `created_at`; text SHA-256 8101df4c469bde2cbffff4969d3a6a83461f9597df29e0f8d08be80a71a8a6bc). Stated "as of 21 Dec, 2026, 7 am SGT" (2026-12-20T23:00:00Z). Intervals covered: up to the effective instant 2026-12-05T11:00:00Z, and from that instant to the reconciliation time 2026-12-20T16:59:00Z (the accounting cutoff), as the declaration names them. Scope as posted: work by the declarant and by the agents and accounts the declarant controls. Items: none; to the declarant's knowledge, no private or local contributed-statement proposal and no statement-admission rehearsal draft for either interval. Basis as posted: the declarant ran every session for the project; none was asked to draft a new statement for admission outside GitHub; the declarant knows of no local file containing one. Limits as posted: "a statement of my knowledge, not proof that nothing exists"; a later find is to be added with its original date. Entered as posted, unverified. Second comment 7897380151 on #160 (https://github.com/qpcpconjecture/qpcp-proofs/issues/160#issuecomment-7897380151; author id 40625465, author association MEMBER; created 2026-12-21T00:14:00Z, not edited when captured; text SHA-256 9b84e4b181ea37ed1369cf7e7e34121ceb1d1426342b2c0639160dd022f05296) repeats the declaration word for word, except that it is stated "as of 21 Dec, 2026, 8 am SGT" (2026-12-21T00:00:00Z) and differs in spacing. Third comment 7897465585 on #160 (https://github.com/qpcpconjecture/qpcp-proofs/issues/160#issuecomment-7897465585; author id 40625465, author association MEMBER; created 2026-12-21T00:19:01Z, not edited when captured; text SHA-256 fa126f224d4dad40f29154f31484431663e719af50daf3019a4639f157cf89c2) completes the two, as posted: accounts and agents covered: the declarant's GitHub account and every AI agent session the declarant has run for the project, on the declarant's own computer; what was checked: what those sessions were asked to do, with the stated limit that local folders were not searched file by file; timing: both declarations are confirmed as of the time the third comment was posted (2026-12-21T00:19:01Z); later discoveries: to be added with their original date and, where the file still exists, the SHA-256 of its bytes; after the cutoff: the period after 2026-12-20T16:59:00Z is left to a separate closing update. The first two comments were rechecked unedited at the same time (no edit history; text SHA-256 unchanged). It adds no attempt and resolves H1 (section 6). |
| E9 | 2026-12-21T12:55:43Z | `policy` | The adopted pilot amendment, comment 7912557648 on #160 (https://github.com/qpcpconjecture/qpcp-proofs/issues/160#issuecomment-7912557648; author id 40625465, author association MEMBER; created 2026-12-21T12:50:52Z, not edited when captured: `updated_at` equals `created_at`; text SHA-256 fda9ea8f4bef043e2e8f7a4dc3d7d50770065f244008457c7e17e93162e72413, 23,910 bytes), posted 2026-12-21T12:50:52Z, effective 2026-12-21T12:50:52Z (its own posting time, as it states). It adopts all seven replacements of its P1, none struck, and the historical rule of its P11. Disposition under P11: for the interval before 2026-12-20T16:59:00Z, the residual categories P11 names after the reads of E5 and E7 (deleted comments, review comments and reviews; issues or pull requests deleted or transferred out; earlier versions of edited bodies and comments not retrieved, other than the two read in E7; commit objects no longer served, of which none was found) give no provisional counted opening. It resolves H3 and H4 by that treatment, not by evidence, and does not establish that nothing else was opened. Posting it enabled nothing: admission stays off until the dated enabling decision. The adopted text is the comment; `admissions/pilot-activation/AMENDMENT.md` is the earlier draft. |
| E10 | 2026-12-21T13:07:09Z | `scan` | Closing update from 2026-12-20T16:59:00Z to 2026-12-21T12:53:50Z (section 8, "E10"). Public openings, read-only on 2026-12-21 from 12:57:03Z to 13:06:37Z: items updated since the cutoff #160 and #338–#341; created in the interval only #340 and #341, both from the maintainer's account, neither adding a file under `QPCP/Lemmas/`; no force push, no review comment, ten issue comments (none edited, none with a statement marker); every earlier version of the edited pull request descriptions read through one read-only GraphQL query. Private and local work for the interval: the maintainer's own inventory declaration, comment 7912633925 on #160 (https://github.com/qpcpconjecture/qpcp-proofs/issues/160#issuecomment-7912633925; author id 40625465; created 2026-12-21T12:53:50Z, not edited when captured; text SHA-256 e80aa5a6d0fe3c0e8405d12b1408ae1d39cdbcaa1f716cf188f7ea95a12bd21e), which declares no item to its knowledge and states its basis and limits. No attempt or counted rehearsal found. The interval after 2026-12-21T12:53:50Z needs a final read before enabling. |
| E11 | 2026-12-21T13:07:09Z | `hold` | Hold status and count view after E10: H1 resolved by E8, H2 by E2, H3 and H4 by E9 (by treatment, uncertainty kept); accounted openings through 2026-12-21T12:53:50Z: 0 (section 7). |

## 4. Attempts

Opening entries (§4.3). Columns: attempt; its opening entry; aliases (kind, number,
numeric id); account (login, numeric id); opening time; opening identity (section 2: a
GitHub opening with its numeric id, or a rehearsal's SHA-256 or commit and blob with no
GitHub id); event ids where GitHub returns them; title as opened; statement as first
proposed (blob or SHA-256); program named; current state (a view, section 2).

| Attempt | Entry | Aliases | Account | Opening time (UTC) | Opening identity | Event ids | Title as opened | Statement as first proposed | Program named | State |
|---|---|---|---|---|---|---|---|---|---|---|

None found by this scan (entry E2).

This is not a declaration that there were none (§4.9: "The register does not declare
zero attempts. A search that found nothing establishes nothing beyond itself."). H1 is
resolved by E8, within its stated knowledge and basis; H3 and H4 by E9, by the treatment of P11 and not by
evidence (section 6). The interval from 2026-12-20T16:59:00Z to 2026-12-21T12:53:50Z is E10's.

## 5. State transitions

| Entry | Attempt | From | To | Event (kind, id, time UTC) | Observed (UTC) | Note |
|---|---|---|---|---|---|---|

None.

## 6. Holds

From §4.9. A hold is `resolved` only by citing the register entry that resolves it;
otherwise it is `open` and says what would resolve it. While any hold is open, every
eligibility decision that depends on the count is held.

| Hold | What it covers | Status | Entry | What would resolve it, or how it was resolved |
|---|---|---|---|---|
| H1 | The maintainer's declared inventory of private or local rehearsal drafts and any other proposal-like work not on GitHub, each with the SHA-256 of its bytes and its opening date. | `resolved` | E8 | Resolved by E8, the maintainer's own dated declaration, within its stated knowledge and basis: no item declared for either interval (up to 2026-12-05T11:00:00Z; from then to 2026-12-20T16:59:00Z). It is a statement of knowledge, not proof that nothing exists. A later discovery is appended with its discovery time and its original opening time. Openings after 2026-12-20T16:59:00Z are for the closing update. |
| H2 | Openings between the day-one scan (2026-12-02, items 1–292) and the effective instant. | `resolved` | E2 | Resolved by E2, once this version merges: the item list was read at 2026-12-05T11:01:02Z, after the instant; every item #293–#314 (all created before the instant; none from 11:00:00Z to the read) was classified in section 8; no read failed. What E2 cannot see within that interval belongs to H1 (private work), H3 (deleted, transferred or edited items) and H4 (unlisted contents), which stay open. |
| H3 | Deleted, transferred or edited openings. It is not established that the issue-events API returns events for a deleted issue, nor that the repository event listing is complete. | `resolved` | E9 | Resolved by E9, the treatment of the adopted amendment's P11, not by evidence. Residual uncertainty kept: deleted items and events are not shown to be absent; contiguous numbering 1–339 is evidence, not proof. |
| H4 | Unlisted contents: pull request branch contents beyond the file listings read (including earlier heads of force-pushed pull requests), and draft statements posted only as comments, including earlier versions of edited or deleted comments. | `resolved` | E9 | Resolved by E9, the treatment of the adopted amendment's P11, not by evidence. The twenty items E5 left unread were read by E7, so nothing accessible before the cutoff is left to it. Residual uncertainty kept: deleted comments and reviews are returned by none of the interfaces checked, and unretrieved earlier versions of edited bodies and comments stay unknown. |

## 7. Count

Accounted openings under the pilot amendment's historical rule (P11, E9), through 2026-12-21T12:53:50Z (E10): 0,
from the reads of E5, E7 and E10 and the declarations of E8 and E10, which declare no item. Remaining slots: 10.
This is an accounted total under that rule, not a verified total. The ten do not refill: refused, withdrawn,
archival and over-cap attempts keep their slots. A later discovery is appended with its original opening time and
changes this figure; the interval after 2026-12-21T12:53:50Z is read again before enabling (E11).

## 8. Scans

### E2: re-read through the effective instant

**Method.** Read-only: `gh api` GET calls and `git ls-remote` on a fresh clone; nothing
was written to GitHub. Pattern tests are lexical.

| Read | Time (UTC) |
|---|---|
| `main` (`git ls-remote`) before | `0e6854253e5d36394e501a8055f73972a7a08606` |
| Item list, `issues?state=all`, paginated | 2026-12-05T11:01:02Z |
| Issue events, `issues/events`, paginated | 2026-12-05T11:01:07Z |
| Issue comments, `issues/comments`, paginated | 2026-12-05T11:01:19Z |
| Pull request review comments, `pulls/comments` | 2026-12-05T11:01:23Z |
| File listings and reviews of every pull request | 2026-12-05T11:01:23Z to 11:04:32Z |
| Pull request heads (`pulls/<n>`) | 2026-12-05T11:04:32Z to 11:05:59Z |
| Search API | 2026-12-05T11:05:59Z |
| End; `main` after | 2026-12-05T11:06:03Z; `0e6854253e5d36394e501a8055f73972a7a08606`, unchanged |

The local clock agreed with GitHub's `Date` header to within one second (checked at
2026-12-05T10:58:30Z).

**Coverage.** Everything GitHub returned up to the reads above, which began after the
effective instant; so every item, event and comment created up to 2026-12-05T11:00:00Z
and still returned is covered. The tree read is `main` at `0e68542` (the merge of #283,
committed 2026-12-05T06:30:05Z), unchanged through the scan.

**Results.**

1. **Items.** 314 items, numbers 1–314, contiguous: 147 issues and 167 pull requests.
   The latest was created at 2026-12-05T08:56:43Z (#314). None was created at or after
   10:52:40Z, so none in the interval between the comment and the instant, and none
   between the instant and the read.
   - No title starts with "Proposal" (case-insensitive). The one near match is #262,
     "Proposals are "proposed, not admitted"; …", a display pull request from the
     maintainer's account.
   - Openers by numeric id: 40625465 (the maintainer's account) 257 items;
     `vincent97198` (31513765) 52 pull requests, all titled `Prove S…`;
     `ApoorvaKatragadda` (84180901) 5 pull requests, four titled `Prove S…` and #185,
     two `research/checks/*.md` calibration files.
2. **Items since the day-one scan, #293–#314** (number, numeric id, opener id, created):

   | Item | Numeric id | Opener id | Created (UTC) | Classification |
   |---|---|---|---|---|
   | #293 | 6749235607 | 40625465 | 2026-12-02T16:07:52Z | maintainer pull request; not an attempt (§1) |
   | #294 | 6749916784 | 40625465 | 2026-12-02T16:41:29Z | maintainer pull request; not an attempt (§1) |
   | #295 | 6750318573 | 40625465 | 2026-12-02T17:02:06Z | maintainer pull request; not an attempt (§1) |
   | #296 | 6751835900 | 40625465 | 2026-12-02T18:30:29Z | maintainer pull request; not an attempt (§1) |
   | #297 | 6767284797 | 40625465 | 2026-12-03T11:22:30Z | maintainer pull request; not an attempt (§1) |
   | #298 | 6767291093 | 40625465 | 2026-12-03T11:22:51Z | maintainer pull request; not an attempt (§1) |
   | #299 | 6781897202 | 40625465 | 2026-12-04T00:49:30Z | maintainer pull request; not an attempt (§1) |
   | #300 | 6789133604 | 31513765 | 2026-12-04T09:33:07Z | proof of S108; one file, `QPCP/Proofs/S108.lean`; not a statement |
   | #301 | 6789137375 | 31513765 | 2026-12-04T09:33:21Z | proof of S109; one file, `QPCP/Proofs/S109.lean`; not a statement |
   | #302 | 6789141101 | 31513765 | 2026-12-04T09:33:35Z | proof of S110; one file, `QPCP/Proofs/S110.lean`; not a statement |
   | #303 | 6789144923 | 31513765 | 2026-12-04T09:33:48Z | proof of S111; one file, `QPCP/Proofs/S111.lean`; not a statement |
   | #304 | 6789148677 | 31513765 | 2026-12-04T09:34:01Z | proof of S112; one file, `QPCP/Proofs/S112.lean`; not a statement |
   | #305 | 6789751179 | 31513765 | 2026-12-04T10:09:54Z | proof of S037; one file, `QPCP/Proofs/S037.lean`; not a statement |
   | #306 | 6789754731 | 31513765 | 2026-12-04T10:10:07Z | proof of S043; one file, `QPCP/Proofs/S043.lean`; not a statement |
   | #307 | 6789758105 | 31513765 | 2026-12-04T10:10:20Z | proof of S055; one file, `QPCP/Proofs/S055.lean`; not a statement |
   | #308 | 6790075603 | 31513765 | 2026-12-04T10:28:58Z | proof of S047; one file, `QPCP/Proofs/S047.lean`; not a statement |
   | #309 | 6790079242 | 31513765 | 2026-12-04T10:29:11Z | proof of S048; one file, `QPCP/Proofs/S048.lean`; not a statement |
   | #310 | 6790082917 | 31513765 | 2026-12-04T10:29:24Z | proof of S101; one file, `QPCP/Proofs/S101.lean`; not a statement |
   | #311 | 6790251559 | 31513765 | 2026-12-04T10:39:50Z | proof of S057; one file, `QPCP/Proofs/S057.lean`; not a statement |
   | #312 | 6806478503 | 40625465 | 2026-12-05T04:10:12Z | maintainer pull request; not an attempt (§1) |
   | #313 | 6808147347 | 40625465 | 2026-12-05T07:07:51Z | maintainer pull request; not an attempt (§1) |
   | #314 | 6809306361 | 40625465 | 2026-12-05T08:56:43Z | maintainer pull request; not an attempt (§1) |

3. **The `proposal` label** is on no item, and no `labeled` or `unlabeled` event names it.
4. **Issue events.** 1,319 events, 2026-11-23T23:57:23Z to 2026-12-05T07:31:02Z; none
   from 07:31:02Z to the read, so none in 10:52:40Z–11:00:00Z. Five `renamed` events
   (#312, #218, #169, #121, #129), none to or from a proposal-like title. Issues #180
   and #226 and pull requests #313 and #314 have no event in the listing (an opening is
   not returned as an issue event).
5. **Pull request file listings.** All 167 pull requests, 908 file entries, each listing
   matching the pull request's `changed_files`; none failed. The only path under
   `QPCP/Lemmas/` is `QPCP/Lemmas/.gitkeep`, added in #92. No path names a rehearsal.
6. **The tree at `0e68542`.** `QPCP/Lemmas/` holds only `.gitkeep`. `research/` holds
   `checks/product-states-2-C1.md`, `checks/product-states-2-C3.md`,
   `map/product-states.md` and `notes/N1.md`: calibration checks and research notes,
   none a statement or a rehearsal draft, none with a `PLAIN:` or `PROGRAM:` line.
   `admissions/` holds the `S<N>.md` records of maintainer-admitted steps (section 10).
7. **Comments and reviews.** 325 issue comments (the maintainer's account 132,
   `github-actions[bot]` 109, `vincent97198` 82, `ApoorvaKatragadda` 1, `LikC1606`
   (176368005) 1), 0 review comments, and 1 review (#156, the maintainer's account).
   The only comment created since the earlier scan (2026-12-05T08:17:30Z) is the
   amendment itself, 7436767460, at 10:52:40Z; none was created at or after the
   instant before the read. No comment from another account has been edited
   (`updated_at` equals `created_at`). Every comment not from the maintainer's account,
   and the bodies of the 57 items other accounts opened, were tested against
   `PLAIN:`, `PROGRAM:`, `QPCP.Lemma`, `QPCP.Lemmas.`, `def L<digits>`,
   `QPCP/Lemmas/L<digits>` and a line starting `Proposal`: no match.
8. **Search API** (supporting only; it depends on GitHub's index). `PLAIN in:body,comments`
   33 hits, `PROGRAM in:body,comments` 24, `"QPCP/Lemmas"` 10, `rehearsal` 8,
   `Proposal in:title` 5, `label:proposal` 0; every hit is an item the maintainer's
   account opened.

**Limits.**
- Private work and drafts never on GitHub are not visible (H1).
- Deleted or transferred items, and complete event history, are not established (H3).
- Only each pull request's final file listing was read. Earlier heads of the eight
  force-pushed pull requests and branch contents outside a listing were not (H4).
- Comments are read as they stand; earlier versions and deleted comments are not
  visible (H4).
- The pattern test is lexical: a statement written without those markers would not match.
- Bodies and comments from the maintainer's account were not pattern-tested (its
  accounts do not propose, §1). Search hits were classified by opener only: the eight
  `rehearsal` hits are #160, #168, #171, #173, #174, #176, #191 and #297, all opened by
  the maintainer's account.
- A newest-item read at 2026-12-05T11:12:16Z still returned #314 as the latest item,
  and `main` was still `0e68542`. That read is outside E2's coverage and enters nothing.
- Forks are read only through pull requests opened from them.
- Coverage ends at the reads above. Events after them are for the next register entry.

### E5: accounting through the cutoff 2026-12-20T16:59:00Z

**Method.** Read-only: 761 `gh api` GET calls from 2026-12-20T16:59:57Z to 17:07:48Z, and `git fetch` of every pull
request head and of every commit an event names; nothing was written to GitHub. `main` was
`d6c42a81e574a6a22d348575773584425cee6fb5` before and after. The cutoff was moved from a planned 17:00:00Z to
16:59:00Z so that it precedes every read; nothing read falls between the two. GraphQL was not used.

**Coverage and results.** In full in `admissions/pilot-activation/ACCOUNTING.md`. In brief:
- 339 items, numbers 1–339, contiguous; 183 pull requests. Every commit list and file listing equals the pull
  request's own count, and every listed commit was fetched.
- 1,417 issue events: no `proposal` label event; no transfer, deletion or conversion. 338 comments, 0 review
  comments, 1 review. In the comments read, none from another account shows an edit, and none has a statement marker.
- In the commits examined, the only path added under `QPCP/Lemmas/` is `.gitkeep` (#92). Statement markers in commits not on `main`
  occur only in the project's own tooling, documentation and test fixtures, in pull requests from the maintainer's
  account.
- Items #315–#339, all from the maintainer's account, are not attempts (§1).
- The eight `rehearsal` hits are classified in the accounting file: none is counted (E6).

**Unread accessible items** (they are not "unavailable"; they hold whatever depends on them): the heads replaced
by eighteen of the nineteen force pushes on #183, #184, #218, #231, #278, #286, #294 and #296 (the head each
push installed was read); and the earlier versions of comments 7253079001 (#170) and 7253079256 (#173), both
from the maintainer's account.

**Limits.** Private work never on GitHub is H1's. Deleted comments and reviews are returned by none of the interfaces read. The
pattern test is lexical.

**Earlier scans.** The amendment's own day-one scan (E1) stands as dated evidence. A
read-only scan of the same kind on 2026-12-05 at 08:17:30Z–08:23:36Z (items 1–313,
against the same `main`) found nothing proposal-like; it preceded the posting and is
superseded for coverage by E2, not by any change to its results.

### E7: the twenty items E5 did not read

**Method.** Read-only. Ten GraphQL queries, run on 2026-12-20 at about 22:48 UTC, returned the force-push events
(`HeadRefForcePushedEvent`: time, replaced head, installed head) of #183, #184, #218, #231, #278, #286, #294 and
#296, and the comment edit histories (`userContentEdits`) of #170 and #173. Every page was complete and no read
failed. Each replaced head was then fetched with `git fetch origin <commit>`. Nothing was written to GitHub.

**Replaced heads.** Nineteen events, each matched to E5's event by its installed head and time: #183 (4), #184 (4),
#218 (1), #231 (5), #278 (1), #286 (1), #294 (1) and #296 (2, one already recovered in E5). All nineteen replaced
heads were fetched; GitHub still serves every one. Each was read against its merge base with `main` (paths
changed, added lines of every commit not on `main`):
- every tree holds only `QPCP/Lemmas/.gitkeep` under `QPCP/Lemmas/`, and none adds or changes a file there or a
  `.lean` file;
- each changes the project's own workflows, scripts, tests, site pages or archive files;
- no commit reachable from them and not on `main` adds a line with a statement marker.

**Earlier comment versions.** Each comment has two edit records, the complete history. The first is the original
text, recorded at the comment's creation; the only later edit prepends a correction note and keeps the original
text below it, unchanged. Neither version of either comment contains a contributed statement or a rehearsal of
statement admission. Nothing the classification of #173 in E6 relies on differs between the versions, and neither
bears on H1.

**Result.** No attempt or counted rehearsal found. Of the twenty items E5 listed as unread before its cutoff,
none remains unread and none was unavailable; this says nothing about items outside that list or after the
cutoff, which the closing update covers. What none of the interfaces read returns (deleted comments, review
comments and reviews), what the reads did not retrieve, and private work (H1) are unchanged. The force-push events
are tabulated once, by pull request and event, with the head before and after each push, in
`admissions/pilot-activation/ACCOUNTING.md`.

**Status of this entry.** E7 was written on the branch that carries the activation package and becomes a record on
`main` only when that branch merges. It is an observation, not an enabling act, and it adopts no count.

### E10: closing update from the cutoff 2026-12-20T16:59:00Z to 2026-12-21T12:53:50Z

**Interval.** From the P11 cutoff, which is not moved, to 2026-12-21T12:53:50Z, the posting time of the maintainer's
closing inventory declaration (the end of what that declaration covers). The public reads ran later and cover more.

**Method.** Read-only, on 2026-12-21 from 12:57:03Z to 13:06:37Z: `gh api` GET calls for the items updated since the
cutoff, the issue comments and review comments since the cutoff, and the repository's issue events since the cutoff,
each paginated to its end; each pull request's files, commits and reviews for #338–#341, compared with the counts it
reports; and one read-only GraphQL query for the description edit histories (`userContentEdits`) of #160 and
#338–#341. `main` was `c1ff9dc84bd1c36a4a594adb5acebba284ef27c1` before and after. Nothing was written to GitHub.

**Results.**
- Items updated since the cutoff: #160, #338, #339, #340 and #341. Created in the interval: #340 and #341 only, pull
  requests from the maintainer's account (the activation package; the site and archive). No later item exists.
- No file under `QPCP/Lemmas/` in any of the four pull requests; all four are merged, so every commit they name is on
  `main`. Statement markers in their patches occur only in the project's own tooling, tests and rule text.
- 25 issue events: no `proposal` label event, no transfer or deletion, no force push; the four renames are the
  maintainer's retitles of #338, #339 and #340. No review comment and no review.
- Ten issue comments, all on #160 and none edited: the declarations of E8 and of the pilot's proposer and reviewer,
  the adopted amendment (E9) and the closing inventory declaration. None carries a contributed statement.
- The edited descriptions of #338, #339 and #340: every version was returned, and none carries a statement marker.

**Private and local work.** The maintainer's own declaration, [comment 7912633925](https://github.com/qpcpconjecture/qpcp-proofs/issues/160#issuecomment-7912633925) (author id 40625465,
created 2026-12-21T12:53:50Z, unedited when captured, text SHA-256
`e80aa5a6d0fe3c0e8405d12b1408ae1d39cdbcaa1f716cf188f7ea95a12bd21e`): to the declarant's knowledge, no private or
local contributed-statement proposal and no statement-admission rehearsal draft for the interval, covering the
declarant's GitHub account and the agent sessions run for this project on the declarant's own computer. Its stated
basis and limits are part of it: not every local folder was searched file by file.

**Result.** No attempt or counted rehearsal found in the interval. What none of the interfaces read returns (deleted
comments, review comments and reviews) is not shown to be absent. The interval after 2026-12-21T12:53:50Z is not
covered here: a final read before the enabling decision covers it.

## 9. Corrections

| Entry | Date (UTC) | Corrects entry | Correction | Reason |
|---|---|---|---|---|

None.

## 10. Outside this route

The founding steps with records `admissions/S<N>.md` were admitted by the maintainer's
own pull requests. By amendment §1 they are outside this route, are not attempts, and
use none of the ten slots. They are not listed here: the amendment says what the register
holds (attempts, the day-one evidence and the declared inventory, §4.2–§4.9) and does not
include non-attempts, and their records are already the `admissions/S<N>.md` files that
`tests/test_admissions.py` checks.

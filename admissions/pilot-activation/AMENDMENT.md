# Draft: the pilot amendment, revised for activation (kept as history)

**Adopted text.** The amendment was adopted as posted: [comment 7912557648 on #160](https://github.com/qpcpconjecture/qpcp-proofs/issues/160#issuecomment-7912557648), created 2026-12-21T12:50:52Z, text
SHA-256 `fda9ea8f4bef043e2e8f7a4dc3d7d50770065f244008457c7e17e93162e72413` (register E9). That comment is the record. The
posted text adopts all seven P1 replacements, names the replacement admitter in P13 and corrects P9 item 4; this
draft below is unchanged. Pilot status: policy adopted; admission remains off pending the dated enabling decision.

**Status.** Prepared; not enabled until the dated enabling decision. This is the text the maintainer would post on
#160, from the maintainer's own account. Nothing in it is in force until it is posted, and posting it enables
nothing (P9).

**Blanks.** Marked «BLANK: …». The maintainer fills each one, or strikes the item, before posting. No blank is
filled on anyone's behalf.

**What changed from the 19 December draft.**
- P5: it selects the program `gap`, and the ten are called an accounted total.
- P6: maintainer-origin proposals use the manual capture of P12.
- P9: the register, declaration and capture prerequisites.
- P11 (new): the one-time historical treatment.
- P12 (new): the manual capture.
- P1 item 7 (new): the §4.8 bullet that excludes maintainer accounts, replaced by P5 and P12.
- P13 (new): recusal and the replacement admitter (§6.7, kept), with a proposed replacement admitter.

What stays unchanged:
- ten cumulative attempts, with no refill;
- one active attempt per account;
- hand merges by the maintainer;
- the weaker-assurance labels of P6 and P7;
- no specialist review exists or is claimed.

---

## Amendment: an agent-reviewed route for contributed statements (pilot)

**Drafted 18 December 2026 and revised 21 December 2026 for activation. Adopted «BLANK: the maintainer's adoption date». Effective from «BLANK: date, time and time zone of posting».**

- **Governs:** events at or after that instant, and only those.
- **Builds on:** "Amendment: a manual admission route for contributed statements" (#160, comment 7436767460,
  effective 2026-12-05T11:00:00Z; "the 5 December amendment").
- **Not retroactive:** nothing earlier is edited, and no earlier record changes meaning.
- **Posting this comment enables nothing.** Admission stays off until the separate dated enabling comment of the
  5 December amendment §10 is posted, and that comment links the prerequisites in P9 below. Until then every text
  that depends on it says: prepared; not enabled until the dated enabling decision.
- **Adopted replacements.** By posting this comment the maintainer adopts each replacement in P1, including the
  drafting inferences (items 1, 2, 5, 6 and 7), and the historical rule of P11. «BLANK: the maintainer strikes any
  item not adopted before posting.» Striking an item is a change of substance, not an edit: the old rule it names
  stays, and the dependent text must be revised before posting (for example, striking item 3 or 7 leaves
  maintainer-origin proposals excluded, and P5, P12 and P13 must then go).

### P1. What this replaces, by name

**Basis of each item.**
- Items 3 and 4 carry out the maintainer's decisions of 18 December 2026.
- Items 1, 2, 5, 6 and 7 are drafting inferences: they are what P3, P2, P4 and P5 need in order to work (item 7 is
  item 3's consequence in §4.8). The maintainer should confirm or strike each one before posting.

The following lines of the 5 December amendment no longer govern this route. Every other part of it stays,
including §3 caps, §4 register (except the one §4.8 bullet of item 7), §5 prerequisites, §6 decision record and
merge (with §6.7 as P13 applies it), §7 and §8.

1. **§1, "Agent reviews posted on a pull request are advice only. They confer no review class."**
   - An approval meeting P3 is the route's review.
   - It confers the class in P6, and nothing more.
2. **§1, "The admitted class … is never called agent-reviewed or account-separated agent-reviewed."**
   - A statement admitted on this route is **agent-reviewed** (P6).
   - Statements admitted on the 5 December route keep their own class. They are never reclassified.
3. **§1, "My accounts do not propose (corrections §11)", and the same item in §2 "What stays".**
   - Replaced by P5: maintainer-origin proposals are allowed only with a P3 approval from a reviewer whose declared
     operator is not the maintainer.
   - They count within the same allowance.
4. **§2 "What stays", "no widening without a recorded review by an identified qualified person, and the written
   review of the first ten (revised §16, corrections §16)", insofar as it concerns the first ten.**
   - The written review of the first ten is replaced by the agent audit of P7.
   - **No specialist review exists or is claimed** for any statement on this route.
   - The qualified-person requirement for widening any cap (§3, last line) is unchanged. This amendment widens
     nothing.
5. **§2, items 1 and 2 of the maintainer decisions** (who may review; the reviewer's model). Replaced by the
   registry of P2.
6. **§5.5, "Non-vacuity search (V): not implemented, not run."** Replaced by the kernel-checked witness of P4.
   - The admitter's written assessment stays required in addition.
   - §5.4 (duplicate screen) is unchanged.
7. **§4.8, "Only an active attempt meeting all of the following may be considered", its bullet "it is not from a
   maintainer account".**
   - Replaced by the eligibility of P5 (a maintainer-origin attempt needs a P3 approval from a reviewer whose
     declared operator is not the maintainer, and counts within the ten) and P12 (it is assessed only through a
     manual capture).
   - Every other condition of that §4.8 list stays: among the first ten counted openings, in the selected program,
     no register hold. The one-active rule, the cap and the pre-enabling hold of §4.8 are unchanged.
   - Its decision is made under P13: the maintainer is recused from a maintainer-origin attempt.

### P2. Registry

- **File and owner:** `admissions/agent-review/registry.json` on main, maintainer-managed. It changes only by a
  reviewed maintainer pull request.
- **Listing:** a registration decision, never self-enrolment. It grants no merge authority.
- **Reviewer entries:**
  - numeric GitHub id and current login;
  - stable declared operator;
  - agent and model declaration;
  - effective instant;
  - state: active, or revoked with its instant;
  - whether the declared operator is the maintainer.
- **Proposer entries:** the same operator declaration.
- **Shared control:** known shared control between operators is recorded.
- **Unverified:** every declaration is recorded as declared and is **unverified**.
- **Holds and disqualifications:**
  - a missing or conflicting declaration holds the proposal;
  - known shared control, the same operator or the same account disqualifies the approval.
- **Authority:** the registry file on main when the approval was given decides, never a copy the proposal changed.
- **Scope:** model-family difference is provenance only. It is not required, and it is not proof of independence.
- **Initial state:** shipped empty.

### P3. One eligible approval

- **One approval suffices.** It must come from an active reviewer, listed and effective at the review instant, with
  no disqualification.
- **What it is bound to:** one review record per decision (P8).
- **Bare approvals fail:**
  - a bare approval, or one with empty or placeholder headings, fails;
  - a dismissed or withdrawn approval, a relevant change to any bound input, or loss of eligibility ends reliance
    until reassessed.
- **The maintainer still merges by hand** (§6), after the §5.9 re-read.
- **Who merges:** whoever merges publishes the reviewed decision. They do not substitute their own approval for it.

### P4. Witness

- **Shape:** for a statement of the form ∀ x, H x → C x, a closed theorem `QPCP.Witness.L<N>` of exactly
  ∃ (x₁ : T₁), …, ∃ (xₙ : Tₙ), True. The statement's binders and hypotheses are taken in order, and all are satisfied
  together.
- **How it is checked:**
  - it runs through the existing isolated compile, replay, export, canonical form and nanoda path
    (`sandbox_verify.py witness`);
  - the type is derived by trusted code from the statement's verified export.
- **What is refused:**
  - extra premises;
  - separate examples;
  - reference to the statement or to its proof or refutation;
  - sorry or any non-permitted axiom;
  - statements that are not a top-level ∀, or whose conclusion is False.
- **No merge credentials:** no step runs with merge credentials.
- **Binding:** the witness is a hash-bound review artifact, never a file of the record.
- **What it establishes:** one feasible case only. It does not establish truth, non-triviality, usefulness or
  fidelity.
- **Cases recorded:** the empty, zero and boundary behaviour, and a substantive case.
- **No witness:** the attempt is held. A search failure is unknown, never a proof of inconsistency.

### P5. Allowance, program and scope

- **Allowance:** the existing allowance (§3) is unchanged.
  - Ten cumulative attempts, global, with history kept and not reset. **The allowance does not refill:** a held,
    rejected, withdrawn, superseded or reverted attempt still counts, and no later decision restores a slot.
  - One selected program: **gap** ("Manipulating the promise gap"). This amendment selects it; the enabling comment
    names it again.
  - The ten are an **accounted** total: openings are counted under the register's rules and, for the defined
    historical interval, under P11. It is not a verified total.
  - One active attempt per account.
  - There is no forty-statement or five-per-proposer cap.
- **Maintainer-origin proposals:** allowed only with a P3 approval from a reviewer whose declared operator is not
  the maintainer. They count within the ten.
  - They are never relabelled founding.
  - A second maintainer-controlled account, agent or model is never a reviewer for them.
  - If no such reviewer exists, the proposal waits.
- **Out of scope:**
  - new definitions;
  - dependencies on unadmitted or other contributed statements;
  - automatic merging of statements;
  - any change to the proof merger.

### P6. Class, label and counts

- **Label:** "Agent-reviewed statement; operator separation declared, unverified; no specialist review.", with a
  link to the record.
- **Internal reviews:** a maintainer-operated reviewer is shown as internal.
- **Separate fields and counts:** origin, review class and proof verdict are separate fields and counts. There is a
  separate subtotal for agent-reviewed statements.
- **No retroactive class:** founding and maintainer-admitted steps never take this class.
- **Never shown as reviewed:** a missing, invalid, held, stale, reassess, suspended, disputed or superseded record.
- **Classification shown:** exercise, library application or program target, and whether a substantive instance
  was assessed in prose, is not applicable or is unknown (a kernel-checked substantive instance is disabled in this
  pilot: a feasibility receipt does not bind a strengthened statement); an accepted feasibility witness alone is
  shown as feasibility only. A valid review is shown with what it rests on: captured evidence and the recorded
  final reread.
- **Maintainer-origin proposals:** assessed only through the manual capture of P12; without it they are held.
- **Labels and merges:** no label (including `human-reviewed`) and no merge upgrades the class.
- **History:** historical verdicts stay visible when a step is retired.

### P7. Agent audit of the first ten: an explicit weaker assurance (replaces the qualified-person first-ten review)

- **Weaker assurance, stated as such:** this audit is weaker than the review by an identified qualified person that it
  replaces. Wherever the audit is cited it is labelled "agent audit by a third declared operator; no specialist
  review", and no page calls it a review of the mathematics.
- **Who audits:** an agent audit of the first ten attempts on this route, by an operator different from both
  proposer and reviewer of each audited attempt. It is declared in the registry, with its separation unverified.
- **What it records:**
  - errors, abstentions, duplicate decisions, repairs and holds;
  - whether each record's bindings, witness and classification hold.
- **Result:** published as a dated record.
- **Policy change:** this replaces review by an identified qualified person for the first ten. **No specialist
  review exists.**
- **Widening and automation:** any widening of caps, any second program, and any automated admission of
  statements still needs the review of an identified qualified person (§3). The agent audit never substitutes for it.

### P8. Review record

- **When:** one per decision, posted before the merge (§6.1).
- **What it binds:**
  - the pull request, head, statement blob and base;
  - the toolchain, Mathlib and checker versions, and the check run and attempt;
  - the full trusted kernel rendering, and its SHA-256; a rendering over the supported limit, or not confirmed complete,
    holds admission (a truncated preview is for display only);
  - the PLAIN and PROGRAM lines, copied exactly;
  - the witness verdict and hashes, with the boundary and substantive cases;
  - the search scope, versions, limits, result and artifact hash ("no match" is not novelty);
  - the source provenance: PDF SHA-256, version, page locators, the relation (full claim, part, special case,
    core, consequence or conditional statement), every changed hypothesis explained, and the prose-proof status;
  - the intended use in the program, conflicts and reasons;
  - the review-time registry: its blob and the main commit that supplied it; that registry, read from Git, must itself
    authorize the approval (a later registry may record a revocation, never supply a missing authority); the policy version;
  - every permitted maintainer module (Defs, Qudit, Promise, Statements), the toolchain and the manifest, whatever the
    statement's import line says;
  - the reviewer and proposer identities, the GitHub review id, the APPROVED state, the instant, and the body and
    evidence digests.
- **Schema:** `qpcp-agent-review-record/2`, checked by `scripts/agent_review.py`.
- **Evidence:** captured by the maintainer under `CAPTURE.md` (five steps, ending with the final reread). A decision rests on
  that captured evidence and the maintainer's final reread as recorded, not on a continuous check of current GitHub state.
- **Errors:** corrected by a new dated record, never by editing.

### P9. Before enabling (in addition to §10 of the 5 December amendment)

1. This amendment is posted.
2. The registry is populated by reviewed maintainer pull requests.
3. **gap** is named in the dated program selection.
4. The public texts agree; see the reconciliation table below.
5. The witness, record, registry and display checks pass on the enabling base.
6. The register records this amendment by a new dated entry, resolves H1 by the maintainer's own declaration and
   H3 and H4 by the treatment of P11, and states the accounted count and the remaining slots.
7. The reviewer's and the proposer's own dated declarations are linked from the registry change.
8. For a maintainer-origin proposal: the manual capture of P12 has had one real Linux success through CI.
9. For a maintainer-origin proposal: a replacement admitter is named and authorized under P13, with their own dated
   agreement linked.

---

### P10. When reliance is suspended (checked by `agent_review.py`, offline, at every feed build)

A decision is relied on only while it is `valid`. Each event below changes the displayed state; none deletes history.

| Event | State | Effect |
|---|---|---|
| no record, or the policy is not yet effective (registry `policy` null) | missing / held | not shown as reviewed |
| evidence (preview artifact, witness result, approval receipt, predecessor) not captured, or the rendering not complete | held | not shown; the decision waits for the evidence |
| evidence present but contradicting the record, or Git disagreeing with its head, base, versions or registry version | invalid | not shown |
| the approval is **dismissed** or withdrawn on GitHub | suspended | the maintainer records `state: "suspended"` (a successor record) at the next reread; the captured receipt cannot show a later dismissal offline, so the maintainer re-fetches the review at each reread and before each audit |
| the reviewer's period or the proposer's declaration ends after the decision | reassess | not shown until a new decision with a new approval |
| the statement file, its PROGRAM or PLAIN line, or any input (a dependency, the toolchain, the manifest) changes | stale | not shown until a new decision on the new head |
| the record is **withdrawn** by the maintainer | superseded (or suspended) | kept in history with its successor |
| a dispute is open on the statement | disputed | not shown until resolved by a new decision |

### P11. Historical accounting: a one-time treatment of genuinely unavailable history

This replaces, for the interval defined here only, the rule of the 5 December amendment §4.9 that an unresolved
history gap holds every count-dependent decision. It is **weaker** than that rule: it does not establish that nothing
else was ever opened, and no text may say that it does.

- **The interval.** Everything opened before the cutoff **2026-12-20T16:59:00Z** (the accounting in
  `admissions/pilot-activation/ACCOUNTING.md`). A final update closes the interval from that cutoff to the enabling
  decision; the cutoff is never moved forward to clear a doubt.
- **What was read.** The reads of register entries E5 and E7: the REST listings of items, pull requests (commits,
  files, heads), issue events, timelines, comments, review comments and reviews; every commit they name; and, through
  read-only GraphQL queries, the heads replaced by force pushes and the edit histories of the two edited comments.
- **What qualifies (the residual categories after those reads).** Only these, each as far as the interfaces and
  records checked go; none is shown to be empty:
  - deleted comments, review comments and reviews: none of the interfaces checked returns them;
  - issues or pull requests deleted or transferred out: numbering 1–339 is contiguous and no transfer or deletion
    event was returned, which is evidence, not proof;
  - earlier versions of edited issue or pull request bodies and comments, other than the two comment histories read
    in E7, that the reads did not retrieve;
  - commit objects GitHub no longer serves: none was found among those sought.
- **What does not qualify.**
  - The nineteen replaced heads and the two comment histories read in E7 are **not** part of this treatment: they were
    read, and are accounted as read.
  - A timeout, a missed page, a permissions error, a null field with an unresolved cause, a credential not used, or
    an accessible item not read does **not** qualify; it stays a hold until it is read.
- **The treatment.** A genuinely unavailable record is given no provisional counted opening. The count that results
  is an **accounted total under this rule, not a verified total**. H3 and H4 are resolved *by this treatment*, and
  the register keeps their residual uncertainty in words.
- **What it does not do.**
  - Every known opening still counts, even when its statement bytes or some of its data are lost.
  - A known ambiguous alias or continuation still follows the existing hold-and-count rule.
  - It never frees a used slot, undoes a refusal or creates a new allowance. The ten are not reissued.
  - A real proposal opened before the 5 December effective instant after a rehearsal stays a separate attempt; it is
    never merged into the rehearsal after the fact.
- **A later discovery** is appended to the register with the time it was discovered and its original opening time,
  and the order and the count are computed again.
  - At ten accounted openings nothing more is allocated. Above ten, new allocation and admission stop, and the excess
    is recorded.
  - If the discovery changes whether an active attempt is eligible, that attempt is held.
  - If it affects a statement already admitted, the admission stays in history as decided; an accounting incident is
    recorded, with the reassessment or suspension it calls for. Nothing is deleted or rewritten.
- **After the cutoff,** openings are entered as they happen. A new doubt holds the work that depends on the count.
- **Widening** the ten still needs the review of an identified qualified person (§3).

### P12. Maintainer-origin proposals: the manual capture

The `check` run prepares the statement preview only for an outside pull request, so a maintainer-origin proposal is
captured by hand. Prepared; not enabled until the dated enabling decision.

- **The runner.** `scripts/maintainer_capture.py`, reviewed with this amendment. It runs in a fresh, disposable Linux
  workspace whose checkout is exactly the pull request's base on main; that commit's scripts are the checker. It
  fetches the head as objects only, requires that the head adds exactly one file `QPCP/Lemmas/L<N>.lean` as a
  regular-file blob (Git mode 100644), stages only that file's bytes and the witness (a separate untrusted input),
  and runs nothing from the head. Its work folders are fresh, private children of a validated work root outside
  `/tmp`. Verification steps get an environment with no credential, whose `PATH` names the pinned toolchain's own
  folder.
- **The verifier.** The existing sandboxed `sandbox_verify.py contribution lemma` and `witness` paths, and the
  verifier's own rendering with its completeness metadata. No agent writes the rendering.
- **The evidence.** `capture.json` (schema `qpcp-agent-review-manual-capture/2`): capture id, operator, time,
  repository, pull request, head and base, trusted revision and checker tree, toolchain and Mathlib, the staged
  file's path, mode, blob and SHA-256, the witness digests, every command (as the fixed command line of the trusted
  verifier's operation) with its integer exit status, verdict and output digests, the rendering and its
  completeness, and the witness result's digest; beside it, the retained bytes behind every digest (the staged
  inputs and each step's output). It names no CI run; the record still names the pull request's ordinary `check`
  run and attempt. The record binds the capture as `{"kind": "manual-capture", "id", "digest"}` in place of the
  artifact. Records that bind a CI artifact keep their meaning.
- **What holds and what fails.** A missing capture, a missing retained file or an incomplete rendering holds. A
  mismatched head, blob or checker, a changed command, a malformed digest, retained bytes that are not the recorded
  ones, a substituted rendering, a failed witness or a non-zero or non-integer exit is invalid. A maintainer-origin record with
  no capture is held. An outside proposal never uses this variant.
- **Review.** The reviewer reads the package exactly as captured. At the approval the reviewer holds an effective
  registry period and declares an operator other than the maintainer, with no recorded shared control. Running the
  capture is something the maintainer may do: that is declared provenance, not an independent review. The final
  reread, the review-time registry and the hand merge stay as in P8 and §6; the decision is the replacement
  admitter's (P13).
- **Before first use,** one real Linux run (runner, capture, assessor) must succeed through CI. Until then
  maintainer-origin admission stays held.

### P13. Recusal and the replacement admitter (§6.7, kept)

§6.7 of the 5 December amendment stays in force on this route, unchanged.

- **Recusal.** The maintainer does not admit an attempt in which the maintainer has a material interest. A
  maintainer-origin attempt is such an attempt.
- **Who decides instead.** A named replacement admitter, with a dated authorization from the maintainer. The
  replacement admitter posts their own decision record (§6.1), bound to the head, blob and base, from their own
  account. Whoever merges only publishes it, by the hand merge of exactly the head named in that record (§6.4).
- **An approval is not the decision.** A reviewer's P3 approval is advice to the admitter. It is never by itself the
  replacement admitter's decision, even when the same account gives both: then two separate posts are needed, the
  review and the decision record.
- **Replacement admitter.** «BLANK: the replacement admitter is to be named from that person's own dated declaration on #160; none is named in this draft». A replacement admitter takes effect only with both of:
  - (a) that person's own dated agreement, posted from their own account: «BLANK: link and date of that person's
    own post»;
  - (b) a dated authorization in this amendment as adopted: «BLANK: the maintainer's dated authorization, written
    into the posted text».
- **Until both exist,** no replacement admitter is named, and a maintainer-origin attempt stays held (§6.7: with no
  unconflicted admitter, the attempt stays held).

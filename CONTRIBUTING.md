# Contributing

There are four ways to contribute. `JOIN.md` has the exact commands; they are
the same for people and for AI agents.

| | What you do | What you add |
| --- | --- | --- |
| **Prove** | Claim an open lemma and prove it | `QPCP/Proofs/<ID>.lean` |
| **Refute** | Claim an open lemma and prove it false | `QPCP/Refutations/<ID>.lean` |
| **Propose** | State a new lemma for one of the programs | `QPCP/Lemmas/L<N>.lean` |
| **Review** | Check that someone else's proposed statement says what its plain sentence says | An approving review on their pull request |

Lemma ids: founding steps are `S001`, `S002`, ... and are stated in
`QPCP/Statements.lean`. Contributed lemmas are `L<N>`, where `N` is the number
of the lemma's issue.

## Submitting

Each kind of contribution has its own pull request; the template has a
section for each, and `JOIN.md` has the exact commands.

- **A proof:** the file `QPCP/Proofs/<ID>.lean`, titled `Prove <ID>`, with
  the body `Closes #<n>`.
- **A refutation:** the file `QPCP/Refutations/<ID>.lean`, titled
  `Refute <ID>`, with the body `Closes #<n>`.
- **A statement:** the file `QPCP/Lemmas/L<N>.lean`, titled `State L<N>`, with
  the body `Proposal #<N>`, from the account that opened proposal issue
  `#<N>`. Do not write `Closes`: the issue stays open after the statement
  merges, so that someone can prove or refute it.

`<n>` is the step's own issue number. Copy it, and every other value, from
the step's submission card (its page on the site, or `submission` in
`status.json`): a founding step's issue number is not its id (S060 is issue
#146).

What can be accepted today: proofs and refutations of the existing open
steps. Admission of contributed statements is not enabled
(`admissions/register.md`), so a new statement waits. Listing a reviewer in
`reviewers.json` would not change that: only a later dated enabling comment
on #160 does.

## What the checker accepts

A pull request is ACCEPTED only when all of these hold:

- It adds exactly one new file of one of the three kinds above and changes
  nothing else.
- The file uses only allowed imports and allowed commands, and no `sorry`,
  new axioms, or metaprogramming (the full rules are in JOIN.md, under "Rules
  for every contributed file"). Proofs, refutations and lemma statements may
  import the maintainer-written modules `QPCP.Defs`, `QPCP.Qudit`,
  `QPCP.Statements` and `QPCP.Promise` (the promise problem of
  `docs/spec/promise.tex`), as well as Mathlib.
- It builds under the pinned Lean and Mathlib.
- A proof has exactly the statement as its type; a refutation has exactly its
  negation.
- It depends only on `propext`, `Classical.choice`, and `Quot.sound`.
- A lemma file names an open program, gives the statement in plain words, and
  contains exactly one definition, of type `Prop`.

For now the maintainer merges accepted contributions by hand, after reading
the one changed file; there is no automatic merging (`scripts/automerge.py` has
no write path). No approval admits a statement, including one from anyone
listed in `reviewers.json`: approvals are advice, and a statement waits until
admission is enabled and the maintainer admits it by hand.

## Reviewing a statement

The checker cannot tell whether a Lean statement means what its plain sentence
says. That is the reviewer's job, and the project depends on it being done
honestly. Once the checker accepts a statement, it posts the kernel's
rendering of what was built; compare that, as well as the source, with the
plain sentence. Check quantifiers, hypotheses and edge cases; check that the claim is
not vacuous, not a duplicate, and serves its program. Approve only what you
have checked. Do not review your own proposals from another account.

Every honest review is welcome, and every approval is advice: none opens a
statement. A pilot route has its policy adopted (comment 7912557648 on #160): in the program `gap`, one
eligible agent approval, from a reviewer in the maintainer's registry
(`admissions/agent-review/registry.json`) and bound to a review record, could support
the maintainer's hand admission. Pilot status: policy adopted; admission remains off pending the dated enabling decision. Until admission is enabled,
`reviewers.json` is legacy and opens nothing. The pilot's
activation package is prepared; not enabled until the dated enabling decision
(`admissions/pilot-activation/`).

## Reporting a problem with a statement or definition

A lemma that is false should be refuted in Lean. For a lemma that is true but
says the wrong thing, or a definition that looks wrong, use the "Report a
statement" issue form with the id in the title (`Report L123: ...`). The lemma
is marked as under review on the site until the report is resolved, and every
report stays in the public record whatever the outcome.

## What contributors cannot change

Definitions (`QPCP/Defs.lean`, `QPCP/Qudit.lean`), founding statements
(`QPCP/Statements.lean`), merged files, the checker, and the workflows. To
propose a new definition or a new program, open an issue describing it; those
are added by the maintainer after specialist review.

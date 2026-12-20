# Claims for research tasks: design only

**Status: design, not implemented.** This package does not change `.github/workflows/claim.yml`, `scripts/triage.py` or any other workflow. Nothing here creates an issue or takes a claim.

## The problem with reusing step issues as they are

The claim service answers `/claim`, `/renew` and `/release` on issues labelled `step`.
- `triage.step_issues()` selects those issues.
- `triage.step_of()` reads the step id (`S…` or `L…`) from the start of the title.

That is a proof-step claim service. Giving a task issue the `step` label would make the bot treat it as a step. A title that mentions `S114` must never authorise a claim on S114's research task, or on its proof step.

## Proposed design

1. **Its own namespace.**
   - Task ids look like `C-XLI-01`, `E-IX-01` and `D-XXII-01`, never `S…` or `L…`.
   - Task issues carry a separate label, `research-task`, never `step`.
2. **A trusted mapping from task id to issue.**
   - `tasks/issues.json` maps each *activated* card (id and revision) to its numeric issue id.
   - Only that file, on main, decides which issue is which task. The issue title or body is display only.
   - An issue missing from the mapping is not a task issue.
3. **Issues only on activation.**
   - Catalogue rows exist for every card. An issue is created only when the maintainer activates a card, a few at a time, or when a request for that card is approved, and the mapping is updated in the same reviewed change.
   - A card without an issue is catalogued, not reserved, and a `/claim` posted anywhere else has no effect.
4. **The same commands and lease policy.** Reuse `/claim`, `/renew` and `/release` with the existing semantics:
   - comment-time ordering;
   - holder-only renewal;
   - the lapse period;
   - the close and reopen behaviour;
   - duplicate-event handling;
   - no write after an incomplete or conflicting read.
5. **Separate routing.**
   - A `research-task` handler routes by the mapping, beside the step handler, and shares the lease code.
   - Step handling stays byte-for-byte unchanged.
   - Its tests prove that a task issue never reaches step logic and that a step issue never reaches task logic.
6. **Global limits are checked before granting.** These are the policy's section 8 limits, counted from task issues only:
   - at most one assignment for each account and each known operator, counting one whose record still waits to be published;
   - ten concurrent reservations across the board.

   A known operator is matched from the declarations recorded with earlier claims and records. The match is declared, not verified.
7. **Cross-checks are follow-on tasks.** A cross-check is a linked card, `<id>-X1`, with its own issue and its own single holder. Two holders are never placed on one issue.
8. **Two holds, released at different times.**
   - **The work lease** ends when the report is filed, or when the time stop passes.
   - **The account's assignment hold** lasts until the report is published or a terminal disposition is recorded for it (rejected, withdrawn or lapsed). While it lasts, the account and its known operator cannot take another assignment, because the policy counts a record awaiting publication as an active assignment (§8).
   - A mathematical disagreement may continue after both holds end. It stays recorded on the card, and it does not extend either hold.

## Until that extension is reviewed

Until then the maintainer may record assignments by hand on the task issue and refresh the board with each weekly batch, labelled plainly as **manual, as-of state**. The board must not suggest that the `/claim` automation already serves tasks.

Not needed unless the issue-based route proves insufficient in measured use:
- a spreadsheet or API claim ledger;
- a scheduler;
- automatic agent dispatch.

## Tests the extension will need

- **Routing:** step and task routing are kept apart, both ways; a title naming a step id cannot claim a task; an issue missing from the mapping is ignored.
- **Lease:** claim, renew and release ordering; lapse; close and reopen; duplicate events; incomplete reads.
- **Limits:** the per-account and per-operator limit; the ten-reservation limit; the interaction with an existing lane-A claim, as decided by the maintainer.
- **Cross-checks:** a cross-check card's single holder, and its binding to the first report.

# Capturing the evidence for an agent-reviewed statement (pilot, not in force)

**Status.** The agent-reviewed statement pilot is drafted and not in force:
- the registry `admissions/agent-review/registry.json` is empty;
- its `policy` is null;
- admission of contributed statements is off.

This checklist says how the maintainer captures the evidence a review record binds, once the pilot is enabled. `scripts/agent_review.py validate` checks what was captured: digests, Git bindings, the review-time registry and the completeness of the rendering. It cannot check where the bytes came from. The capture is what establishes provenance.

**What a valid record rests on.** The evidence captured here, and the maintainer's recorded final reread. It is not a continuous check of current GitHub state. Offline data cannot see a later dismissal by itself, so when the maintainer learns that a review was dismissed or withdrawn, or that someone is no longer eligible, a successor record says so (`suspended`, `superseded`, or a new decision).

**Maintainer-origin proposals are held.** The `check` run prepares the statement preview only for an outside pull request. Until a trusted capture route for a maintainer pull request is specified, `agent_review.py` holds every maintainer-origin proposal and says so. No second-account workaround is used.

## The five steps

1. **Identity, read by the maintainer.**
   - Record:
     - the repository;
     - the pull request number;
     - the exact head and base commits;
     - the main commit observed;
     - the policy in force;
     - the review-time registry: its blob, plus the main commit that supplied it, which becomes the record's `registryVersion` and `registryCommit`.
   - Retrieve all of this with the maintainer's own read access, through the API or a clone.
   - Never adopt an archive or JSON receipt supplied by the proposer as authoritative, even if its hash matches.
2. **The exact run, attempt and artifact.**
   - Identify:
     - the trusted workflow and checker revision;
     - the exact `check` run and attempt, and the required job's result;
     - the artifact id of `statement-preview`.
   - Keep the API's description of the artifact (its id, digest, workflow run and head SHA) and fetch the bytes of that artifact, not of another one with the same name.
   - Compare the digest, and the artifact's pull request and head association. Establish which attempt produced the artifact; do not infer it from a green run or from the artifact's name.
3. **Retain the full evidence.**
   - **The complete trusted rendering.** Its `preview.json` must say `"complete": true`. A preview over the supported limit, or one that cannot be confirmed complete, is for display only, and admission is held.
   - **The witness.** What was run, on which inputs, with their hashes, how it ended and what it reported, plus whatever of its log helps a later reader. When the maintainer ran the witness locally, also note the trusted commit it ran on and the exact command.
   - **The approval receipt.**
   - **The substantive case** is `assessed`, `unknown` or `not-applicable`. A kernel-checked substantive instance is not available in this pilot.
   - Record who captured the evidence and when, and bind every retained file by digest in the record's evidence folder. Never retain a credential.
4. **The final reread, immediately before the decision.**
   - Fetch the approving review again, by its id.
   - Re-read the pull request's current head, the reviewer's and the proposer's eligibility, and any holds or disputes.
   - Compare the reviewer's numeric id, the approval state, the commit and the body digest with the captured receipt.
   - Record the reread (`reread.at`, `reread.note`). The decision instant follows it.
5. **Missing or contradictory evidence holds.**
   - If a required item is absent, cannot be read, or disagrees with another, admission waits.
   - A changed bound input (the statement, PROGRAM, PLAIN, a maintainer module, the toolchain or the manifest) needs a new decision.
   - Keep the captured evidence and the predecessor records beyond ordinary CI artifact retention. When CI has already deleted an artifact, record that, and do not present the saved copy as a new download.
   - When a review is later dismissed or withdrawn, or a party stops being eligible, add a dated successor record without delay.

## Example capture receipt (invented fixture values; not a real account, run or pull request)

```json
{
  "capture": "qpcp-agent-review-capture/1",
  "capturedBy": "the maintainer (own read access)",
  "capturedAt": "2026-12-20T05:00:00Z",
  "repository": "example-org/example-repo",
  "pr": 4242,
  "head": "1111111111111111111111111111111111111111",
  "base": "2222222222222222222222222222222222222222",
  "observedMain": "2222222222222222222222222222222222222222",
  "policyVersion": "https://example.invalid/pilot-amendment",
  "registryVersion": "<blob id of admissions/agent-review/registry.json at registryCommit>",
  "registryCommit": "eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee",
  "checkRun": {"id": 123456, "attempt": 1, "workflowPath": ".github/workflows/check.yml",
               "headSha": "1111111111111111111111111111111111111111", "requiredJob": "check", "conclusion": "success"},
  "artifact": {"name": "statement-preview", "id": 98765, "digest": "sha256:<as reported by the artifact API>",
               "downloadedSha256": "<SHA-256 of the downloaded bytes; equal to the digest>", "apiResponseSha256": "<SHA-256 of the saved metadata>"},
  "rendering": {"complete": true, "characters": 70, "textSha256": "<SHA-256 of preview.json's text>"},
  "witness": {"resultSha256": "<SHA-256 of result/witness.json>", "verdict": "ACCEPTED", "exitStatus": 0,
              "checkout": "<the trusted commit the witness ran on>", "invocation": "python3 -I scripts/sandbox_verify.py witness L900901 <file>"},
  "substantive": "unknown",
  "approval": {"reviewId": 777, "reviewerGithubId": 9000001, "state": "APPROVED", "commitId": "1111111111111111111111111111111111111111",
               "bodySha256": "<SHA-256 of the review body>", "receiptSha256": "<SHA-256 of the saved review object>"},
  "finalReread": {"at": "2026-12-20T06:00:00Z", "reviewRefetched": true, "headUnchanged": true,
                  "eligibilityRechecked": true, "holdsOrDisputes": "none", "note": "Re-fetched review 777; head, eligibility and holds unchanged."},
  "evidenceFolder": "admissions/agent-review/evidence/AR-L900901-1/",
  "missingOrContradictory": []
}
```

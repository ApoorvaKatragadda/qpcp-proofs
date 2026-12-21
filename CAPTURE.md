# Capturing the evidence for an agent-reviewed statement (pilot: policy adopted, admission off)

**Status.** Prepared; not enabled until the dated enabling decision. The agent-reviewed statement pilot: policy adopted; admission remains off pending the dated enabling decision.
- the registry `admissions/agent-review/registry.json` lists the declared reviewer and proposer, and its `policy` is the
  adopted amendment (comment 7912557648 on #160);
- no admission record exists, and no enabling decision has been posted;
- admission of contributed statements is off.

This checklist says how the maintainer captures the evidence a review record binds, once the pilot is enabled. `scripts/agent_review.py validate` checks what was captured: digests, Git bindings, the review-time registry and the completeness of the rendering. It cannot check where the bytes came from. The capture is what establishes provenance.

**What a valid record rests on.** The evidence captured here, and the maintainer's recorded final reread. It is not a continuous check of current GitHub state. Offline data cannot see a later dismissal by itself, so when the maintainer learns that a review was dismissed or withdrawn, or that someone is no longer eligible, a successor record says so (`suspended`, `superseded`, or a new decision).

**Maintainer-origin proposals use a manual capture.** The `check` run prepares the statement preview only for an outside pull request. A maintainer-origin record is assessed only when it binds a manual capture, made as described in "Maintainer-origin proposals: the manual capture" below; without one, `agent_review.py` holds it and says so. No second-account workaround is used. This route is prepared; not enabled until the dated enabling decision. Locally it has been tested only with a stand-in verifier. A read-only CI step (`tests/capture_linux_e2e.py`, in the `attack-tests` job) runs the runner, the capture and the assessor end to end on Linux with the real sandboxed verifier; one real Linux success of that step is still needed through CI before the route can supply evidence.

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

## Maintainer-origin proposals: the manual capture

Prepared; not enabled until the dated enabling decision. A maintainer-origin proposal replaces step 2's artifact, and only that, with a manual capture. Every other step stays: the pull request still needs its ordinary `check` run (its run and attempt go in the record's `checker`), the approval receipt, the final reread and the decision.

1. **A fresh, disposable Linux workspace with bubblewrap.** Clone the repository anew and check out exactly the pull request's base, a commit on main. That commit's `scripts/` is the checker. Fetch the pull request head as objects only (`git fetch origin pull/<n>/head`) and confirm it is the head you recorded. Do not check it out. Keep repository credentials out of the workspace: the clone needs none, and the runner gives each verification step an environment with no credential. Install the pinned toolchain and the Mathlib cache in the clone as CI does (`scripts/install_elan.sh`, then `lake exe cache get`).
2. **The work root and the toolchain.** Each capture gets fresh folders of its own (mode 0700) under a work root: `--work-root <folder>`, or by default `$RUNNER_TEMP/qpcp-capture` in CI, else `$XDG_CACHE_HOME/qpcp-capture` or `~/.cache/qpcp-capture` (created private if absent). The runner refuses a work root under `/tmp` (the sandbox replaces `/tmp`, so the verifier refuses work there), inside the trusted checkout, behind a symbolic link, owned by someone else or writable by others. The retained logs carry the work paths, so choose a root whose path names no person before a capture is published. Each verifier step gets `PATH=<the pinned toolchain's bin>:/usr/bin:/bin`, where the bin folder is elan's folder for the base's `lean-toolchain` (`<elan home>/toolchains/leanprover--lean4---vX.Y.Z/bin`, the elan home being `--elan-home`, `$ELAN_HOME` or `~/.elan`), and a fresh `HOME`; nothing else from the operator's environment.
3. **Run the runner.** `python3 -I scripts/maintainer_capture.py plan ...` checks the inputs without running anything; then `python3 -I scripts/maintainer_capture.py capture --pr <n> --head <H> --base <B> --ident L<N> --witness <file> --operator <declared operator> --out <new folder> --capture-id MC-L<N>-<k>`. It refuses unless the head differs from the base by exactly one added file, `QPCP/Lemmas/L<N>.lean`, which must be a regular-file blob (Git mode 100644: a symbolic link, an executable, a submodule or any other mode is refused) of at most 200,000 bytes of UTF-8. It stages only that blob's bytes and the witness, which is a separate untrusted input, and runs the existing sandboxed verifier (`sandbox_verify.py contribution lemma`, then `sandbox_verify.py witness`). Nothing from the head runs: no script, workflow or dependency change.
4. **What it writes.** `capture.json` (schema `qpcp-agent-review-manual-capture/2`): the capture id, operator and time; the repository, pull request, head and base; the trusted revision, its scripts tree, the toolchain and Mathlib; the Python version; the staged file's path, mode, blob and SHA-256; the witness digests; each step's command line (written against the named roots `{python}`, `{checker}` and `{stage}`, never a host path), integer exit status, verdict line and output digests; the verifier's own rendering with its completeness; the witness result's digest; and `"ci": null`, because local execution metadata is kept apart from CI metadata. Beside it, the folder retains the bytes behind every digest: `staged/L<N>.lean` and `staged/L<N>.witness.lean`, `steps/statement.stdout`, `steps/statement.stderr`, `steps/witness.stdout`, `steps/witness.stderr`, and `witness.json`, plus the verifier's logs. The rendering is the verifier's, never one written by an agent.
5. **Bind it.** Copy `capture.json`, `witness.json`, `staged/` and `steps/` into the record's evidence folder. In the record, `rendering` is `{"textSha256": ..., "capture": {"kind": "manual-capture", "id": "MC-L<N>-<k>", "digest": <SHA-256 of capture.json>}}` instead of the artifact. The assessor checks that the capture has exactly the schema's fields; that it binds the record's pull request, head, base, statement blob (the only staged file, a regular file, whose retained bytes have that blob and the recorded SHA-256), witness (likewise), checker tree, toolchain and Mathlib; that it records exactly the two steps, in order, each with the one fixed command line of the trusted verifier's operation on the staged inputs, an integer exit status of 0, an `ACCEPTED` verdict that is the last verdict line of its retained output, and well-formed output digests that match the retained output; that the rendering is the record's and complete; and that the capture precedes the final reread.
6. **What holds and what fails.** A missing capture, a missing retained file, or an incomplete rendering, holds. A mismatched head, blob or checker, a changed command or operation, a malformed digest, retained bytes that are not the recorded ones, a substituted rendering, a failed witness or a non-zero or non-integer exit status is invalid. A well-formed capture is still the capturing operator's account of a local run: the checks make a self-contradictory or incomplete capture fail, not a fabricated one detectable. The reviewer must still be effective in the registry and declare an operator who is not the maintainer, with no recorded shared control. Running the capture is something the maintainer may do; that is declared provenance, not independent review. A record with a CI artifact keeps its meaning unchanged, and an outside proposal never uses this variant.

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

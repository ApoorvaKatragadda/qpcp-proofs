#!/usr/bin/env python3
"""Agent-reviewed statement pilot: registry, review records, evidence checks and display class.

    agent_review.py registry [<registry.json>]                      validate the registry (default: this tree's)
    agent_review.py record <record.json>                            schema check of one record only
    agent_review.py validate <L<N>> [--root <repo>] [--now <instant>]
        the offline validation of one statement's decision, as the feed makes it: the record, its captured
        evidence, the registry on this tree, Git (head, base, blobs, checker and library versions) and the
        statement file as it is now. Prints the review state and every problem; exit 0 only for `valid`.

NOTHING HERE ENABLES ANYTHING. Admission of contributed statements stays off until the maintainer posts the
dated enabling comment the #160 amendment requires (its section 10) and the pilot amendment, drafted for
18 December 2026, is posted and recorded in the registry's `policy` (shipped null: no record can be valid).
This module only reads files and Git: it calls no API, holds no credential and never merges.

A SCHEMA-VALID RECORD IS NOT A SUPPORTED DECISION. `record_problems` checks shape only. `assess` checks that
the decision is supported by evidence the record binds, and only then can a statement be shown as reviewed:

  evidence (admissions/agent-review/evidence/<record id>/, captured by the maintainer, bound by digest):
    statement-preview.zip  the `statement-preview` artifact of the `check` run named in the record, as
                           downloaded (its SHA-256 is the artifact digest GitHub reports for that run); its
                           preview.json must name the record's pull request, head and statement, and its text
                           must hash to the record's rendering digest;
    witness.json           result/witness.json of the witness run: verdict ACCEPTED, the witness and statement
                           blobs and digests, and the toolchain, Mathlib and checker versions that ran it, all
                           equal to the record's;
    approval.json          the GitHub API object of the approving review (GET .../pulls/<n>/reviews/<id>): its
                           id, author id, state APPROVED, submission instant, commit (the record's head) and
                           body digest must equal the record's. A typed `APPROVED` in the record is not evidence;
  The preview must say it is COMPLETE (`complete: true`, its character count, within PREVIEW_LIMIT): a rendering
    over the limit, or one whose completeness cannot be confirmed, HOLDS admission. A truncated preview can still
    be shown on the pull request for display; it is never the full rendering the decision relies on.
  The substantive case is `assessed`, `unknown` or `not-applicable` only: `kernel-checked` is disabled in this
    pilot, because a feasibility receipt does not bind a strengthened statement.
  Git: the head and base commits exist; the statement blob is the file at the head; the checker version is the
    base's scripts tree; the toolchain and Mathlib revision are the base's; the recorded inputs are the base's
    blobs. The review-time registry: `registryCommit` is a commit on this history, the registry file there is
    `registryVersion`, and THAT registry (read from Git and validated) must authorize the approval: its policy is
    the record's and effective at the approval, and its declarations make the approval eligible. The current
    registry separately judges the decision and later reliance; it may record a later revocation, but it never
    supplies an authority the review-time snapshot lacked.
  The statement as it is now: its blob, PROGRAM and PLAIN must be the record's, and its inputs must still be the
    recorded blobs. The inputs are ALWAYS all of REQUIRED_INPUTS: the toolchain, the Mathlib manifest and every
    permitted maintainer module (Defs, Qudit, Promise, Statements), whatever the statement's import line says, so
    a change in a module reached only transitively is caught too. A required input missing on the tree holds. Any change makes the
    record `stale`: reliance is suspended until a new decision is recorded.
Missing evidence HOLDS the decision (`held`); contradicting evidence makes it `invalid`.

Chronology (chronology): the proposer's declaration in force at the approval precedes it; the policy was effective at
the approval; approval <= the maintainer's recorded reread <= decision <= now. Eligibility is judged at the
approval AND at the decision (the same registry period must cover both), and again for current reliance: if the
reviewer's period or the proposer's declaration has since ended, the record is `reassess`, never shown as valid.

Withdrawal, dismissal and dependency changes: a dismissed or withdrawn approval, a later finding, or a dispute
suspends reliance. The maintainer records a NEW record version with state `suspended` (or `superseded` by a new
decision) whose `supersedes` names the predecessor; the predecessor's bytes are kept at
admissions/agent-review/history/<id>.json and must match the bound blob. A dependency change is detected
mechanically (`stale`, above). Changing only `registryVersion` never revalidates a record: it must be the
registry file at the recorded `registryCommit`, and that registry must itself authorize the approval.

Maintainer-origin proposals: the check run prepares the statement preview only for an outside pull request. A
maintainer-origin record is therefore assessed only through the MANUAL-CAPTURE variant (prepared; not enabled until
the dated enabling decision): its rendering names {"capture": {"kind": "manual-capture", "id", "digest"}} instead of
a CI artifact, and the evidence folder holds capture.json, written by scripts/maintainer_capture.py on a pinned
trusted checker in a fresh disposable Linux workspace (see CAPTURE.md). capture.json must bind the record's pull
request, head, base, statement blob (the only staged file), witness, checker tree, toolchain and Mathlib; both
verifier steps must have exited 0; its rendering must be the record's text and complete. A maintainer-origin record
without that variant is HELD; an outside-origin record with it is invalid (an outside proposal uses the check run's
artifact). Records with a CI artifact keep their meaning unchanged.

The assessment rests on the evidence captured under CAPTURE.md and the maintainer's recorded final reread; it is
not a continuous check of current GitHub state.

Registry (admissions/agent-review/registry.json, schema qpcp-agent-review-registry/2, maintainer-managed,
shipped empty, every declaration UNVERIFIED): one entry per account (a second entry for the same account is
rejected, whatever the order); its history is explicit as non-overlapping periods (reviewers) or declarations
(proposers), at most one still open. Rules (`eligibility`): no proposer declaration in force at the approval
HOLDS the proposal; a reviewer with no period covering the approval and the decision is not eligible; the same
account, the same declared operator or a known shared control DISQUALIFIES; a maintainer-origin proposal needs a
reviewer whose declared operator is not the maintainer. A malformed or impossible instant is a validation error
of the file it is in, never an exception.
"""

import hashlib
import io
import json
import re
import subprocess
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = "admissions/agent-review/registry.json"
RECORD_DIR = "admissions/agent-review"
EVIDENCE_DIR = "admissions/agent-review/evidence"
HISTORY_DIR = "admissions/agent-review/history"
REGISTRY_SCHEMA = "qpcp-agent-review-registry/2"
RECORD_SCHEMA = "qpcp-agent-review-record/2"
PILOT_PROGRAM = "gap"
LABEL = "Agent-reviewed statement; operator separation declared, unverified; no specialist review."
INTERNAL_NOTE = "The reviewer's declared operator is the maintainer (an internal review)."
NOT_REVIEWED = {
    "missing": "No agent-review record; not shown as reviewed.",
    "invalid": "Agent-review record does not pass its checks; not shown as reviewed.",
    "held": "Agent-review decision held: its evidence or the effective policy is missing; not shown as reviewed.",
    "stale": "Agent-review record no longer matches the statement or its inputs; not shown as reviewed.",
    "reassess": "The reviewer's or proposer's eligibility has since ended; held for reassessment; not shown as reviewed.",
    "suspended": "Agent-review record suspended; not shown as reviewed.",
    "disputed": "Statement disputed; not shown as reviewed.",
    "superseded": "Agent-review record superseded; not shown as reviewed.",
}
RECORD_STATES = ("valid", "suspended", "disputed", "superseded")
CLASSIFICATIONS = ("exercise", "library-application", "program-target")
SUBSTANTIVE = ("assessed", "not-applicable", "unknown")  # `kernel-checked` is disabled in this pilot
RELATIONS = ("full claim", "part", "special case", "core", "consequence", "conditional statement")
SEARCH_RESULTS = ("no match located", "match located", "unknown")
PLACEHOLDER = re.compile(r"^(?:|-+|\.+|n/?a|tbd|todo|none|null|placeholder|xxx+|\?+|see above|same|ok|yes|no)$", re.I)
MIN_TEXT = 20
SHA1 = re.compile(r"[0-9a-f]{40}")
SHA256 = re.compile(r"[0-9a-f]{64}")
INSTANT = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
RECORD_ID = re.compile(r"AR-L\d{1,9}-\d{1,4}")
CAPTURE_ID = re.compile(r"MC-L\d{1,9}-\d{1,4}")
CAPTURE_SCHEMA = "qpcp-agent-review-manual-capture/2"
CAPTURE_MAX_BYTES = 200_000   # equal to check.MAX_BYTES and maintainer_capture.MAX_BYTES (tested)
CAPTURE_KEYS = {"schema", "kind", "id", "operator", "at", "repository", "pr", "head", "base", "trusted", "interpreter",
                "staged", "witness", "steps", "rendering", "witnessResultSha256", "ci"}
STEP_KEYS = {"step", "argv", "exit", "verdict", "stdoutSha256", "stderrSha256"}


def capture_argv(step, sid):
    """The one command line a manual capture's step may record (maintainer_capture.py writes host paths as the
    named roots {python}, {checker} and {stage}): the trusted checkout's own verifier, its operation, and only the
    staged statement and witness as inputs."""
    head = ["{python}", "-I", "{checker}/scripts/sandbox_verify.py"]
    if step == "statement":
        return head + ["contribution", "lemma", sid, f"{{stage}}/{sid}.lean"]
    return head + ["witness", sid, f"{{stage}}/{sid}.witness.lean", f"{{stage}}/{sid}.lean"]


def last_verdict(raw):
    lines = [x for x in raw.decode("utf-8", "replace").splitlines() if re.match(r"(ACCEPTED|REJECTED|FAULT)\b", x)]
    return lines[-1][:1000] if lines else ""
REPOSITORY = "qpcpconjecture/qpcp-proofs"
FIXED_INPUTS = ("lean-toolchain", "lake-manifest.json")
TRUSTED_MODULES = ("QPCP/Defs.lean", "QPCP/Qudit.lean", "QPCP/Promise.lean", "QPCP/Statements.lean")
REQUIRED_INPUTS = FIXED_INPUTS + TRUSTED_MODULES
PREVIEW_LIMIT = 20000  # equal to sandbox_verify.PREVIEW_LIMIT (tested)
BASIS = ("The assessment rests on captured evidence and the maintainer's recorded final reread, not on a continuous "
         "check of current GitHub state.")
BASIS_MANUAL = (BASIS + " The rendering and witness were captured by hand on a pinned trusted checker in a disposable "
                "Linux workspace (a manual capture), not taken from a CI artifact.")
MAINTAINER_ORIGIN_HELD = ("a maintainer-origin proposal is held: the check run prepares no statement preview for a "
                          "maintainer pull request, and the record binds no manual capture")
OUTSIDE_MANUAL = ("an outside proposal uses the check run's statement-preview artifact; the manual-capture variant is "
                  "for maintainer-origin proposals only")


def blob_id(data):
    """Git's blob id of these bytes."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def sha256(data):
    return hashlib.sha256(data if isinstance(data, bytes) else data.encode("utf-8")).hexdigest()


def instant(v):
    """A UTC instant `YYYY-MM-DDTHH:MM:SSZ` as a datetime, or None for anything else, including an impossible
    calendar value such as month 99 (robustness: never an exception)."""
    if not (isinstance(v, str) and INSTANT.fullmatch(v)):
        return None
    try:
        return datetime.strptime(v, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return None


def gh_id(v):
    return isinstance(v, int) and not isinstance(v, bool) and v > 0


def text(v, minimum=1):
    """A real piece of text: a string, not a placeholder, at least `minimum` characters once trimmed."""
    return isinstance(v, str) and not PLACEHOLDER.fullmatch(v.strip()) and len(v.strip()) >= minimum


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)


# ------------------------------------------------------------------ registry

def _periods(items, start, end, extra, where):
    """Problems with one account's explicit history: each item has exactly `extra` | {start, end}, valid
    instants, start before end, no overlap (judged after sorting, so independent of order) and only the
    latest one open (end null)."""
    out = []
    if not isinstance(items, list) or not items:
        return [f"{where}: needs a non-empty list of periods"]
    spans = []
    for k, it in enumerate(items):
        if not isinstance(it, dict) or set(it) != extra | {start, end}:
            out.append(f"{where} period {k}: needs exactly {sorted(extra | {start, end})}")
            continue
        a = instant(it[start])
        b = instant(it[end]) if it[end] is not None else None
        if a is None or (it[end] is not None and b is None):
            out.append(f"{where} period {k}: a malformed or impossible instant")
            continue
        if b is not None and b <= a:
            out.append(f"{where} period {k}: ends before it starts")
            continue
        if not (all(text(it[f]) for f in extra - {"maintainerOperated"}) and isinstance(it["maintainerOperated"], bool)):
            out.append(f"{where} period {k}: a field is missing, empty or malformed")
        spans.append((a, b))
    spans.sort(key=lambda s: s[0])
    for (_a1, b1), (a2, _b2) in zip(spans, spans[1:]):
        if b1 is None or b1 > a2:
            out.append(f"{where}: periods overlap or more than one is open")
    return out


def registry_problems(reg):
    keys = {"schema", "note", "policy", "reviewers", "proposers", "sharedControl"}
    if not isinstance(reg, dict) or reg.get("schema") != REGISTRY_SCHEMA:
        return [f"the registry is not {REGISTRY_SCHEMA}"]
    if set(reg) != keys:
        return [f"unexpected registry keys: {sorted(set(reg) ^ keys)}"]
    out = []
    if not text(reg["note"], MIN_TEXT) or "unverified" not in reg["note"]:
        out.append("the registry note must say that declarations are unverified")
    pol = reg["policy"]
    if pol is not None and not (
            isinstance(pol, dict) and set(pol) == {"amendment", "posted", "effective"}
            and isinstance(pol["amendment"], str) and pol["amendment"].startswith("https://")
            and instant(pol["posted"]) and instant(pol["effective"]) and instant(pol["posted"]) <= instant(pol["effective"])):
        out.append("policy must be null (not in force) or the posted amendment's URL, posted and effective instants")
    for kind, items, per, start, end, extra in (
            ("reviewer", reg["reviewers"], "periods", "effective", "revoked", {"operator", "agent", "model", "maintainerOperated"}),
            ("proposer", reg["proposers"], "declarations", "declared", "superseded", {"operator", "maintainerOperated"})):
        if not isinstance(items, list):
            out.append(f"{kind}s must be a list")
            continue
        ids = [e.get("githubId") for e in items if isinstance(e, dict)]
        for gid in sorted({i for i in ids if ids.count(i) > 1}, key=str):
            out.append(f"{kind} {gid}: listed more than once (one entry per account; its history goes in its {per})")
        for i, e in enumerate(items):
            if not (isinstance(e, dict) and set(e) == {"githubId", "login", per} and gh_id(e["githubId"]) and text(e["login"])):
                out.append(f"{kind} {i}: needs exactly githubId, login and {per}")
                continue
            out += _periods(e[per], start, end, extra, f"{kind} {e['githubId']}")
    sc = reg["sharedControl"]
    for i, g in enumerate(sc if isinstance(sc, list) else [None]):
        if not (isinstance(g, dict) and set(g) == {"operators", "recorded", "note"} and isinstance(g["operators"], list)
                and len(g["operators"]) >= 2 and all(text(o) for o in g["operators"]) and instant(g["recorded"])):
            out.append(f"sharedControl {i}: needs at least two operators, a recorded instant and a note")
    return out


def _covering(periods, start, end, *instants):
    """The one period covering every given instant (start <= t, and t < end when it has ended), or None."""
    for p in periods:
        a = instant(p[start])
        b = instant(p[end]) if p[end] is not None else None
        if all(a <= t and (b is None or t < b) for t in instants):
            return p
    return None


def _one(entries, gid):
    found = [e for e in entries if e["githubId"] == gid]
    return found[0] if len(found) == 1 else None


def eligibility(reg, proposer_id, reviewer_id, submitted, decided=None):
    """("eligible", note) | ("hold", why) | ("disqualified", why) | ("not eligible", why) for one approval,
    judged at the approval instant and at the decision that relies on it. Assumes a registry without problems."""
    ta = instant(submitted)
    td = instant(decided) if decided is not None else ta
    if ta is None or td is None:
        return "not eligible", "the approval or decision has no valid instant"
    if td < ta:
        return "not eligible", "the decision precedes the approval"
    pe = _one(reg["proposers"], proposer_id)
    if pe is None:
        return "hold", "the proposer has no operator declaration"
    prop = _covering(pe["declarations"], "declared", "superseded", ta, td)
    if prop is None:
        return "hold", "no proposer declaration was in force from the approval to the decision (it must precede the review)"
    re_ = _one(reg["reviewers"], reviewer_id)
    if re_ is None:
        return "not eligible", "the reviewer is not listed in the registry"
    rev = _covering(re_["periods"], "effective", "revoked", ta)
    if rev is None:
        return "not eligible", "the reviewer was not eligible when the approval was given"
    if _covering([rev], "effective", "revoked", td) is None:
        return "not eligible", "the reviewer's eligibility ended before the decision that relies on the approval"
    if reviewer_id == proposer_id:
        return "disqualified", "the reviewer is the proposer's account"
    if rev["operator"] == prop["operator"]:
        return "disqualified", "the reviewer and the proposer declare the same operator"
    for g in reg["sharedControl"]:
        if rev["operator"] in g["operators"] and prop["operator"] in g["operators"]:
            return "disqualified", "the reviewer's and the proposer's operators are known to share control"
    if prop["maintainerOperated"] and rev["maintainerOperated"]:
        return "disqualified", "a maintainer-origin proposal needs a reviewer whose declared operator is not the maintainer"
    return "eligible", INTERNAL_NOTE if rev["maintainerOperated"] else ""


def still_relied_on(reg, proposer_id, reviewer_id, decided, now):
    """Current reliance: the reviewer's period and the proposer's declaration that covered the decision are
    both still open at `now`."""
    td = instant(decided)
    pe, re_ = _one(reg["proposers"], proposer_id), _one(reg["reviewers"], reviewer_id)
    p = _covering(pe["declarations"], "declared", "superseded", td) if pe else None
    r = _covering(re_["periods"], "effective", "revoked", td) if re_ else None
    ended = lambda per, end: per is None or (per[end] is not None and instant(per[end]) <= now)
    return not ended(p, "superseded") and not ended(r, "revoked")


# ------------------------------------------------------------------ review records: schema

RECORD_KEYS = {"schema", "id", "supersedes", "policyVersion", "registryVersion", "registryCommit", "attempt", "pr", "head", "base",
               "statement", "inputs", "toolchain", "mathlib", "checker", "rendering", "witness", "classification",
               "search", "source", "intendedUse", "conflicts", "proposer", "reviewer", "review", "reasons", "reread",
               "state", "decided"}


def record_problems(rec):
    """Shape only: an empty list means the record is well formed. It does NOT mean the decision is supported:
    that is `assess`."""
    if not isinstance(rec, dict) or rec.get("schema") != RECORD_SCHEMA:
        return [f"not a {RECORD_SCHEMA} record"]
    if set(rec) != RECORD_KEYS:
        return [f"record keys differ: missing {sorted(RECORD_KEYS - set(rec))}, extra {sorted(set(rec) - RECORD_KEYS)}"]
    out = []
    need = lambda ok, why: ok or out.append(why)
    d = lambda k: rec[k] if isinstance(rec[k], dict) else {}
    st = d("statement")
    sid = st.get("id") if isinstance(st.get("id"), str) else ""
    need(isinstance(rec["id"], str) and RECORD_ID.fullmatch(rec["id"]) and rec["id"].startswith(f"AR-{sid}-"),
         "record id AR-<statement>-<k> is required")
    sup = rec["supersedes"]
    need(sup is None or (isinstance(sup, dict) and set(sup) == {"id", "blob"} and isinstance(sup["id"], str)
                         and RECORD_ID.fullmatch(sup["id"]) and sup["id"] != rec["id"] and SHA1.fullmatch(str(sup["blob"]))),
         "supersedes must be null or the predecessor's record id and blob")
    need(isinstance(rec["policyVersion"], str) and rec["policyVersion"].startswith("https://"),
         "policyVersion must be the posted amendment's URL")
    need(isinstance(rec["registryVersion"], str) and SHA1.fullmatch(rec["registryVersion"]), "registryVersion must be a blob id")
    need(isinstance(rec["registryCommit"], str) and SHA1.fullmatch(rec["registryCommit"]),
         "registryCommit must be the main commit that supplied the review-time registry")
    need(isinstance(rec["attempt"], str) and re.fullmatch(r"A\d{1,6}", rec["attempt"]), "attempt id A<n> is required")
    need(gh_id(rec["pr"]), "pull request number is required")
    need(all(isinstance(rec[k], str) and SHA1.fullmatch(rec[k]) for k in ("head", "base")), "head and base must be full commit ids")
    need(set(st) == {"id", "path", "blob", "program", "plain"}, "statement needs id, path, blob, program and plain")
    need(re.fullmatch(r"L\d{1,9}", sid) and st.get("path") == f"QPCP/Lemmas/{sid}.lean",
         "statement id and path must be L<N> and QPCP/Lemmas/L<N>.lean")
    need(isinstance(st.get("blob"), str) and SHA1.fullmatch(st.get("blob", "")), "statement blob must be a full blob id")
    need(st.get("program") == PILOT_PROGRAM, f"the pilot admits only program `{PILOT_PROGRAM}`")
    need(text(st.get("plain"), MIN_TEXT), "the PLAIN line, copied, is required")
    inp = rec["inputs"]
    need(isinstance(inp, dict) and set(inp) == set(REQUIRED_INPUTS) and all(isinstance(v, str) and SHA1.fullmatch(v) for v in inp.values()),
         f"inputs must map every required input {REQUIRED_INPUTS} to its blob at the base")
    need(text(rec["toolchain"]) and isinstance(rec["mathlib"], str) and SHA1.fullmatch(rec["mathlib"]),
         "toolchain and the Mathlib revision (a commit id) are required")
    ck = d("checker")
    need(set(ck) == {"scripts", "run", "attempt"} and SHA1.fullmatch(str(ck.get("scripts"))) and gh_id(ck.get("run"))
         and gh_id(ck.get("attempt")), "checker version (scripts tree), check run and attempt are required")
    rd = d("rendering")
    if "capture" in rd:
        cap = rd.get("capture") if isinstance(rd.get("capture"), dict) else {}
        need(set(rd) == {"textSha256", "capture"} and SHA256.fullmatch(str(rd.get("textSha256")))
             and set(cap) == {"kind", "id", "digest"} and cap.get("kind") == "manual-capture"
             and CAPTURE_ID.fullmatch(str(cap.get("id"))) and str(cap.get("id")).startswith(f"MC-{sid}-")
             and SHA256.fullmatch(str(cap.get("digest"))),
             "a manual capture is bound by the rendering's text digest and the capture's kind, id MC-<statement>-<k> "
             "and digest")
    else:
        art = rd.get("artifact") if isinstance(rd.get("artifact"), dict) else {}
        need(set(rd) == {"textSha256", "artifact"} and SHA256.fullmatch(str(rd.get("textSha256")))
             and set(art) == {"run", "id", "digest"} and gh_id(art.get("run")) and gh_id(art.get("id"))
             and SHA256.fullmatch(str(art.get("digest"))) and art.get("run") == ck.get("run"),
             "the rendering is bound by its text digest and the check run's statement-preview artifact (run, id, digest)")
    w = d("witness")
    need(set(w) == {"verdict", "sha256", "blob", "statementBlob", "resultSha256", "feasibility", "substantive"}
         and w.get("verdict") == "ACCEPTED" and SHA256.fullmatch(str(w.get("sha256"))) and SHA1.fullmatch(str(w.get("blob")))
         and SHA256.fullmatch(str(w.get("resultSha256"))) and w.get("statementBlob") == st.get("blob"),
         "an accepted feasibility witness for this statement blob, with its digests, is required")
    fe = w.get("feasibility") if isinstance(w.get("feasibility"), dict) else {}
    need(set(fe) == {"description", "degenerate"} and text(fe.get("description"), MIN_TEXT) and isinstance(fe.get("degenerate"), bool),
         "the feasibility witness needs a description and whether it is a degenerate (e.g. empty) instance")
    su = w.get("substantive") if isinstance(w.get("substantive"), dict) else {}
    need(su.get("status") != "kernel-checked",
         "a kernel-checked substantive instance is disabled in this pilot: a feasibility receipt does not bind a "
         "strengthened statement (use assessed, unknown or not-applicable)")
    need(set(su) == {"status", "description", "artifactSha256"} and su.get("status") in SUBSTANTIVE
         and text(su.get("description"), MIN_TEXT) and su.get("artifactSha256") is None,
         f"the substantive case needs a status {SUBSTANTIVE}, a description, and no artifact")
    need(rec["classification"] in CLASSIFICATIONS, f"classification must be one of {CLASSIFICATIONS}")
    need(rec["classification"] != "program-target" or su.get("status") == "assessed",
         "a program target needs a substantive instance assessed in prose (not unknown or not applicable)")
    se = d("search")
    need(set(se) == {"scope", "versions", "limits", "result", "artifactSha256"} and all(text(se.get(k), MIN_TEXT) for k in ("scope", "limits"))
         and text(se.get("versions")) and se.get("result") in SEARCH_RESULTS and SHA256.fullmatch(str(se.get("artifactSha256"))),
         "search scope, versions, limits, result and artifact hash are required")
    src = d("source")
    if src.get("kind") == "none":
        need(set(src) == {"kind", "note"} and text(src.get("note"), MIN_TEXT), "a statement with no source needs a note saying so")
    else:
        need(src.get("kind") == "manuscript" and set(src) == {"kind", "pdfSha256", "version", "locators", "relation",
                                                               "changedHypotheses", "proseProof"},
             "source must be `none` or a manuscript with pdfSha256, version, locators, relation, changedHypotheses, proseProof")
        need(SHA256.fullmatch(str(src.get("pdfSha256"))) and text(src.get("version")) and isinstance(src.get("locators"), list)
             and src.get("locators") and all(text(x) for x in src.get("locators", [])),
             "manuscript provenance needs the PDF SHA-256, its version and page locators")
        need(src.get("relation") in RELATIONS, f"relation must be one of {RELATIONS}")
        ch = src.get("changedHypotheses")
        need(isinstance(ch, list) and all(isinstance(c, dict) and set(c) == {"hypothesis", "explanation"} and text(c["hypothesis"])
                                          and text(c["explanation"], MIN_TEXT) for c in ch)
             and (ch or src.get("relation") == "full claim"),
             "every changed hypothesis needs an explanation; only a full claim may list none")
        need(text(src.get("proseProof"), MIN_TEXT), "the prose-proof status is required (e.g. not located in the material checked)")
    need(text(rec["intendedUse"], MIN_TEXT), "an intended use within the program is required")
    need(text(rec["conflicts"], 4), "conflicts must be stated (e.g. `none declared`)")
    need(text(rec["reasons"], MIN_TEXT), "the review's reasons are required")
    rv = d("review")
    need(set(rv) == {"id", "submitted", "bodySha256", "receiptSha256"} and gh_id(rv.get("id")) and instant(rv.get("submitted"))
         and SHA256.fullmatch(str(rv.get("bodySha256"))) and SHA256.fullmatch(str(rv.get("receiptSha256"))),
         "the GitHub review id, a valid instant, the body digest and the approval-receipt digest are required")
    rr = d("reread")
    need(set(rr) == {"at", "note"} and instant(rr.get("at")) and text(rr.get("note"), MIN_TEXT),
         "the maintainer's recorded final reread (a valid instant and a note) is required")
    pp, rw = d("proposer"), d("reviewer")
    need(set(pp) == set(rw) == {"githubId", "login"} and gh_id(pp.get("githubId")) and gh_id(rw.get("githubId")),
         "proposer and reviewer ids and logins are required")
    need(rec["state"] in RECORD_STATES, f"state must be one of {RECORD_STATES}")
    need(instant(rec["decided"]) is not None, "the decision instant is required (a valid calendar instant)")
    return out


# ------------------------------------------------------------------ evidence and Git

class GitView:
    """Read-only Git queries for `assess`, on one repository."""

    def __init__(self, root):
        self.root = Path(root)

    def _git(self, *a, binary=False):
        r = subprocess.run(["git", "-C", str(self.root), *a], capture_output=True)
        return (r.stdout if binary else r.stdout.decode("utf-8", "replace").strip()) if r.returncode == 0 else None

    def complete(self):
        """A full Git work tree: not an export (no Git) and not a shallow clone (truncated history). Only a complete
        one can show that a commit or a registry version does not exist; anything less holds, never invalidates."""
        return self._git("rev-parse", "--is-inside-work-tree") == "true" and self._git("rev-parse", "--is-shallow-repository") == "false"

    def commit(self, c):
        return bool(SHA1.fullmatch(c or "")) and self._git("cat-file", "-e", f"{c}^{{commit}}") is not None

    def object_at(self, c, path):
        return self._git("rev-parse", "--verify", "--quiet", f"{c}:{path}")

    def file_at(self, c, path):
        return self._git("show", f"{c}:{path}", binary=True)

    def on_history(self, c):
        """The commit is on this checkout's history (an ancestor of HEAD, or HEAD itself)."""
        return self.commit(c) and self._git("merge-base", "--is-ancestor", c, "HEAD") is not None


def mathlib_rev(manifest_bytes):
    try:
        return next(p["rev"] for p in json.loads(manifest_bytes)["packages"] if p.get("name") == "mathlib")
    except (ValueError, KeyError, TypeError, StopIteration):
        return None


def inputs_of(statement_src, read):
    """The statement's inputs: path -> blob id (None if missing) for EVERY required input: the toolchain, the
    Mathlib manifest and all four permitted maintainer modules. The import line is deliberately not parsed: any
    spelling the scanner accepts (a trailing comment, several modules on one line) and any transitive import are
    covered. `statement_src` is kept for the caller's convenience and not used. `read(path)` gives bytes or None."""
    out = {}
    for p in REQUIRED_INPUTS:
        b = read(p)
        out[p] = blob_id(b) if b is not None else None
    return out


def evidence_problems(rec, ev, git):
    """(held, invalid): what is missing, and what contradicts the record. `ev(name)` gives the bytes of a
    captured evidence file or None; `git` is a GitView-like object or None."""
    held, bad = [], []
    sid = rec["statement"]["id"]
    if is_manual(rec):
        held, bad = manual_capture_problems(rec, ev)
    # The rendering: the check run's statement-preview artifact, as downloaded.
    z = None if is_manual(rec) else ev("statement-preview.zip")
    if is_manual(rec):
        pass
    elif z is None:
        held.append("the statement-preview artifact is not captured")
    elif sha256(z) != rec["rendering"]["artifact"]["digest"]:
        bad.append("the captured statement-preview artifact is not the bound one (digest)")
    else:
        try:
            with zipfile.ZipFile(io.BytesIO(z)) as zf:
                pv = json.loads(zf.read("preview.json"))
            if not (isinstance(pv, dict) and pv.get("pr") == rec["pr"] and pv.get("head_sha") == rec["head"]
                    and pv.get("ident") == sid and isinstance(pv.get("text"), str)
                    and sha256(pv["text"]) == rec["rendering"]["textSha256"] and f"QPCP.Lemma.{sid}" in pv["text"]):
                bad.append("the trusted rendering does not match the record (pull request, head, statement or text digest)")
            elif not (pv.get("complete") is True and pv.get("characters") == len(pv["text"]) and len(pv["text"]) <= PREVIEW_LIMIT):
                held.append("the trusted rendering is over the supported limit or not confirmed complete: a truncated "
                            "preview is for display only, and admission is held")
        except (zipfile.BadZipFile, KeyError, ValueError):
            bad.append("the statement-preview artifact is not a readable preview")
    # The witness result.
    w = rec["witness"]
    r = ev("witness.json")
    if r is None:
        held.append("the witness result is not captured")
    elif sha256(r) != w["resultSha256"]:
        bad.append("the captured witness result is not the bound one (digest)")
    else:
        try:
            res = json.loads(r)
        except ValueError:
            res = None
        res = res if isinstance(res, dict) else {}
        if not (res.get("kind") == "witness" and res.get("ident") == sid and res.get("verdict") == "ACCEPTED"
                and res.get("witnessSha256") == w["sha256"] and res.get("witnessBlob") == w["blob"]
                and res.get("statementBlob") == rec["statement"]["blob"]):
            bad.append("the witness result does not match the record (verdict, witness or statement)")
        if not (res.get("toolchain") == rec["toolchain"] and res.get("mathlib") == rec["mathlib"]
                and res.get("scriptsTree") == rec["checker"]["scripts"]):
            bad.append("the witness result's toolchain, Mathlib or checker version is not the record's")
    # The approval receipt.
    a = ev("approval.json")
    rv = rec["review"]
    if a is None:
        held.append("the approval receipt is not captured")
    elif sha256(a) != rv["receiptSha256"]:
        bad.append("the captured approval receipt is not the bound one (digest)")
    else:
        try:
            ap = json.loads(a)
        except ValueError:
            ap = None
        ap = ap if isinstance(ap, dict) else {}
        user = ap.get("user") if isinstance(ap.get("user"), dict) else {}
        if not (ap.get("id") == rv["id"] and user.get("id") == rec["reviewer"]["githubId"]
                and ap.get("state") == "APPROVED" and ap.get("submitted_at") == rv["submitted"]
                and ap.get("commit_id") == rec["head"] and isinstance(ap.get("body"), str) and sha256(ap["body"]) == rv["bodySha256"]):
            bad.append("the approval receipt does not match the record (id, reviewer, state, instant, commit or body)")
    # The predecessor, if any.
    if rec["supersedes"] is not None:
        h = ev(f"history:{rec['supersedes']['id']}")
        if h is None:
            held.append("the superseded record is not kept in the history folder")
        elif blob_id(h) != rec["supersedes"]["blob"]:
            bad.append("the kept predecessor is not the bound one (blob)")
    # Git: the inputs the record names.
    if git is None or (hasattr(git, "complete") and not git.complete()):
        held.append("Git is not available, or its history is truncated, to check the head, base and versions")
        return held, bad
    if not git.commit(rec["head"]) or not git.commit(rec["base"]):
        bad.append("the head or base commit does not exist in this repository")
        return held, bad
    if git.object_at(rec["head"], rec["statement"]["path"]) != rec["statement"]["blob"]:
        bad.append("the statement blob is not the file at the recorded head")
    if git.object_at(rec["base"], "scripts") != rec["checker"]["scripts"]:
        bad.append("the checker version is not the base's scripts tree")
    tc = git.file_at(rec["base"], "lean-toolchain")
    if tc is None or tc.decode("utf-8", "replace").strip() != rec["toolchain"]:
        bad.append("the toolchain is not the base's")
    if mathlib_rev(git.file_at(rec["base"], "lake-manifest.json") or b"") != rec["mathlib"]:
        bad.append("the Mathlib revision is not the base's")
    for p, b in rec["inputs"].items():
        if git.object_at(rec["base"], p) != b:
            bad.append(f"the recorded input {p} is not the base's blob")
    bad += review_time_registry_problems(rec, git)
    return held, bad


def is_manual(rec):
    """The record binds a manual capture (the maintainer-origin variant) rather than a CI artifact."""
    rd = rec.get("rendering") if isinstance(rec, dict) else None
    return isinstance(rd, dict) and "capture" in rd


def manual_capture_problems(rec, ev):
    """(held, invalid) for the manual-capture variant: capture.json, written by scripts/maintainer_capture.py,
    must be the bound one and must bind this record's inputs; its steps must have succeeded; its rendering must be
    the record's and complete. Missing: held. Contradicting or failed: invalid. Incomplete rendering: held."""
    held, bad = [], []
    sid, st, cap_ref = rec["statement"]["id"], rec["statement"], rec["rendering"]["capture"]
    raw = ev("capture.json")
    if raw is None:
        return ["the manual capture (capture.json) is not captured"], []
    if sha256(raw) != cap_ref["digest"]:
        return [], ["the captured manual capture is not the bound one (digest)"]
    try:
        c = json.loads(raw)
    except ValueError:
        c = None
    if not isinstance(c, dict) or c.get("schema") != CAPTURE_SCHEMA or c.get("kind") != "manual-capture":
        return [], [f"the manual capture is not a {CAPTURE_SCHEMA} capture"]
    if set(c) != CAPTURE_KEYS:
        return [], ["the manual capture's fields are not exactly the capture schema's "
                    f"(missing {sorted(CAPTURE_KEYS - set(c))}, extra {sorted(set(c) - CAPTURE_KEYS)[:5]})"]
    tr = c.get("trusted") if isinstance(c.get("trusted"), dict) else {}
    staged = c.get("staged") if isinstance(c.get("staged"), list) else None
    wt = c.get("witness") if isinstance(c.get("witness"), dict) else {}
    steps = c.get("steps") if isinstance(c.get("steps"), list) else []
    rnd = c.get("rendering") if isinstance(c.get("rendering"), dict) else {}
    at = instant(c.get("at"))
    s0 = staged[0] if staged and isinstance(staged[0], dict) else {}
    for ok, why in (
            (c.get("id") == cap_ref["id"], "the capture id is not the record's"),
            (isinstance(c.get("operator"), str) and text(c["operator"]) and len(c["operator"]) <= 200,
             "the capture names no operator (at most 200 characters)"),
            (at is not None and at <= instant(rec["reread"]["at"]), "the capture has no valid time before the final reread"),
            (c.get("repository") == REPOSITORY, "the capture is for another repository"),
            (type(c.get("pr")) is int and c.get("pr") == rec["pr"] and c.get("head") == rec["head"] and c.get("base") == rec["base"],
             "the capture's pull request, head or base is not the record's"),
            (tr.get("revision") == rec["base"], "the capture did not run on the base as its trusted revision"),
            (tr.get("checkerTree") == rec["checker"]["scripts"], "the capture's checker is not the record's"),
            (tr.get("toolchain") == rec["toolchain"] and tr.get("mathlib") == rec["mathlib"],
             "the capture's toolchain or Mathlib is not the record's"),
            (isinstance(c.get("interpreter"), str) and re.fullmatch(r"3\.\d{1,3}\.\d{1,3}\S{0,20}", c["interpreter"]),
             "the capture does not name the Python that ran the verifier"),
            (staged is not None and len(staged) == 1 and set(s0) == {"path", "mode", "blob", "sha256"}
             and s0.get("path") == st["path"] and s0.get("mode") == "100644" and s0.get("blob") == st["blob"]
             and isinstance(s0.get("sha256"), str) and SHA256.fullmatch(s0["sha256"]),
             "the capture must stage exactly the statement file, a regular file (mode 100644), with the record's blob"),
            (wt.keys() == {"blob", "sha256"} and wt.get("blob") == rec["witness"]["blob"]
             and wt.get("sha256") == rec["witness"]["sha256"], "the capture's witness is not the record's"),
            (c.get("witnessResultSha256") == rec["witness"]["resultSha256"],
             "the capture's witness result is not the record's"),
            (c.get("ci") is None, "a manual capture names no CI run; CI metadata stays in the record's checker")):
        if not ok:
            bad.append(why)
    # The retained inputs: the staged bytes are the bytes the digests name, and the record's.
    for name, want_blob, want_sha in ((f"staged/{sid}.lean", st["blob"], s0.get("sha256")),
                                      (f"staged/{sid}.witness.lean", rec["witness"]["blob"], wt.get("sha256"))):
        b = ev(name)
        if b is None:
            held.append(f"the capture's retained input {name} is not captured")
        elif len(b) > CAPTURE_MAX_BYTES or blob_id(b) != want_blob or sha256(b) != want_sha:
            bad.append(f"the capture's retained input {name} is not the staged bytes (size, blob or SHA-256)")
        else:
            try:
                b.decode("utf-8")
            except UnicodeDecodeError:
                bad.append(f"the capture's retained input {name} is not UTF-8")
    # The steps: exactly the two verifier operations, as fixed command lines, each a success with retained output.
    names = [x.get("step") for x in steps if isinstance(x, dict)]
    if len(steps) != 2 or names != ["statement", "witness"]:
        bad.append("the capture must record exactly the statement and witness steps, in that order")
        steps = []
    for x in steps:
        n = x["step"]
        if set(x) != STEP_KEYS:
            bad.append(f"the capture's {n} step does not have exactly the step fields {sorted(STEP_KEYS)}")
            continue
        if x.get("argv") != capture_argv(n, sid):
            bad.append(f"the capture's {n} step is not the trusted verifier's {n} operation on the staged inputs")
        if type(x.get("exit")) is not int:
            bad.append(f"the capture's {n} step has no integer exit status")
        elif x["exit"] != 0:
            bad.append("a capture step failed (a non-zero exit status): the statement or the witness was not accepted")
        if not (isinstance(x.get("verdict"), str) and len(x["verdict"]) <= 1000 and x["verdict"].startswith("ACCEPTED")):
            bad.append(f"the capture's {n} step does not record the verifier's ACCEPTED verdict")
        for stream in ("stdout", "stderr"):
            d = x.get(f"{stream}Sha256")
            if not (isinstance(d, str) and SHA256.fullmatch(d)):
                bad.append(f"the capture's {n} {stream} digest is not a SHA-256")
                continue
            raw_out = ev(f"steps/{n}.{stream}")
            if raw_out is None:
                held.append(f"the capture's retained {n} {stream} (steps/{n}.{stream}) is not captured")
            elif sha256(raw_out) != d:
                bad.append(f"the capture's retained {n} {stream} is not the recorded output (digest)")
            elif stream == "stdout" and last_verdict(raw_out) != x.get("verdict"):
                bad.append(f"the capture's {n} verdict is not the retained output's last verdict line")
    if not (rnd.get("ident") == sid and isinstance(rnd.get("text"), str) and sha256(rnd["text"]) == rec["rendering"]["textSha256"]
            and f"QPCP.Lemma.{sid}" in rnd["text"]):
        bad.append("the captured rendering is not the record's (statement or text digest): it may be substituted")
    elif not (rnd.get("complete") is True and rnd.get("characters") == len(rnd["text"]) and len(rnd["text"]) <= PREVIEW_LIMIT):
        held.append("the captured rendering is over the supported limit or not confirmed complete, and admission is held")
    return held, bad


def review_time_registry_problems(rec, git):
    """Which registry decides the approval? The one on main when the review was made: load it from Git at the
    recorded commit, validate it, and check that its policy and its reviewer declarations permit this approval. Its existence as a blob, or a
    Git date, is not authority."""
    rc, rvb = rec["registryCommit"], rec["registryVersion"]
    if not git.on_history(rc):
        return ["the registry commit is not a commit on this history"]
    if git.object_at(rc, REGISTRY) != rvb:
        return ["the registry version is not the registry file at the recorded registry commit"]
    try:
        hist = json.loads(git.file_at(rc, REGISTRY) or b"")
    except ValueError:
        hist = None
    if blob_id(git.file_at(rc, REGISTRY) or b"") != rvb:
        return ["the review-time registry could not be read at the recorded commit"]
    p = registry_problems(hist)
    if p:
        return ["the review-time registry is not valid: " + p[0]]
    pol = hist["policy"]
    if pol is None:
        return ["the review-time registry has no effective policy: it cannot authorize the approval"]
    if pol["amendment"] != rec["policyVersion"] or instant(rec["review"]["submitted"]) < instant(pol["effective"]):
        return ["the review-time registry's policy does not authorize the approval (another amendment, or not yet effective)"]
    verdict, why = eligibility(hist, rec["proposer"]["githubId"], rec["reviewer"]["githubId"], rec["review"]["submitted"])
    if verdict != "eligible":
        return [f"the review-time registry does not authorize the approval ({verdict}: {why})"]
    return []


# ------------------------------------------------------------------ assessment and display

def assess(sid, rec, reg, *, actual, ev, git, now, disputed=False):
    """(state, problems) for a contributed statement's decision. `actual` is the statement as it is now:
    {"blob", "program", "plain", "inputs"}. Never raises on bad input (robustness)."""
    try:
        return _assess(sid, rec, reg, actual or {}, ev, git, now, disputed)
    except Exception as e:  # noqa: BLE001 - a malformed file must never break the feed or other rows
        return "invalid", [f"the record could not be checked ({type(e).__name__})"]


def _assess(sid, rec, reg, actual, ev, git, now, disputed):
    if rec is None:
        return "missing", []
    p = registry_problems(reg)
    if p:
        return "invalid", ["registry: " + x for x in p]
    p = record_problems(rec)
    if p:
        return "invalid", p
    if rec["statement"]["id"] != sid:
        return "invalid", ["the record is for another statement"]
    pol = reg["policy"]
    if pol is None:
        return "held", ["no effective pilot policy is recorded in the registry (the amendment is not posted)"]
    ta, tr, td = instant(rec["review"]["submitted"]), instant(rec["reread"]["at"]), instant(rec["decided"])
    out = []
    if rec["policyVersion"] != pol["amendment"]:
        out.append("the record does not rely on the effective policy recorded in the registry")
    if ta < instant(pol["effective"]):
        out.append("the approval precedes the policy's effective instant")
    if not ta <= tr <= td:
        out.append("chronology: the approval, the maintainer's reread and the decision must be in that order")
    if td > now:
        out.append("the decision instant is in the future")
    if out:
        return "invalid", out
    verdict, why = eligibility(reg, rec["proposer"]["githubId"], rec["reviewer"]["githubId"], rec["review"]["submitted"],
                               rec["decided"])
    if verdict == "hold":
        return "held", [f"proposal held: {why}"]
    if verdict != "eligible":
        return "invalid", [f"approval {verdict}: {why}"]
    pdecl = _covering(_one(reg["proposers"], rec["proposer"]["githubId"])["declarations"], "declared", "superseded",
                      ta, td)
    if pdecl["maintainerOperated"] and not is_manual(rec):
        return "held", [MAINTAINER_ORIGIN_HELD]
    if is_manual(rec) and not pdecl["maintainerOperated"]:
        return "invalid", [OUTSIDE_MANUAL]
    held, bad = evidence_problems(rec, ev, git)
    if bad:
        return "invalid", bad
    if held:
        return "held", held
    st = rec["statement"]
    missing = sorted(k for k in REQUIRED_INPUTS if (actual.get("inputs") or {}).get(k) is None)
    if missing:
        return "held", [f"a required input is missing on this tree: {', '.join(missing)}"]
    stale = [why for ok, why in (
        (actual.get("blob") == st["blob"], "the statement file has changed since the decision"),
        (actual.get("program") == st["program"], "the statement's PROGRAM is not the record's"),
        (actual.get("plain") == st["plain"], "the statement's PLAIN line is not the record's"),
        (actual.get("inputs") == rec["inputs"], "a required input (toolchain, Mathlib or a maintainer module) has changed"))
        if not ok]
    if stale:
        return "stale", stale
    state = "disputed" if disputed else rec["state"]
    if state != "valid":
        return state, [f"record state {state}"]
    if not still_relied_on(reg, rec["proposer"]["githubId"], rec["reviewer"]["githubId"], rec["decided"], now):
        return "reassess", ["the reviewer's period or the proposer's declaration has since ended"]
    return "valid", []


def review_of(sid, rec, reg, *, actual, ev, git, now, disputed=False, record_commit=None):
    """A contributed statement's review standing, for the feed. Origin, review class and the proof verdict are
    separate fields: this gives only the review class, its label, its classification and its pinned record.

    Founding and maintainer-admitted steps (S<N>) are never given this class. A label such as `human-reviewed`
    is never an input: it cannot create or upgrade a review class."""
    if not (isinstance(sid, str) and sid.startswith("L")):
        return None
    state, problems = assess(sid, rec, reg, actual=actual, ev=ev, git=git, now=now, disputed=disputed)
    out = {"reviewClass": "none", "reviewState": state, "reviewLabel": NOT_REVIEWED.get(state, NOT_REVIEWED["invalid"]),
           "reviewRecord": f"{RECORD_DIR}/{sid}.json" if rec is not None else None,
           "reviewRecordCommit": record_commit if rec is not None else None,
           "reviewProblems": problems[:5], "reviewInternal": False, "reviewClassification": None,
           "reviewSubstantive": None, "reviewBasis": None}
    if state != "valid":
        return out
    internal = eligibility(reg, rec["proposer"]["githubId"], rec["reviewer"]["githubId"], rec["review"]["submitted"],
                           rec["decided"])[1] == INTERNAL_NOTE
    return dict(out, reviewClass="agent-reviewed", reviewLabel=LABEL, reviewInternal=internal,
                reviewClassification=rec["classification"], reviewSubstantive=rec["witness"]["substantive"]["status"],
                reviewBasis=BASIS_MANUAL if is_manual(rec) else BASIS)


# ------------------------------------------------------------------ files

def load_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def regular(path):
    return path.is_file() and not path.is_symlink()


def evidence_reader(root, rec):
    """`ev(name)` for a record on a tree: its evidence folder and the history folder (regular files only)."""
    rid = rec.get("id") if isinstance(rec, dict) and isinstance(rec.get("id"), str) else ""
    if not RECORD_ID.fullmatch(rid):
        return lambda name: None

    def ev(name):
        if name.startswith("history:"):
            hid = name.split(":", 1)[1]
            p = Path(root) / HISTORY_DIR / f"{hid}.json"
            return p.read_bytes() if RECORD_ID.fullmatch(hid) and regular(p) else None
        p = Path(root) / EVIDENCE_DIR / rid / name
        return p.read_bytes() if regular(p) else None
    return ev


def actual_of(root, sid):
    """The statement as it is now on a tree: blob, PROGRAM, PLAIN and inputs."""
    path = Path(root) / "QPCP" / "Lemmas" / f"{sid}.lean"
    if not regular(path):
        return {}
    data = path.read_bytes()
    src = data.decode("utf-8", "replace")
    program = re.search(r"^\s*PROGRAM:\s*([a-z0-9-]+)\s*$", src, re.M)
    plain = re.search(r"^\s*PLAIN:\s*(.+?)\s*$", src, re.M)
    read = lambda p: (Path(root) / p).read_bytes() if regular(Path(root) / p) else None
    return {"blob": blob_id(data), "program": program.group(1) if program else "", "plain": plain.group(1) if plain else "",
            "inputs": inputs_of(src, read)}


def main(argv):
    args = argv[1:]
    if args[:1] == ["registry"] and len(args) in (1, 2):
        problems = registry_problems(load_json(Path(args[1]) if len(args) == 2 else ROOT / REGISTRY))
        for p in problems:
            print(f"PROBLEM: {p}")
        print("VALID" if not problems else f"INVALID: {len(problems)} problem(s)")
        return 0 if not problems else 1
    if args[:1] == ["record"] and len(args) == 2:
        problems = record_problems(load_json(args[1]))
        for p in problems:
            print(f"PROBLEM: {p}")
        print("SCHEMA-VALID (not a supported decision: use `validate`)" if not problems else f"INVALID: {len(problems)} problem(s)")
        return 0 if not problems else 1
    if args[:1] == ["validate"] and len(args) >= 2 and re.fullmatch(r"L\d{1,9}", args[1]):
        root, now, rest = ROOT, utc_now(), args[2:]
        while rest:
            if rest[0] == "--root" and len(rest) > 1:
                root, rest = Path(rest[1]), rest[2:]
            elif rest[0] == "--now" and len(rest) > 1 and instant(rest[1]):
                now, rest = instant(rest[1]), rest[2:]
            else:
                print(__doc__)
                return 2
        sid = args[1]
        recp = Path(root) / RECORD_DIR / f"{sid}.json"
        rec = load_json(recp) if regular(recp) else None
        reg = load_json(Path(root) / REGISTRY)
        state, problems = assess(sid, rec, reg, actual=actual_of(root, sid), ev=evidence_reader(root, rec),
                                 git=GitView(root), now=now)
        for p in problems:
            print(f"PROBLEM: {p}")
        print(f"STATE: {state}")
        return 0 if state == "valid" else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))

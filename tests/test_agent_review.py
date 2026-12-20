#!/usr/bin/env python3
"""Agent-review pilot: registry, eligibility, review records, evidence checks and display class
(scripts/agent_review.py), and the feed's separate origin / review class / proof verdict
(scripts/build_status.py) and site text (docs/assets/site.js, docs/step.html).

Table-driven, standard library only, no network. Fixture accounts, operators, commits and evidence are
invented (ids 9000001...); none is a real account. A fake Git and captured-evidence files make one coherent
fixture world in which the good record is `valid`; every case changes one thing.

  1. Main: the registry is valid, EMPTY, says declarations are unverified, and has no effective policy (so no
     record could be valid); no review record or evidence exists; `validate` on main reports `missing`.
  2. Registry (chronology, robustness): one entry per account, whatever the order; explicit non-overlapping periods, in any
     order; a malformed or impossible instant is a validation error, never an exception.
  3. Eligibility and chronology (chronology), at the approval and at the decision: a proposer declaration after the
     approval holds; a decision after the reviewer's revocation, or before the approval, fails; a reviewer
     revoked after the decision is `reassess`, never valid; same account / operator / shared control
     disqualify; maintainer-origin needs a non-maintainer operator; reordered registries give the same verdict.
  4. Records (schema): bare approvals and placeholder headings fail; classification and the feasibility /
     substantive distinction (a program target needs an assessed substantive instance; `kernel-checked` is
     disabled in this pilot, so a copied or foreign feasibility receipt can never give a stronger label).
  5. Evidence: probes - an unrelated rendering with its own hash, arbitrary head / base /
     checker / Mathlib values, a typed APPROVED without a matching receipt, a witness result with other
     versions - are `invalid`; missing evidence is `held`; predecessors must be kept; inputs and PROGRAM /
     PLAIN changes are `stale`; changing only registryVersion never revalidates. The review-time registry,
     read from Git at the recorded registryCommit, must itself authorize the approval (review-time registry); every maintainer
     module and the toolchain/manifest are inputs whatever the import spelling (inputs); an incomplete or
     over-limit rendering holds, through the real producer (rendering completeness); maintainer-origin proposals are held.
  6. Display: only `valid` shows the label (with its classification line); every other state is "not shown as
     reviewed"; the site's texts are the feed's; the record link is pinned to the judged commit.
  7. Feed (real builder): PROGRAM / PLAIN mismatch is stale; a malformed date invalidates only its row; a
     `human-reviewed` label changes nothing; every S step is unchanged.
  8. Site counts (counts): the verification filter removes unverified proofs and refutations from the agent-reviewed
     subtotal as well, keeping the review total (Node, or JavaScriptCore where Node is absent).
  9. The scripts tree id recorded with a witness result equals Git's own tree id.
 10. Pilot revision 2: every maintainer module is an input whatever the import spelling (inputs); `kernel-checked` is
     disabled, so a copied or foreign feasibility receipt never strengthens a label (substantive case); the review-time registry
     at the recorded commit must authorize the approval, and a later revocation keeps valid history (review-time registry); the real
     preview producer marks an over-limit rendering incomplete and the assessor holds it (rendering completeness); maintainer-origin
     proposals are held; the display states what a valid review rests on.
"""
import copy
import hashlib
import importlib.util
import io
import json
import re
import shutil
import subprocess
import sys
import textwrap
import zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("agent_review", ROOT / "scripts" / "agent_review.py")
ar = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ar)
fails = 0


def check(desc, ok, detail=""):
    global fails
    fails += not ok
    print(f"  {'ok  ' if ok else 'FAIL'}  {desc}" + ("" if ok else f": {str(detail)[:700]}"))


sha = lambda b: hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()
T = lambda d, h="00:00:00": f"2026-12-{d:02d}T{h}Z"
NOW = datetime(2026, 12, 25)
POLICY = {"amendment": "https://example.invalid/pilot-amendment", "posted": T(19), "effective": T(19)}


def rper(op, eff=T(19, "01:00:00"), rev=None, maint=False):
    return {"operator": op, "agent": "fixture agent", "model": "fixture model", "maintainerOperated": maint,
            "effective": eff, "revoked": rev}


def rv(gid, *periods):
    return {"githubId": gid, "login": f"example-reviewer-{gid}", "periods": list(periods)}


def pdecl(op, at=T(19, "01:00:00"), sup=None, maint=False):
    return {"operator": op, "maintainerOperated": maint, "declared": at, "superseded": sup}


def pr_(gid, *decls):
    return {"githubId": gid, "login": f"example-proposer-{gid}", "declarations": list(decls)}


REG = {"schema": ar.REGISTRY_SCHEMA,
       "note": "Fixture registry for tests only. Every declaration is unverified.",
       "policy": POLICY,
       "reviewers": [rv(9000001, rper("operator-a")),
                     rv(9000002, rper("operator-m-second-agent", maint=True)),
                     rv(9000003, rper("operator-c", rev=T(20, "06:00:00"))),            # revoked between approval and decision
                     rv(9000004, rper("operator-d", eff=T(21))),                          # not yet effective
                     rv(9000006, rper("operator-s")),
                     rv(9000007, rper("operator-p")),                                     # the proposer's operator
                     rv(9000008, rper("operator-h", rev=T(22))),                          # revoked after the decision
                     rv(9000009, rper("operator-x", eff=T(19, "01:00:00"), rev=T(19, "12:00:00")),
                        rper("operator-y", eff=T(19, "12:00:00")))],                     # explicit history
       "proposers": [pr_(9000101, pdecl("operator-p")),
                     pr_(9000102, pdecl("operator-maintainer", maint=True)),
                     pr_(9000104, pdecl("operator-f")),
                     pr_(9000105, pdecl("operator-late", at=T(20, "18:00:00"))),        # declared after the approval
                     pr_(9000106, pdecl("operator-q", sup=T(23)))],                     # superseded after the decision
       "sharedControl": [{"operators": ["operator-f", "operator-s"], "recorded": T(19), "note": "fixture: known shared control"}]}
REG_BLOB = ar.blob_id(json.dumps(REG).encode())
HEAD, BASE, SCRIPTS, MATHLIB = "1" * 40, "2" * 40, "3" * 40, "4" * 40
TOOLCHAIN = "leanprover/lean4:v4.36.0"
INPUTS = {"lean-toolchain": "5" * 40, "lake-manifest.json": "6" * 40, "QPCP/Defs.lean": "b1" * 20,
          "QPCP/Qudit.lean": "b2" * 20, "QPCP/Promise.lean": "b3" * 20, "QPCP/Statements.lean": "b4" * 20}
REG_COMMIT = "e" * 40
REG_BYTES = json.dumps(REG).encode()
BLOB = "a9a828366b00b091a3e761062049813013f13615"
PLAIN = "Every natural number between one and three has square at most nine."


class FakeGit:
    """Head and base commits; the statement at the head; the base's scripts tree, toolchain, manifest, inputs;
    and the registry file at each registry commit on this history ({commit: bytes})."""

    def __init__(self, registries=None):
        self.registries = {REG_COMMIT: REG_BYTES} if registries is None else dict(registries)

    def commit(self, c):
        return c in (HEAD, BASE) or c in self.registries

    def on_history(self, c):
        return self.commit(c)

    def object_at(self, c, path):
        if c == HEAD and path.startswith("QPCP/Lemmas/"):
            return BLOB
        if c == BASE:
            return {"scripts": SCRIPTS, **INPUTS}.get(path)
        if c in self.registries and path == ar.REGISTRY:
            return ar.blob_id(self.registries[c])
        return None

    def file_at(self, c, path):
        if c in self.registries and path == ar.REGISTRY:
            return self.registries[c]
        if c != BASE:
            return None
        return {"lean-toolchain": (TOOLCHAIN + "\n").encode(),
                "lake-manifest.json": json.dumps({"packages": [{"name": "mathlib", "rev": MATHLIB}]}).encode()}.get(path)


def world(sid="L900901", text=None):
    """A coherent (record, evidence, actual) for one statement."""
    text = text or f"def QPCP.Lemma.{sid} : Prop :=\n  ∀ (n : ℕ), 0 < n → n ≤ 3 → n * n ≤ 9"
    z = io.BytesIO()
    with zipfile.ZipFile(z, "w") as zf:
        zf.writestr("preview.json", json.dumps({"pr": 4242, "head_sha": HEAD, "ident": sid, "text": text,
                                                "complete": True, "characters": len(text)}))
    zbytes = z.getvalue()
    wres = json.dumps({"kind": "witness", "ident": sid, "verdict": "ACCEPTED", "reason": None, "witnessBlob": "7" * 40,
                       "witnessSha256": "8" * 64, "statementBlob": BLOB, "toolchain": TOOLCHAIN, "mathlib": MATHLIB,
                       "scriptsTree": SCRIPTS}).encode()
    body = "Approved: reasons, witness and search attached."
    appr = json.dumps({"id": 777, "user": {"id": 9000001, "login": "example-reviewer-9000001"}, "state": "APPROVED",
                       "submitted_at": T(20), "commit_id": HEAD, "body": body}).encode()
    ev = {"statement-preview.zip": zbytes, "witness.json": wres, "approval.json": appr}
    rec = {
        "schema": ar.RECORD_SCHEMA, "id": f"AR-{sid}-1", "supersedes": None, "policyVersion": POLICY["amendment"],
        "registryVersion": REG_BLOB, "registryCommit": REG_COMMIT, "attempt": "A1", "pr": 4242, "head": HEAD, "base": BASE,
        "statement": {"id": sid, "path": f"QPCP/Lemmas/{sid}.lean", "blob": BLOB, "program": "gap", "plain": PLAIN},
        "inputs": dict(INPUTS), "toolchain": TOOLCHAIN, "mathlib": MATHLIB,
        "checker": {"scripts": SCRIPTS, "run": 123456, "attempt": 1},
        "rendering": {"textSha256": sha(text), "artifact": {"run": 123456, "id": 98765, "digest": sha(zbytes)}},
        "witness": {"verdict": "ACCEPTED", "sha256": "8" * 64, "blob": "7" * 40, "statementBlob": BLOB,
                    "resultSha256": sha(wres),
                    "feasibility": {"description": "n = 1 satisfies both hypotheses jointly.", "degenerate": False},
                    "substantive": {"status": "unknown", "description": "No substantive instance found by the search recorded.",
                                    "artifactSha256": None}},
        "classification": "exercise",
        "search": {"scope": "Mathlib and this repository at the base commit.", "versions": "base and Mathlib as recorded",
                   "limits": "Name and statement-shape search only; not exhaustive.", "result": "no match located",
                   "artifactSha256": "9" * 64},
        "source": {"kind": "none", "note": "Proposed directly; no manuscript source."},
        "intendedUse": "A bound used in the gap program's counting step.", "conflicts": "none declared",
        "proposer": {"githubId": 9000101, "login": "example-proposer-9000101"},
        "reviewer": {"githubId": 9000001, "login": "example-reviewer-9000001"},
        "review": {"id": 777, "submitted": T(20), "bodySha256": sha(body), "receiptSha256": sha(appr)},
        "reasons": "The statement matches its PLAIN line and is a routine exercise.",
        "reread": {"at": T(20, "06:00:00"), "note": "Final reread of the record and its evidence before the decision."},
        "state": "valid", "decided": T(20, "12:00:00")}
    actual = {"blob": BLOB, "program": "gap", "plain": PLAIN, "inputs": dict(INPUTS)}
    return rec, ev, actual


def assess(rec, ev, actual, reg=REG, git=None, now=NOW, sid="L900901", disputed=False):
    return ar.assess(sid, rec, reg, actual=actual, ev=lambda n: ev.get(n), git=git or FakeGit(), now=now, disputed=disputed)


def mutate(obj, path, value):
    o = copy.deepcopy(obj)
    cur = o
    for k in path[:-1]:
        cur = cur[k]
    if value is KeyError:
        del cur[path[-1]]
    else:
        cur[path[-1]] = value
    return o


GOOD, EV, ACT = world()

# 1. main ---------------------------------------------------------------------------------------
main_reg = json.loads((ROOT / ar.REGISTRY).read_text())
check("1. the registry on main is valid", not ar.registry_problems(main_reg), ar.registry_problems(main_reg))
check("1. it is shipped empty, with no effective policy",
      main_reg["reviewers"] == [] and main_reg["proposers"] == [] and main_reg["sharedControl"] == [] and main_reg["policy"] is None)
check("1. it labels declarations unverified", "unverified" in main_reg["note"])
check("1. no review record, evidence or history exists on main",
      sorted(p.name for p in (ROOT / ar.RECORD_DIR).iterdir()) == ["registry.json"])
r = subprocess.run([sys.executable, "-I", str(ROOT / "scripts" / "agent_review.py"), "validate", "L1"], capture_output=True, text=True)
check("1. the offline validator on main: no record, state missing, exit 1",
      r.returncode == 1 and r.stdout.strip().endswith("STATE: missing"), (r.returncode, r.stdout, r.stderr))
check("1. the fixture registry is valid", not ar.registry_problems(REG), ar.registry_problems(REG))
st, pb = assess(GOOD, EV, ACT)
check("1. the fixture world: the good record is valid", st == "valid", (st, pb))
st, pb = assess(GOOD, EV, ACT, reg=dict(REG, policy=None))
check("1. with no effective policy (as on main), the same record is held", st == "held" and "policy" in pb[0], (st, pb))

# 2. registry -----------------------------------------------------------------------------------
dup = copy.deepcopy(REG)
d2 = copy.deepcopy(dup["reviewers"][0])
d2["periods"][0]["effective"] = T(17)
dup["reviewers"].append(d2)
rev_dup = copy.deepcopy(dup)
rev_dup["reviewers"].reverse()
for name, g in (("in one order", dup), ("reversed", rev_dup)):
    p = ar.registry_problems(g)
    check(f"2. probe: the same reviewer listed twice with contradictory dates ({name}) is rejected", any("more than once" in x for x in p), p)
    st, _ = assess(GOOD, EV, ACT, reg=g)
    check(f"2. ... and no record relying on it is valid ({name})", st == "invalid", st)
pdup = copy.deepcopy(REG)
pdup["proposers"].append(pr_(9000101, pdecl("operator-other")))
check("2. the same proposer listed twice is rejected, whatever the order",
      all(any("more than once" in x for x in ar.registry_problems(g))
          for g in (pdup, mutate(pdup, ("proposers",), list(reversed(pdup["proposers"]))))))
ov = mutate(REG, ("reviewers", 7, "periods", 0, "revoked"), T(19, "18:00:00"))
check("2. overlapping periods are rejected", any("overlap" in x for x in ar.registry_problems(ov)), ar.registry_problems(ov))
ov2 = mutate(REG, ("reviewers", 7, "periods"), list(reversed(REG["reviewers"][7]["periods"])))
check("2. an explicit history given in reverse order is still valid and gives the same verdicts",
      not ar.registry_problems(ov2) and all(ar.eligibility(ov2, 9000101, 9000009, t) == ar.eligibility(REG, 9000101, 9000009, t)
                                            for t in (T(19, "06:00:00"), T(20))))
two_open = mutate(REG, ("reviewers", 7, "periods", 0, "revoked"), None)
check("2. two open periods are rejected", any("overlap" in x or "open" in x for x in ar.registry_problems(two_open)),
      ar.registry_problems(two_open))
for bad in ("2026-99-18T00:00:00Z", "2026-02-30T00:00:00Z", "2026-12-18T25:00:00Z", "18 Dec 2026"):
    g = mutate(REG, ("reviewers", 0, "periods", 0, "effective"), bad)
    try:
        p = ar.registry_problems(g)
        st, pb = assess(GOOD, EV, ACT, reg=g)
        check(f"2. robustness probe: a malformed or impossible registry instant {bad!r} is a validation error, never an exception",
              any("instant" in x for x in p) and st == "invalid", (p, st))
    except Exception as e:  # noqa: BLE001
        check(f"2. robustness probe: a malformed or impossible registry instant {bad!r} is a validation error, never an exception", False, repr(e))
check("2. robustness: an impossible policy instant is a validation error", bool(ar.registry_problems(mutate(REG, ("policy", "effective"), "2026-13-01T00:00:00Z"))))

# 3. eligibility and chronology -------------------------------------------------------------------
A, D = T(20), T(20, "12:00:00")
for desc, prop, rev, want, why in (
        ("an outside reviewer of an outside proposal", 9000101, 9000001, "eligible", ""),
        ("a proposer with no declaration", 9000999, 9000001, "hold", "no operator declaration"),
        ("a proposer declared only after the approval (and decision)", 9000105, 9000001, "hold", "must precede the review"),
        ("an unlisted reviewer", 9000101, 9000999, "not eligible", "not listed"),
        ("a reviewer not yet effective at the approval", 9000101, 9000004, "not eligible", "not eligible when the approval"),
        ("a reviewer revoked after the approval but before the decision", 9000101, 9000003, "not eligible", "ended before the decision"),
        ("the same declared operator", 9000101, 9000007, "disqualified", "same operator"),
        ("a known shared control", 9000104, 9000006, "disqualified", "share control"),
        ("a maintainer-origin proposal with a maintainer-operated reviewer", 9000102, 9000002, "disqualified", "not the maintainer"),
        ("a maintainer-origin proposal with an outside reviewer", 9000102, 9000001, "eligible", ""),
        ("a maintainer-operated reviewer of an outside proposal (internal)", 9000101, 9000002, "eligible", "internal"),
        ("explicit history: the period in force at the approval counts", 9000101, 9000009, "eligible", "")):
    got = ar.eligibility(REG, prop, rev, A, D)
    check(f"3. {desc}: {want}", got[0] == want and why in got[1], got)
check("3. the same account is disqualified",
      ar.eligibility(dict(REG, proposers=REG["proposers"] + [pr_(9000001, pdecl("operator-z"))]), 9000001, 9000001, A, D)[0] == "disqualified")
check("3. a decision before its approval is not eligible", ar.eligibility(REG, 9000101, 9000001, A, T(19, "23:00:00"))[0] == "not eligible")


def with_reviewer(rec, ev, gid):
    """The record and receipt re-bound to another reviewer account."""
    rec = mutate(rec, ("reviewer", "githubId"), gid)
    ap = json.loads(ev["approval.json"])
    ap["user"] = {"id": gid, "login": f"example-reviewer-{gid}"}
    ev = dict(ev, **{"approval.json": json.dumps(ap).encode()})
    rec["review"]["receiptSha256"] = sha(ev["approval.json"])
    return rec, ev


rec3, ev3 = with_reviewer(GOOD, EV, 9000003)
st, pb = assess(rec3, ev3, ACT)
check("3. probe: an approval given before revocation cannot support a decision after it", st == "invalid" and "ended" in pb[0], (st, pb))
st, pb = assess(mutate(GOOD, ("proposer", "githubId"), 9000105), EV, ACT)
check("3. probe: a proposer declaration dated after the review and decision holds the decision", st == "held", (st, pb))
st, pb = assess(mutate(GOOD, ("decided",), T(19, "23:00:00")), EV, ACT)
check("3. probe: a decision earlier than its approval is invalid", st == "invalid" and "chronology" in pb[0], (st, pb))
st, pb = assess(mutate(GOOD, ("reread", "at"), T(20, "13:00:00")), EV, ACT)
check("3. a reread after the decision is invalid", st == "invalid", (st, pb))
st, pb = assess(mutate(GOOD, ("decided",), T(26)), EV, ACT)
check("3. a decision in the future is invalid", st == "invalid", (st, pb))
st, pb = assess(mutate(GOOD, ("review", "submitted"), T(18)), EV, ACT)
check("3. an approval before the policy was effective is invalid", st == "invalid", (st, pb))
rec8, ev8 = with_reviewer(GOOD, EV, 9000008)
check("3. a reviewer revoked after the decision: valid before the revocation", assess(rec8, ev8, ACT, now=datetime(2026, 12, 21))[0] == "valid")
st, pb = assess(rec8, ev8, ACT)
check("3. ... and `reassess` (never shown as valid) once revoked", st == "reassess", (st, pb))
st, pb = assess(mutate(GOOD, ("proposer", "githubId"), 9000106), EV, ACT)
check("3. a proposer declaration superseded after the decision: `reassess`", st == "reassess", (st, pb))
REV_REG = {**REG, **{k: list(reversed(REG[k])) for k in ("reviewers", "proposers", "sharedControl")}}
for name, g in (("as listed", REG), ("every list reversed", REV_REG)):
    check(f"3. reordered registry ({name}): the same verdicts",
          [ar.eligibility(g, p_, r_, A, D)[0] for p_, r_ in ((9000101, 9000001), (9000101, 9000003), (9000105, 9000001), (9000104, 9000006))]
          == ["eligible", "not eligible", "hold", "disqualified"])

# 4. records: schema ------------------------------------------------------------------------------
check("4. the good record is schema-valid", not ar.record_problems(GOOD), ar.record_problems(GOOD))
bare = {"schema": ar.RECORD_SCHEMA, "review": GOOD["review"], "reviewer": GOOD["reviewer"]}
cases = [("a bare approval", bare), ("the old schema", mutate(GOOD, ("schema",), "qpcp-agent-review-record/1"))]
for path in (("statement", "plain"), ("intendedUse",), ("reasons",), ("conflicts",), ("search", "scope"), ("search", "limits"),
             ("witness", "feasibility", "description"), ("witness", "substantive", "description"), ("toolchain",),
             ("reread", "note")):
    for empty in ("", "TBD", "-", "N/A"):
        cases.append((f"heading {'.'.join(path)} = {empty!r}", mutate(GOOD, path, empty)))
cases += [
    ("a missing heading", mutate(GOOD, ("search",), KeyError)),
    ("a free-text policy version", mutate(GOOD, ("policyVersion",), "pilot amendment draft of 18 December 2026")),
    ("a witness not accepted", mutate(GOOD, ("witness", "verdict"), "REJECTED")),
    ("a witness for another statement blob", mutate(GOOD, ("witness", "statementBlob"), "e" * 40)),
    ("a program other than gap", mutate(GOOD, ("statement", "program"), "locality")),
    ("a short head id", mutate(GOOD, ("head",), "1" * 12)),
    ("a Mathlib version that is not a commit", mutate(GOOD, ("mathlib",), "different-library-version")),
    ("an unknown state", mutate(GOOD, ("state",), "reviewed")),
    ("an impossible decision date", mutate(GOOD, ("decided",), "2026-02-30T00:00:00Z")),
    ("an impossible approval date", mutate(GOOD, ("review", "submitted"), "2026-99-18T00:00:00Z")),
    ("an unknown classification", mutate(GOOD, ("classification",), "important")),
    ("a program target with only an unknown substantive case", mutate(GOOD, ("classification",), "program-target")),
    ("a program target whose substantive case is not applicable",
     mutate(mutate(GOOD, ("classification",), "program-target"), ("witness", "substantive", "status"), "not-applicable")),
    ("a kernel-checked substantive case (disabled in this pilot)", mutate(GOOD, ("witness", "substantive", "status"), "kernel-checked")),
    ("a kernel-checked substantive case with an artifact digest (disabled in this pilot)",
     mutate(mutate(mutate(GOOD, ("witness", "substantive", "status"), "kernel-checked"), ("witness", "substantive", "artifactSha256"), "0" * 64),
            ("classification",), "program-target")),
    ("a prose assessment claiming an artifact", mutate(mutate(GOOD, ("witness", "substantive", "status"), "assessed"),
                                                       ("witness", "substantive", "artifactSha256"), "0" * 64)),
    ("feasibility without the degenerate flag", mutate(GOOD, ("witness", "feasibility", "degenerate"), KeyError)),
    ("a rendering artifact from another run", mutate(GOOD, ("rendering", "artifact", "run"), 1)),
    ("a typed review state in place of a receipt", mutate(GOOD, ("review", "state"), "APPROVED")),
]
for desc, rec in cases:
    check(f"4. fails schema: {desc}", bool(ar.record_problems(rec)))
assessed_target = mutate(mutate(GOOD, ("classification",), "program-target"), ("witness", "substantive", "status"), "assessed")
check("4. a program target with a prose-assessed substantive instance is schema-valid (assessed: the only route to a program target)",
      not ar.record_problems(assessed_target))
st, pb = assess(assessed_target, EV, ACT)
check("4. ... and valid with its evidence", st == "valid", (st, pb))
s113 = mutate(mutate(GOOD, ("witness", "feasibility"), {"description": "The empty instance: one index, no operators, no matching.",
                                                         "degenerate": True}), ("witness", "substantive", "status"), "unknown")
check("4. an S113-style empty feasibility witness with substantive `unknown` can be an exercise but never a program target",
      not ar.record_problems(s113) and bool(ar.record_problems(mutate(s113, ("classification",), "program-target"))))

# 5. evidence (evidence) ---------------------------------------------------------------------------------
check("5. a schema-valid record is not by itself a supported decision: with no evidence it is held",
      not ar.record_problems(GOOD) and assess(GOOD, {}, ACT)[0] == "held")
for name in ("statement-preview.zip", "witness.json", "approval.json"):
    st, pb = assess(GOOD, {k: v for k, v in EV.items() if k != name}, ACT)
    check(f"5. missing evidence {name}: held", st == "held" and any("not captured" in x for x in pb), (st, pb))
import tempfile
with tempfile.TemporaryDirectory() as td:
    st, pb = ar.assess("L900901", GOOD, REG, actual=ACT, ev=EV.get, git=ar.GitView(td), now=NOW)
    check("5. a plain export (no Git): held, never invalid", st == "held" and "truncated" in " ".join(pb), (st, pb))
check("5. Git unavailable: held", ar.assess("L900901", GOOD, REG, actual=ACT, ev=EV.get, git=None, now=NOW)[0] == "held")
other = "def QPCP.Lemma.L900901 : Prop := False"
st, pb = assess(mutate(GOOD, ("rendering", "textSha256"), sha(other)), EV, ACT)
check("5. probe: an unrelated rendering with its own valid hash is invalid (it is not the captured artifact's text)",
      st == "invalid" and "rendering" in pb[0], (st, pb))
# Documented limit: offline validation proves consistency, not provenance. A fabricated, self-consistent preview
# artifact for this PR and head, its digest bound into the record, passes offline; provenance comes from the
# maintainer's capture at the reread (GitHub's reported artifact digest and review object), repeated by the audit.
fake_rec, fake_ev, _ = world(text=other)
st, pb = assess(mutate(GOOD, ("rendering",), fake_rec["rendering"]),
                dict(EV, **{"statement-preview.zip": fake_ev["statement-preview.zip"]}), ACT)
check("5. LIMIT (documented): a fabricated self-consistent artifact with its digest bound passes offline - "
      "provenance is the capture's job, not this check's", st == "valid", (st, pb))
for desc, path, value in (("head", ("head",), "a" * 40), ("base", ("base",), "b" * 40), ("checker scripts", ("checker", "scripts"), "c" * 40),
                          ("Mathlib", ("mathlib",), "d" * 40), ("toolchain", ("toolchain",), "leanprover/lean4:v4.0.0"),
                          ("input", ("inputs", "lake-manifest.json"), "e" * 40)):
    st, pb = assess(mutate(GOOD, path, value), EV, ACT)
    check(f"5. probe: an arbitrary well-shaped {desc} is invalid", st == "invalid", (st, pb))
for desc, f, fix in (
        ("a receipt for another reviewer", "approval.json", lambda a: dict(a, user={"id": 9000002})),
        ("a receipt not APPROVED (dismissed)", "approval.json", lambda a: dict(a, state="DISMISSED")),
        ("a receipt for another commit", "approval.json", lambda a: dict(a, commit_id="f" * 40)),
        ("a witness result REJECTED", "witness.json", lambda w: dict(w, verdict="REJECTED")),
        ("a witness result for another statement", "witness.json", lambda w: dict(w, statementBlob="e" * 40)),
        ("a witness result from another Mathlib", "witness.json", lambda w: dict(w, mathlib="d" * 40))):
    ev = dict(EV)
    ev[f] = json.dumps(fix(json.loads(EV[f]))).encode()
    rec = copy.deepcopy(GOOD)
    if f == "approval.json":
        rec["review"]["receiptSha256"] = sha(ev[f])
    else:
        rec["witness"]["resultSha256"] = sha(ev[f])
    st, pb = assess(rec, ev, ACT)
    check(f"5. {desc} (its digest re-bound) is invalid", st == "invalid", (st, pb))
st, pb = assess(GOOD, dict(EV, **{"approval.json": EV["approval.json"] + b" "}), ACT)
check("5. a changed receipt (no longer the bound digest) is invalid", st == "invalid", (st, pb))
st, pb = assess(GOOD, dict(EV, **{"statement-preview.zip": b"not a zip"}), ACT)
check("5. a changed preview artifact is invalid", st == "invalid", (st, pb))
st, pb = assess(mutate(GOOD, ("registryVersion",), "f" * 40), EV, ACT)
check("5. a registry version the registry never had is invalid", st == "invalid", (st, pb))
reg_more = dict(REG, reviewers=REG["reviewers"] + [rv(9000010, rper("operator-n"))])
blob_more = ar.blob_id(json.dumps(reg_more).encode())
MORE_COMMIT, LOST_COMMIT = "f1" * 20, "f2" * 20
st, pb = assess(GOOD, EV, ACT, reg=reg_more, git=FakeGit({REG_COMMIT: REG_BYTES, MORE_COMMIT: json.dumps(reg_more).encode()}))
check("5. an unrelated later registry change does not force reassessment", st == "valid", (st, pb))
lost = mutate(reg_more, ("reviewers", 0, "periods", 0, "revoked"), T(20, "01:00:00"))
lost_bytes = json.dumps(lost).encode()
st, pb = assess(mutate(mutate(GOOD, ("registryVersion",), ar.blob_id(lost_bytes)), ("registryCommit",), LOST_COMMIT), EV, ACT,
                reg=lost, git=FakeGit({REG_COMMIT: REG_BYTES, LOST_COMMIT: lost_bytes}))
check("5. changing only registryVersion does not revalidate a record whose reviewer lost eligibility", st == "invalid", (st, pb))
pred = json.dumps({"fixture": "predecessor"}).encode()
succ = mutate(mutate(GOOD, ("supersedes",), {"id": "AR-L900901-1", "blob": ar.blob_id(pred)}), ("id",), "AR-L900901-2")
check("5. a corrected decision keeps its predecessor: valid when kept",
      assess(succ, dict(EV, **{"history:AR-L900901-1": pred}), ACT)[0] == "valid")
check("5. ... held when the predecessor is not kept", assess(succ, EV, ACT)[0] == "held")
check("5. ... invalid when the kept predecessor differs", assess(succ, dict(EV, **{"history:AR-L900901-1": pred + b" "}), ACT)[0] == "invalid")
for desc, key, value in (("the statement file", "blob", "d" * 40), ("PROGRAM (probe)", "program", "locality"),
                         ("PLAIN (probe)", "plain", "A different PLAIN sentence from the actual statement file."),
                         ("an input (dependency)", "inputs", dict(INPUTS, **{"QPCP/Defs.lean": "f" * 40}))):
    st, pb = assess(GOOD, EV, dict(ACT, **{key: value}))
    check(f"5. {desc} changed since the decision: stale (reliance suspended)", st == "stale", (st, pb))
for state in ("suspended", "superseded", "disputed"):
    check(f"5. a {state} record is not valid", assess(mutate(GOOD, ("state",), state), EV, ACT)[0] == state)
check("5. a disputed statement is not valid", assess(GOOD, EV, ACT, disputed=True)[0] == "disputed")
for desc, rec in (("garbage", {"schema": ar.RECORD_SCHEMA, "statement": 5}), ("a list", [1, 2]),
                  ("an impossible date", mutate(GOOD, ("decided",), "2026-12-32T00:00:00Z"))):
    try:
        st, _ = assess(rec, EV, ACT)
        check(f"5. robustness: {desc} gives `invalid`, not an exception", st == "invalid", st)
    except Exception as e:  # noqa: BLE001
        check(f"5. robustness: {desc} gives `invalid`, not an exception", False, repr(e))

# 6. display ------------------------------------------------------------------------------------
show = lambda rec, ev=EV, act=ACT, **kw: ar.review_of("L900901", rec, REG, actual=act, ev=lambda n: ev.get(n), git=FakeGit(), now=NOW,
                                                      record_commit="c" * 40, **kw)
good = show(GOOD)
check("6. a valid record shows exactly the label, its classification and substantive status, and a pinned record",
      good["reviewClass"] == "agent-reviewed" and good["reviewLabel"] == ar.LABEL and good["reviewRecord"] == "admissions/agent-review/L900901.json"
      and good["reviewRecordCommit"] == "c" * 40 and good["reviewClassification"] == "exercise" and good["reviewSubstantive"] == "unknown", good)
for desc, got, state in (("missing", show(None), "missing"), ("invalid", show(bare), "invalid"), ("held", show(GOOD, ev={}), "held"),
                         ("stale", show(GOOD, act=dict(ACT, plain="Other.")), "stale"), ("reassess", show(rec8, ev=ev8), "reassess"),
                         ("suspended", show(mutate(GOOD, ("state",), "suspended")), "suspended"),
                         ("disputed", show(GOOD, disputed=True), "disputed")):
    check(f"6. {desc}: never shown as reviewed, no classification", got["reviewClass"] == "none" and got["reviewState"] == state
          and "not shown as reviewed" in got["reviewLabel"] and got["reviewClassification"] is None, got)
check("6. a maintainer-operated reviewer is marked internal", ar.eligibility(REG, 9000101, 9000002, A, D)[1] == ar.INTERNAL_NOTE)
check("6. a founding step never takes the class", ar.review_of("S113", GOOD, REG, actual=ACT, ev=EV.get, git=FakeGit(), now=NOW) is None)
js = (ROOT / "docs" / "assets" / "site.js").read_text()
check("6. the site's label is the feed's", f'var REVIEW_LABEL = "{ar.LABEL}";' in js)
check("6. the site's not-reviewed texts are the feed's, every state", all(f'{k}: {json.dumps(v)}' in js for k, v in ar.NOT_REVIEWED.items()))
check("6. the site shows the label only for a valid agent-reviewed record",
      'if (s.reviewClass === "agent-reviewed" && s.reviewState === "valid" && s.reviewRecord) return REVIEW_LABEL;' in js)
step = (ROOT / "docs" / "step.html").read_text()
check("6. the step page links the record at the judged commit, never at main",
      '"/blob/" + s.reviewRecordCommit + "/" + s.reviewRecord' in step and '"/blob/main/" + s.reviewRecord' not in step)
check("6. the step page shows the classification line", "Q.reviewClassLine(s)" in step)
check("6. the step page uses the review line, not `reviewed`, for a contributed statement", 's.origin === "contributed" ? Q.reviewLine(s) :' in step)

# 7. feed: the real builder ------------------------------------------------------------------------
bspec = importlib.util.spec_from_file_location("build_status", ROOT / "scripts" / "build_status.py")
bs = importlib.util.module_from_spec(bspec)
bspec.loader.exec_module(bs)


def issue(n, labels):
    return {"number": n, "title": f"L{n}", "state": "open", "labels": [{"name": l} for l in labels],
            "html_url": f"https://example.invalid/issues/{n}", "assignees": [], "created_at": "2026-12-18T00:00:00Z",
            "user": {"login": f"example-proposer-{n}"}}


def lemma(sid, title, program="gap", rec=True, ev=None, recfix=None):
    r, e, a = world(sid)
    if recfix:
        r = recfix(r)
    use = ev if ev is not None else e
    return {"id": sid, "program": program, "title": title, "blob": BLOB, "reviewRecord": r if rec else None,
            "reviewActual": dict(a, program=program, plain=title), "reviewEvidence": (lambda n, use=use: use.get(n)),
            "reviewRecordCommit": "c" * 40 if rec else None}


base_tree = bs.read_tree(ROOT)
check("7. on main the tree carries Git for the validator", type(base_tree.get("agentGit")).__name__ == "GitView")
tree = copy.deepcopy(base_tree)
tree["agentRegistry"], tree["agentGit"] = REG, FakeGit()
tree["lemmas"] = list(tree["lemmas"]) + [
    lemma("L904", PLAIN), lemma("L905", "fixture: no record", rec=False),
    lemma("L906", "A different PLAIN sentence from the actual statement file."),
    lemma("L907", PLAIN, program="locality"),
    lemma("L908", PLAIN, recfix=lambda r: mutate(r, ("decided",), "2026-99-18T00:00:00Z")),
    lemma("L909", PLAIN, ev={})]
plain_doc = bs.assemble(copy.deepcopy(tree), [issue(n, []) for n in range(904, 910)], [], [], [], now=NOW, record=None, repo="o/r")
labelled = bs.assemble(copy.deepcopy(tree), [issue(904, ["human-reviewed"]), issue(905, ["human-reviewed"])] + [issue(n, []) for n in range(906, 910)],
                       [], [], [], now=NOW, record=None, repo="o/r")
main_only = bs.assemble(copy.deepcopy(base_tree), [], [], [], [], record=None, repo="o/r")
row = lambda doc, sid: next((x for x in doc["steps"] if x["id"] == sid), None)
for doc, name in ((plain_doc, "without"), (labelled, "with a human-reviewed label")):
    a = row(doc, "L904")
    check(f"7. ({name}) a valid record: agent-reviewed, label exact, pinned link, classification, never `reviewed`",
          a and a["origin"] == "contributed" and a["reviewClass"] == "agent-reviewed" and a["reviewLabel"] == ar.LABEL
          and a["reviewRecordCommit"] == "c" * 40 and a["reviewClassification"] == "exercise" and a["reviewed"] is False, a)
    for sid, state, desc in (("L905", "missing", "no record"), ("L906", "stale", "PLAIN differs from the record (probe)"),
                             ("L907", "stale", "PROGRAM differs from the record (probe)"),
                             ("L908", "invalid", "robustness: a malformed decision date, this row only"), ("L909", "held", "no evidence")):
        x = row(doc, sid)
        check(f"7. ({name}) {sid} {desc}: {state}, not reviewed", x and x["reviewState"] == state and x["reviewClass"] == "none"
              and x["reviewed"] is False, x and (x["reviewState"], x.get("reviewProblems")))
    check(f"7. ({name}) counts: one agent-reviewed, six contributed", doc["count"]["agentReviewed"] == {"total": 1, "proved": 0, "refuted": 0}
          and doc["count"]["reviewClass"]["agent-reviewed"] == 1 and doc["count"]["origin"]["contributed"] == 6,
          (doc["count"]["agentReviewed"], doc["count"]["origin"]))
check("7. a human-reviewed label changes no class, count or subtotal",
      plain_doc["count"]["reviewClass"] == labelled["count"]["reviewClass"]
      and plain_doc["count"]["agentReviewed"] == labelled["count"]["agentReviewed"])
srows = [x for x in main_only["steps"] if x["id"].startswith("S")]
check("7. on main's tree every S step keeps its admission and takes no agent-review class",
      srows and all(x["origin"] == "maintainer" and x["reviewClass"] in ("maintainer-admitted", "unclassified")
                    and x["reviewLabel"] is None and (x["reviewClass"] == "maintainer-admitted") == bool(x["admission"]) for x in srows))
check("7. on main's tree nothing is agent-reviewed", main_only["count"]["agentReviewed"]["total"] == 0)
try:
    json.dumps(plain_doc)
    check("7. the feed stays serializable", True)
except (TypeError, ValueError) as e:
    check("7. the feed stays serializable", False, repr(e))

# 8. site counts (counts) ---------------------------------------------------------------------------------
DRIVER = r"""
var feed = {
  steps: [{id:'L1', program:'gap', status:'proved', verified:null, origin:'contributed', reviewClass:'agent-reviewed', reviewState:'valid'},
          {id:'L2', program:'gap', status:'refuted', verified:null, origin:'contributed', reviewClass:'agent-reviewed', reviewState:'valid'},
          {id:'L3', program:'gap', status:'proved', verified:{path:'QPCP/Proofs/L3.lean', blob:'x'}, origin:'contributed',
           reviewClass:'agent-reviewed', reviewState:'valid'},
          {id:'L4', program:'gap', status:'proved', verified:null, origin:'contributed', reviewClass:'none', reviewState:'missing'}],
  count: {proved:3, refuted:1, unknown:0, agentReviewed:{total:3, proved:2, refuted:1}},
  programs:[{id:'gap', count:{proved:3, refuted:1, unknown:0}}], people:{}
};
window.QPCP._enforceVerified(feed);
OUT(JSON.stringify({a: feed.count.agentReviewed, proved: feed.count.proved, refuted: feed.count.refuted,
                    line: window.QPCP.reviewCounts(feed.count)}));
"""
site = (ROOT / "docs" / "assets" / "site.js").read_text()
node = shutil.which("node")
jsc = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"
prelude = "var window = {}; var sessionStorage = {getItem: function(){return null;}, setItem: function(){}};\n"
if node:
    r = subprocess.run([node, "-e", prelude + "var OUT = console.log;\n" + site + DRIVER], capture_output=True, text=True)
elif Path(jsc).is_file():
    r = subprocess.run([jsc, "-e", prelude + "var OUT = print;\n" + site + DRIVER], capture_output=True, text=True)
else:
    r = None
    print("  skip  8. no JavaScript runtime here (CI has Node)")
if r is not None:
    try:
        out = json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        out = {"error": r.stdout + r.stderr}
    check("8. counts probe: unverified proved and refuted rows leave the agent-reviewed subtotal; the verified proof stays; the total is kept",
          out.get("a") == {"total": 3, "proved": 1, "refuted": 0} and out.get("proved") == 1 and out.get("refuted") == 0, out)
    check("8. counts: the displayed subtotal agrees", out.get("line") == "Agent-reviewed statements, counted apart: 3 (1 proved, 0 refuted).", out)


# 9. The scripts tree id recorded with a witness result is Git's own tree id, computed without a process.
vspec = importlib.util.spec_from_file_location("sandbox_verify_tree", ROOT / "scripts" / "sandbox_verify.py")
sv = importlib.util.module_from_spec(vspec)
vspec.loader.exec_module(sv)
with tempfile.TemporaryDirectory() as td:
    tree = Path(td) / "t"
    (tree / "sub" / "deeper").mkdir(parents=True)
    (tree / "empty").mkdir()
    (tree / "a.py").write_text("print(1)\n")
    (tree / "run.sh").write_text("#!/bin/sh\n")
    (tree / "run.sh").chmod(0o755)
    (tree / "sub" / "b.txt").write_bytes(b"\x00binary\n")
    (tree / "sub" / "deeper" / "c").write_text("c")
    (tree / "sub.x").write_text("orders after the folder sub/ in Git")
    (tree / "link").symlink_to("a.py")
    (tree / "__pycache__").mkdir()
    (tree / "__pycache__" / "a.pyc").write_bytes(b"x")
    (tree / ".DS_Store").write_bytes(b"x")
    (tree / ".gitignore").write_text("__pycache__/\n.DS_Store\n")
    g = ["git", "-C", str(tree), "-c", "core.fileMode=true", "-c", "core.symlinks=true"]
    subprocess.run(g[:3] + ["init", "-q"], check=True)
    subprocess.run(g + ["add", "-A"], check=True)
    want = subprocess.run(g + ["write-tree"], check=True, capture_output=True, text=True).stdout.strip()
    check("9. the computed scripts tree id equals Git's (modes, symlink, nesting, name order; __pycache__, .DS_Store and empty folders left out)",
          sv._git_tree_id(tree) == want, (sv._git_tree_id(tree), want))
    (tree / "a.py").write_text("print(2)\n")
    check("9. an uncommitted change gives a different tree id", sv._git_tree_id(tree) != want)
real = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--", "scripts"], capture_output=True, text=True)
if real.returncode == 0 and not real.stdout.strip():
    head = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD:scripts"], capture_output=True, text=True).stdout.strip()
    check("9. for this clean checkout, checker_versions() reports HEAD's scripts tree", sv.checker_versions()["scriptsTree"] == head,
          (sv.checker_versions()["scriptsTree"], head))
else:
    print("  skip  9. scripts/ has uncommitted changes or no Git here; the fixture comparison above still ran")


# 10. Pilot revision 2: inputs, the substantive case, the review-time registry, the rendering's
#     completeness and maintainer-origin proposals.
cspec = importlib.util.spec_from_file_location("check_for_review", ROOT / "scripts" / "check.py")
ck = importlib.util.module_from_spec(cspec)
cspec.loader.exec_module(ck)
SPELLINGS = (("a trailing comment", "import QPCP.Qudit -- trusted definitions"),
             ("several modules on one line", "import QPCP.Qudit QPCP.Defs"),
             ("the plain form", "import QPCP.Qudit"))
lemma_src = lambda line: ("/-\nPROGRAM: gap\nPLAIN: " + PLAIN + "\n-/\n" + line +
                          "\nnamespace QPCP.Lemma\ndef L900901 : Prop := ∀ (n : ℕ), 0 < n → n ≤ 3 → n * n ≤ 9\nend QPCP.Lemma\n")
with tempfile.TemporaryDirectory() as td:
    t = Path(td)
    for f in ar.REQUIRED_INPUTS:
        (t / f).parent.mkdir(parents=True, exist_ok=True)
        (t / f).write_bytes((ROOT / f).read_bytes())
    (t / "QPCP" / "Lemmas").mkdir(parents=True)
    for label, line in SPELLINGS:
        src = lemma_src(line)
        try:
            ck.scan_source("lemma", "L900901", data=src.encode())
            scanned = "accepted"
        except Exception as e:  # noqa: BLE001
            scanned = f"{type(e).__name__}: {e}"
        (t / "QPCP" / "Lemmas" / "L900901.lean").write_text(src)
        before = ar.actual_of(t, "L900901")["inputs"]
        check(f"10. inputs ({label}, scanner: {scanned[:40]}): every maintainer module, the toolchain and the manifest are inputs",
              set(before) == set(ar.REQUIRED_INPUTS) and None not in before.values(), before)
        defs = t / "QPCP" / "Defs.lean"
        keep = defs.read_bytes()
        defs.write_bytes(keep + b"\n-- changed upstream input\n")
        after = ar.actual_of(t, "L900901")["inputs"]
        defs.write_bytes(keep)
        check(f"10. inputs ({label}): a change to Defs, reached only through Qudit, changes the inputs",
              after["QPCP/Defs.lean"] != before["QPCP/Defs.lean"] and after["QPCP/Qudit.lean"] == before["QPCP/Qudit.lean"])
    (t / "QPCP" / "Promise.lean").unlink()
    check("10. inputs: a required module missing on the tree is recorded as missing",
          ar.actual_of(t, "L900901")["inputs"]["QPCP/Promise.lean"] is None)
st, pb = assess(GOOD, EV, dict(ACT, inputs=dict(INPUTS, **{"QPCP/Defs.lean": "f" * 40})))
check("10. inputs: a changed transitive dependency (Defs) makes the decision stale", st == "stale", (st, pb))
st, pb = assess(GOOD, EV, dict(ACT, inputs=dict(INPUTS, **{"QPCP/Promise.lean": None})))
check("10. inputs: a required input missing now holds", st == "held" and "missing" in " ".join(pb), (st, pb))
check("10. inputs: a record that omits a maintainer module is malformed",
      ar.record_problems(mutate(GOOD, ("inputs", "QPCP/Promise.lean"), KeyError)) != [])

r = mutate(mutate(GOOD, ("classification",), "program-target"), ("witness", "substantive"),
           {"status": "kernel-checked", "description": "A nondegenerate substantive case, claimed by the record.",
            "artifactSha256": sha(EV["witness.json"])})
st, pb = assess(r, dict(EV, **{"substantive.json": EV["witness.json"]}), ACT)
check("10. substantive case probe: the feasibility receipt copied as a kernel-checked substantive one never gives a program target",
      st != "valid" and "disabled" in " ".join(pb), (st, pb))
other = json.dumps({"kind": "witness", "ident": "L999999", "verdict": "ACCEPTED", "statementBlob": "0" * 40,
                    "toolchain": "unrelated", "scriptsTree": "0" * 40}).encode()
r = mutate(mutate(GOOD, ("classification",), "program-target"), ("witness", "substantive"),
           {"status": "kernel-checked", "description": "A substantive instance, claimed to have been checked.",
            "artifactSha256": sha(other)})
st, pb = assess(r, dict(EV, **{"substantive.json": other}), ACT)
check("10. substantive case probe: a receipt naming another statement never gives a stronger label", st != "valid", (st, pb))
check("10. substantive case: assessed, unknown and not-applicable remain", set(ar.SUBSTANTIVE) == {"assessed", "unknown", "not-applicable"})

main_bytes = (ROOT / ar.REGISTRY).read_bytes()
EMPTY_COMMIT = "f3" * 20
r = mutate(mutate(GOOD, ("registryVersion",), ar.blob_id(main_bytes)), ("registryCommit",), EMPTY_COMMIT)
st, pb = assess(r, EV, ACT, git=FakeGit({EMPTY_COMMIT: main_bytes}))
check("10. review-time registry probe: a review-time registry with no policy and no reviewers cannot authorize the approval, "
      "whatever the current registry says", st == "invalid" and "no effective policy" in " ".join(pb), (st, pb))
no_rev = dict(REG, reviewers=[x for x in REG["reviewers"] if x["githubId"] != 9000001])
nb = json.dumps(no_rev).encode()
r = mutate(mutate(GOOD, ("registryVersion",), ar.blob_id(nb)), ("registryCommit",), EMPTY_COMMIT)
st, pb = assess(r, EV, ACT, git=FakeGit({EMPTY_COMMIT: nb}))
check("10. review-time registry: a reviewer absent from the review-time registry is not authorized by a later registry",
      st == "invalid" and "not listed" in " ".join(pb), (st, pb))
other_pol = dict(REG, policy=dict(POLICY, amendment="https://example.invalid/another-amendment"))
ob = json.dumps(other_pol).encode()
r = mutate(mutate(GOOD, ("registryVersion",), ar.blob_id(ob)), ("registryCommit",), EMPTY_COMMIT)
st, pb = assess(r, EV, ACT, git=FakeGit({EMPTY_COMMIT: ob}))
check("10. review-time registry: a review-time registry under another amendment does not authorize the approval", st == "invalid", (st, pb))

r = mutate(mutate(GOOD, ("registryVersion",), ar.blob_id(ob)), ("registryCommit",), EMPTY_COMMIT)
st, pb = assess(r, EV, ACT, git=FakeGit({EMPTY_COMMIT: nb}))
check("10. review-time registry: a registryVersion that is not the registry blob at registryCommit is invalid",
      st == "invalid" and "not the registry file at the recorded registry commit" in " ".join(pb), (st, pb))


class OffHistory(FakeGit):
    def on_history(self, c):
        return c in (HEAD, BASE)


st, pb = assess(GOOD, EV, ACT, git=OffHistory())
check("10. review-time registry: a registry commit that is not on this history is invalid", st == "invalid" and "history" in " ".join(pb), (st, pb))
later = mutate(REG, ("reviewers", 0, "periods", 0, "revoked"), T(22))
st_then, _ = assess(GOOD, EV, ACT, reg=later, now=datetime(2026, 12, 21))
st_now, pb_now = assess(GOOD, EV, ACT, reg=later, now=NOW)
check("10. review-time registry: a legitimate revocation after the decision keeps the history valid (valid before it, `reassess` after)",
      st_then == "valid" and st_now == "reassess", (st_then, st_now, pb_now))
with tempfile.TemporaryDirectory() as td:
    g = Path(td)
    git = lambda *a: subprocess.run(["git", "-C", str(g), "-c", "user.name=fixture", "-c", "user.email=fixture@example.invalid", *a],
                                    capture_output=True, text=True, check=True).stdout.strip()
    git("init", "-q")
    (g / ar.REGISTRY).parent.mkdir(parents=True)
    (g / ar.REGISTRY).write_bytes(REG_BYTES)
    git("add", "-A")
    git("commit", "-q", "-m", "registry at the review")
    c1 = git("rev-parse", "HEAD")
    (g / ar.REGISTRY).write_bytes(json.dumps(later).encode())
    git("commit", "-q", "-am", "a later revocation")
    gv = ar.GitView(g)
    check("10. review-time registry (real Git): the review-time registry is read at its commit, on this history",
          gv.on_history(c1) and gv.object_at(c1, ar.REGISTRY) == REG_BLOB and gv.file_at(c1, ar.REGISTRY) == REG_BYTES
          and not gv.on_history("0" * 40))

pspec = importlib.util.spec_from_file_location("sandbox_verify_preview", ROOT / "scripts" / "sandbox_verify.py")
pv_mod = importlib.util.module_from_spec(pspec)
pspec.loader.exec_module(pv_mod)
check("10. rendering completeness: the producer's and the assessor's limits are the same", pv_mod.PREVIEW_LIMIT == ar.PREVIEW_LIMIT)
cy = (ROOT / ".github" / "workflows" / "check.yml").read_text()
packer = re.search(r'python3 -I - "\$r" "\$RUNNER_TEMP/preview/preview.json" <<\'PY\'\n(.*?)\n\s*PY\n', cy, re.S)
check("10. rendering completeness: check.yml's preview step is found, and no longer slices the text", packer is not None and "[:20000]" not in cy)
packer = textwrap.dedent(packer.group(1)) if packer else ""


def produce(printer_output, sid="L900901"):
    """The real producer (sandbox_verify.write_preview, then check.yml's packing step) on a stand-in printer
    output; returns the preview.json the check run would upload."""
    with tempfile.TemporaryDirectory() as td:
        w = Path(td)
        for d in ("ref", "result", "scratch", "logs", "capture"):
            (w / d).mkdir()

        class Env:
            work = w
            bin = w

            def inside(self, q):
                return str(q)

            def fresh_dir(self, root, name):
                q = self.work / root / name
                q.mkdir()
                return q

            def capture_path(self, n):
                return self.work / "capture" / n

            def log_path(self, n):
                return self.work / "logs" / n

            def run_sandboxed(self, *a, **kw):
                kw["stdout_path"].write_text(printer_output)
                return True, ""

        class M:
            kind, ident, export = "lemma", sid, w / "export.ndjson"

        pv_mod.write_preview(Env(), M())
        (w / "result" / "contribution.json").write_text(json.dumps({"ident": sid}))
        out = w / "preview.json"
        subprocess.run([sys.executable, "-I", "-", str(w / "result"), str(out)], input=packer, text=True, check=True,
                       env={"PR_NUMBER": "4242", "HEAD_SHA": HEAD, "PATH": "/usr/bin:/bin"})
        return json.loads(out.read_text())


def admit(preview):
    """Bind the produced preview into the good record, as a capture would, and assess it."""
    z = io.BytesIO()
    with zipfile.ZipFile(z, "w") as zf:
        zf.writestr("preview.json", json.dumps(preview))
    r = mutate(mutate(GOOD, ("rendering", "textSha256"), sha(preview["text"])), ("rendering", "artifact", "digest"), sha(z.getvalue()))
    return assess(r, dict(EV, **{"statement-preview.zip": z.getvalue()}), ACT)


short = "def QPCP.Lemma.L900901 : Prop :=\n  ∀ (n : ℕ), 0 < n → n ≤ 3 → n * n ≤ 9\n\nAXIOMS\npropext\n"
pv_short = produce(short)
check("10. rendering completeness (producer to assessor): a complete rendering is marked complete and can support a decision",
      pv_short.get("complete") is True and admit(pv_short)[0] == "valid", (pv_short, admit(pv_short)))
long = "def QPCP.Lemma.L900901 : Prop :=\n" + "  ∀ (n : Nat),\n" * 1800 + "  True\n\nAXIOMS\n"
pv_long = produce(long)
st, pb = admit(pv_long)
check("10. rendering completeness probe (producer to assessor): an over-limit rendering is marked incomplete, says so, and holds admission",
      pv_long.get("complete") is False and "truncated" in pv_long["text"] and len(pv_long["text"]) <= ar.PREVIEW_LIMIT
      and st == "held" and "complete" in " ".join(pb), (pv_long.get("complete"), len(pv_long["text"]), st, pb))
huge = "def QPCP.Lemma.L900901 : Prop :=\n  True" + " " * 250_000 + "\n"
pv_huge = produce(huge)
check("10. rendering completeness: printer output longer than what is read cannot be confirmed complete: held",
      pv_huge.get("complete") is False and admit(pv_huge)[0] == "held", pv_huge.get("complete"))
forged = dict(pv_short, complete=False)
check("10. rendering completeness: a preview that does not claim completeness holds", admit(forged)[0] == "held")
forged = dict(pv_short)
forged.pop("complete")
check("10. rendering completeness: a preview with no completeness field (the old producer) holds", admit(forged)[0] == "held")

mo = mutate(mutate(GOOD, ("proposer",), {"githubId": 9000102, "login": "example-proposer-9000102"}),
            ("reviewer",), {"githubId": 9000001, "login": "example-reviewer-9000001"})
st, pb = assess(mo, EV, ACT)
check("10. a maintainer-origin proposal is held until a trusted capture route exists, and says so",
      st == "held" and pb == [ar.MAINTAINER_ORIGIN_HELD], (st, pb))
good_view = ar.review_of("L900901", GOOD, REG, actual=ACT, ev=EV.get, git=FakeGit(), now=NOW)
site_js = (ROOT / "docs" / "assets" / "site.js").read_text()
m = re.search(r'var REVIEW_BASIS = "([^"]*)";', site_js)
check("10. the display says what a valid review rests on (captured evidence and the recorded reread), feed and site alike",
      good_view["reviewBasis"] == ar.BASIS and m is not None and m.group(1) == ar.BASIS and "REVIEW_BASIS" in site_js.split("function reviewClassLine")[1][:600])
check("10. the site no longer offers a kernel-checked substantive line",
      '"kernel-checked":' not in site_js.split("var REVIEW_SUBSTANTIVE")[1][:400])

print(f"{'FAILED' if fails else 'passed'}: {fails} failure(s)")
sys.exit(1 if fails else 0)

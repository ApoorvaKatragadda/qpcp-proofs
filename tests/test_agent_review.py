#!/usr/bin/env python3
"""Agent-review pilot: registry, eligibility, review records and display class (scripts/agent_review.py),
and the feed's separate origin / review class / proof verdict (scripts/build_status.py) and site text.

Table-driven, standard library only, no network. Fixture accounts and operators are invented
(ids 9000001...); none is a real account.

  1. The registry on main is valid, EMPTY (no reviewer, proposer or shared-control entry) and says that
     declarations are unverified; no review record exists on main.
  2. Eligibility: one eligible approval suffices; a missing or conflicting proposer declaration holds the
     proposal; an unlisted, not-yet-effective, revoked or conflicting reviewer is not eligible; the same
     account, the same declared operator or a known shared control disqualifies; a maintainer-origin
     proposal needs a reviewer whose declared operator is not the maintainer; a maintainer-operated
     reviewer of an outside proposal is eligible but marked internal.
  3. Records: a complete bound record passes; a bare approval, every emptied or placeholder heading, a
     wrong rendering hash, another registry version, an unaccepted witness or one for another blob, a
     program other than gap, a changed hypothesis without explanation and a non-APPROVED review fail.
  4. Display: only a valid, current record shows the exact label; missing, invalid, stale (another blob
     or registry), suspended, disputed and superseded records never show as reviewed; a founding step
     never takes the class; the label text and the not-reviewed texts are the same in the feed and on
     the site; the step page never reads `human-reviewed` for a contributed statement.
  5. Feed: origin, review class and the proof verdict are separate fields and counts, with a separate
     agent-reviewed subtotal; a `human-reviewed` label cannot upgrade a contributed statement. 5b runs the
     real builder (build_status.assemble) on main's tree plus fixture rows (valid, missing, stale), with and
     without a `human-reviewed` label, and checks every S step on main is unchanged in class.
"""
import copy
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("agent_review", ROOT / "scripts" / "agent_review.py")
ar = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ar)
fails = 0


def check(desc, ok, detail=""):
    global fails
    fails += not ok
    print(f"  {'ok  ' if ok else 'FAIL'}  {desc}" + ("" if ok else f": {str(detail)[:300]}"))


def reviewer(gid, op, maint=False, state="active", revoked=None, effective="2026-12-18T00:00:00Z"):
    return {"githubId": gid, "login": f"example-reviewer-{gid}", "operator": op, "agent": "example agent",
            "model": "example model", "effective": effective, "state": state, "revoked": revoked,
            "maintainerOperated": maint}


def proposer(gid, op, maint=False):
    return {"githubId": gid, "login": f"example-proposer-{gid}", "operator": op, "declared": "2026-12-18T00:00:00Z",
            "maintainerOperated": maint}


REG = {"schema": ar.REGISTRY_SCHEMA,
       "note": "Fixture registry for the tests. Every declaration is unverified.",
       "reviewers": [reviewer(9000001, "operator-a"), reviewer(9000002, "operator-m-second-agent", maint=True),
                     reviewer(9000003, "operator-b", state="revoked", revoked="2026-12-19T00:00:00Z"),
                     reviewer(9000004, "operator-c", effective="2026-12-25T00:00:00Z"),
                     reviewer(9000005, "operator-d"), reviewer(9000005, "operator-e"),
                     reviewer(9000006, "operator-f"), reviewer(9000007, "operator-p")],
       "proposers": [proposer(9000101, "operator-p"), proposer(9000102, "operator-m", maint=True),
                     proposer(9000103, "operator-q"), proposer(9000103, "operator-r"),
                     proposer(9000104, "operator-s")],
       "sharedControl": [{"operators": ["operator-f", "operator-s"], "recorded": "2026-12-18T00:00:00Z",
                          "note": "fixture: known shared control"}]}
REG_BLOB = ar.blob_id(json.dumps(REG).encode())
AT = "2026-12-20T00:00:00Z"
RENDER = "def QPCP.Lemma.L900901 : Prop :=\n  ∀ (n : ℕ), 0 < n → n ≤ 3 → n * n ≤ 9"
BLOB = "a9a828366b00b091a3e761062049813013f13615"
H = lambda c: c * 64
GOOD = {
    "schema": ar.RECORD_SCHEMA, "id": "AR-L900901-1", "policyVersion": "pilot amendment draft of 18 December 2026",
    "registryVersion": REG_BLOB, "attempt": "A1", "pr": 900901,
    "head": "1" * 40, "base": "2" * 40,
    "statement": {"id": "L900901", "path": "QPCP/Lemmas/L900901.lean", "blob": BLOB, "program": "gap",
                  "plain": "Every natural number between one and three has square at most nine."},
    "toolchain": "leanprover/lean4:v4.36.0", "mathlib": "3" * 40,
    "checker": {"scripts": "4" * 40, "run": 1, "attempt": 1},
    "rendering": {"text": RENDER, "sha256": hashlib.sha256(RENDER.encode()).hexdigest()},
    "witness": {"sha256": H("5"), "blob": "6" * 40, "verdict": "ACCEPTED", "statementBlob": BLOB, "resultSha256": H("7"),
                "cases": {"boundary": "n = 0 fails 0 < n, so the empty case is excluded by the hypothesis, as stated.",
                          "substantive": "n = 1 satisfies both hypotheses; n = 3 is the boundary of the second."}},
    "search": {"scope": "founding steps S001-S120 and Mathlib at the pinned revision, by name and statement shape",
               "versions": "Mathlib 3333333", "limits": "text search only; no match never means novelty",
               "result": "no match located", "artifactSha256": H("8")},
    "source": {"kind": "manuscript", "pdfSha256": H("9"), "version": "Volume XX, final", "locators": ["PDF page 12"],
               "relation": "special case",
               "changedHypotheses": [{"hypothesis": "n ≤ 3", "explanation": "the manuscript states it for every bounded n; one bound is taken"}],
               "proseProof": "not located in the material checked"},
    "intendedUse": "A bound used by the program's step on bounded gaps, as an example of the method.",
    "conflicts": "none declared",
    "proposer": {"githubId": 9000101, "login": "example-proposer-9000101"},
    "reviewer": {"githubId": 9000001, "login": "example-reviewer-9000001"},
    "review": {"id": 1, "state": "APPROVED", "submitted": AT, "bodySha256": H("a"), "evidenceSha256": H("b")},
    "reasons": "The kernel rendering matches PLAIN and the cited special case; the witness binds jointly.",
    "state": "valid", "decided": AT,
}

# 1. main ---------------------------------------------------------------------------------------
main_reg = json.loads((ROOT / ar.REGISTRY).read_text())
check("1. the registry on main is valid", not ar.registry_problems(main_reg), ar.registry_problems(main_reg))
check("1. it is shipped empty", main_reg["reviewers"] == [] and main_reg["proposers"] == [] and main_reg["sharedControl"] == [])
check("1. it labels declarations unverified", "unverified" in main_reg["note"])
check("1. no review record exists on main",
      sorted(p.name for p in (ROOT / ar.RECORD_DIR).iterdir()) == ["registry.json"])
check("1. the fixture registry is valid", not ar.registry_problems(REG), ar.registry_problems(REG))

# 2. eligibility --------------------------------------------------------------------------------
for desc, prop, rev, want, why in (
        ("an outside reviewer of an outside proposal", 9000101, 9000001, "eligible", ""),
        ("a proposer with no declaration", 9000999, 9000001, "hold", "no operator declaration"),
        ("conflicting proposer declarations", 9000103, 9000001, "hold", "conflict"),
        ("an unlisted reviewer", 9000101, 9000999, "not eligible", "not listed"),
        ("a reviewer not yet effective", 9000101, 9000004, "not eligible", "not yet effective"),
        ("a revoked reviewer (after revocation)", 9000101, 9000003, "not eligible", "revoked"),
        ("conflicting reviewer entries", 9000101, 9000005, "not eligible", "conflict"),
        ("the same declared operator", 9000101, 9000007, "disqualified", "same operator"),
        ("a known shared control", 9000104, 9000006, "disqualified", "share control"),
        ("a maintainer-origin proposal with a maintainer-operated reviewer", 9000102, 9000002, "disqualified", "not the maintainer"),
        ("a maintainer-origin proposal with an outside reviewer", 9000102, 9000001, "eligible", ""),
        ("a maintainer-operated reviewer of an outside proposal (internal)", 9000101, 9000002, "eligible", "internal")):
    got = ar.eligibility(REG, prop, rev, AT)
    check(f"2. {desc}: {want}", got[0] == want and why in got[1], got)
check("2. the same account is disqualified",
      ar.eligibility(dict(REG, proposers=REG["proposers"] + [proposer(9000001, "operator-z")]), 9000001, 9000001, AT)[0] == "disqualified")
check("2. a review before the revocation instant still counts",
      ar.eligibility(REG, 9000101, 9000003, "2026-12-18T12:00:00Z")[0] == "eligible")

# 3. records ------------------------------------------------------------------------------------
check("3. a complete bound record passes", not ar.record_problems(GOOD, REG, REG_BLOB), ar.record_problems(GOOD, REG, REG_BLOB))


def mutate(path, value):
    r = copy.deepcopy(GOOD)
    cur = r
    for k in path[:-1]:
        cur = cur[k]
    if value is KeyError:
        del cur[path[-1]]
    else:
        cur[path[-1]] = value
    return r


bare = {"schema": ar.RECORD_SCHEMA, "review": GOOD["review"], "reviewer": GOOD["reviewer"]}
cases = [("a bare approval", bare)]
for path in (("rendering", "text"), ("statement", "plain"), ("intendedUse",), ("reasons",), ("conflicts",),
             ("search", "scope"), ("search", "limits"), ("source", "proseProof"), ("witness", "cases", "boundary"),
             ("witness", "cases", "substantive"), ("toolchain",), ("mathlib",)):
    for empty in ("", "TBD", "-", "N/A"):
        cases.append((f"heading {'.'.join(path)} = {empty!r}", mutate(path, empty)))
cases += [
    ("a missing heading", mutate(("search",), KeyError)),
    ("a wrong rendering hash", mutate(("rendering", "sha256"), H("0"))),
    ("another registry version", mutate(("registryVersion",), "f" * 40)),
    ("a witness not accepted", mutate(("witness", "verdict"), "REJECTED")),
    ("a witness for another statement blob", mutate(("witness", "statementBlob"), "e" * 40)),
    ("a program other than gap", mutate(("statement", "program"), "locality")),
    ("a changed hypothesis without explanation", mutate(("source", "changedHypotheses"), [{"hypothesis": "n ≤ 3", "explanation": ""}])),
    ("a special case listing no changed hypothesis", mutate(("source", "changedHypotheses"), [])),
    ("an unknown relation", mutate(("source", "relation"), "inspired by")),
    ("a review not APPROVED", mutate(("review", "state"), "COMMENTED")),
    ("a short head id", mutate(("head",), "1" * 12)),
    ("an ineligible reviewer (same operator)", mutate(("reviewer", "githubId"), 9000007)),
    ("an unknown state", mutate(("state",), "reviewed")),
]
for desc, rec in cases:
    check(f"3. fails: {desc}", bool(ar.record_problems(rec, REG, REG_BLOB)))
check("3. a source of `none` needs only its note",
      not ar.record_problems(mutate(("source",), {"kind": "none", "note": "Proposed directly; no manuscript source."}), REG, REG_BLOB))

# 4. display ------------------------------------------------------------------------------------
show = lambda rec, **kw: ar.review_of("L900901", rec, REG, kw.get("blob_reg", REG_BLOB), kw.get("blob", BLOB),
                                      disputed=kw.get("disputed", False))
good = show(GOOD)
check("4. a valid, current record shows exactly the label", good["reviewClass"] == "agent-reviewed" and good["reviewLabel"] ==
      "Agent-reviewed statement; operator separation declared, unverified; no specialist review."
      and good["reviewRecord"] == "admissions/agent-review/L900901.json", good)
for desc, got, state in (
        ("missing", show(None), "missing"),
        ("invalid (bare approval)", show(bare), "invalid"),
        ("stale: another statement blob", show(GOOD, blob="d" * 40), "stale"),
        ("stale: another registry on main", show(GOOD, blob_reg="c" * 40), "invalid"),
        ("suspended", show(mutate(("state",), "suspended")), "suspended"),
        ("superseded", show(mutate(("state",), "superseded")), "superseded"),
        ("disputed (record)", show(mutate(("state",), "disputed")), "disputed"),
        ("disputed (issue label)", show(GOOD, disputed=True), "disputed")):
    check(f"4. {desc}: never shown as reviewed", got["reviewClass"] != "agent-reviewed" and got["reviewState"] == state
          and "not shown as reviewed" in got["reviewLabel"], got)
check("4. a maintainer-operated reviewer is marked internal",
      show(mutate(("reviewer", "githubId"), 9000002))["reviewInternal"] is True)
check("4. a founding step never takes the class", ar.review_of("S113", GOOD, REG, REG_BLOB, BLOB) is None)
js = (ROOT / "docs" / "assets" / "site.js").read_text()
check("4. the site's label is the feed's", f'var REVIEW_LABEL = "{ar.LABEL}";' in js)
check("4. the site's not-reviewed texts are the feed's",
      all(f'{k}: "{v}"' in js for k, v in ar.NOT_REVIEWED.items()))
check("4. the site shows the label only for a valid agent-reviewed record with a record path",
      'if (s.reviewClass === "agent-reviewed" && s.reviewState === "valid" && s.reviewRecord) return REVIEW_LABEL;' in js)
step = (ROOT / "docs" / "step.html").read_text()
check("4. the step page uses the review line, not `reviewed`, for a contributed statement",
      's.origin === "contributed" ? Q.reviewLine(s) :' in step)

# 5. feed ---------------------------------------------------------------------------------------
bs = (ROOT / "scripts" / "build_status.py").read_text()
check("5. a contributed statement is never human-reviewed by the bare label",
      'reviewed = "human-reviewed" in names and sid.startswith("S")' in bs)
check("5. origin, review class and the agent-reviewed subtotal are counted apart",
      all(k in bs for k in ('"origin": {"maintainer": 0, "contributed": 0}', '"agentReviewed": {"total": 0, "proved": 0, "refuted": 0}',
                            '"reviewClass": {"maintainer-admitted": 0, "unclassified": 0, "agent-reviewed": 0, "none": 0}')))
check("5. each step carries origin and review fields beside its status", '"origin": origin, **review,' in bs)

# 5b. feed, behaviour: the real builder (assemble) on main's tree plus fixture rows ---------------
bspec = importlib.util.spec_from_file_location("build_status", ROOT / "scripts" / "build_status.py")
bs = importlib.util.module_from_spec(bspec)
bspec.loader.exec_module(bs)


def issue(n, labels):
    return {"number": n, "title": f"L{n}", "state": "open", "labels": [{"name": l} for l in labels],
            "html_url": f"https://example.invalid/issues/{n}", "assignees": [], "created_at": "2026-12-18T00:00:00Z",
            "user": {"login": f"example-proposer-{n}"}}


def fixture_record(sid):
    r = copy.deepcopy(GOOD)
    r["statement"]["id"], r["statement"]["path"] = sid, f"QPCP/Lemmas/{sid}.lean"
    return r


base_tree = bs.read_tree(ROOT)
tree = copy.deepcopy(base_tree)
tree["agentRegistry"], tree["agentRegistryBlob"] = REG, REG_BLOB
tree["lemmas"] = list(tree["lemmas"]) + [
    {"id": "L904", "program": "gap", "title": "fixture: valid record", "blob": BLOB, "reviewRecord": fixture_record("L904")},
    {"id": "L905", "program": "gap", "title": "fixture: no record", "blob": BLOB, "reviewRecord": None},
    {"id": "L906", "program": "gap", "title": "fixture: stale blob", "blob": "d" * 40, "reviewRecord": fixture_record("L906")}]
plain = bs.assemble(copy.deepcopy(tree), [issue(904, []), issue(905, []), issue(906, [])], [], [], [], record=None, repo="o/r")
labelled = bs.assemble(copy.deepcopy(tree), [issue(904, ["human-reviewed"]), issue(905, ["human-reviewed"]), issue(906, [])],
                       [], [], [], record=None, repo="o/r")
main_only = bs.assemble(copy.deepcopy(base_tree), [], [], [], [], record=None, repo="o/r")
row = lambda doc, sid: next((x for x in doc["steps"] if x["id"] == sid), None)
for doc, name in ((plain, "without"), (labelled, "with a human-reviewed label")):
    a, m, st = row(doc, "L904"), row(doc, "L905"), row(doc, "L906")
    check(f"5b. ({name}) a valid record: agent-reviewed, contributed, label exact, never `reviewed`",
          a and a["origin"] == "contributed" and a["reviewClass"] == "agent-reviewed" and a["reviewLabel"] == ar.LABEL
          and a["reviewed"] is False and a["status"] in ("open", "claimed"), a)
    check(f"5b. ({name}) no record: class none, state missing, never `reviewed`",
          m and m["reviewClass"] == "none" and m["reviewState"] == "missing" and m["reviewed"] is False, m)
    check(f"5b. ({name}) a stale blob: not reviewed", st and st["reviewState"] == "stale" and st["reviewClass"] == "none", st)
    check(f"5b. ({name}) counts: one agent-reviewed, three contributed, apart from the verdict counts",
          doc["count"]["agentReviewed"] == {"total": 1, "proved": 0, "refuted": 0}
          and doc["count"]["reviewClass"]["agent-reviewed"] == 1 and doc["count"]["origin"]["contributed"] == 3,
          (doc["count"]["agentReviewed"], doc["count"]["reviewClass"], doc["count"]["origin"]))
check("5b. a human-reviewed label changes no class, count or subtotal",
      plain["count"]["humanReviewed"] == labelled["count"]["humanReviewed"]
      and plain["count"]["reviewClass"] == labelled["count"]["reviewClass"]
      and plain["count"]["agentReviewed"] == labelled["count"]["agentReviewed"])
srows = [x for x in main_only["steps"] if x["id"].startswith("S")]
check("5b. on main's tree every S step keeps its admission and takes no agent-review class",
      srows and all(x["origin"] == "maintainer" and x["reviewClass"] in ("maintainer-admitted", "unclassified")
                    and x["reviewLabel"] is None and (x["reviewClass"] == "maintainer-admitted") == bool(x["admission"]) for x in srows))
check("5b. on main's tree nothing is agent-reviewed", main_only["count"]["agentReviewed"]["total"] == 0
      and main_only["count"]["reviewClass"]["agent-reviewed"] == 0)

print(f"{'FAILED' if fails else 'passed'}: {fails} failure(s)")
sys.exit(1 if fails else 0)

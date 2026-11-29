#!/usr/bin/env python3
"""Unit tests for the merge rules in scripts/automerge.py, on synthetic data.

    python3 -I tests/test_automerge.py

No network: a fake API answers the issue lookups.
"""

import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("automerge", HERE.parent / "scripts" / "automerge.py")
am = importlib.util.module_from_spec(spec)
spec.loader.exec_module(am)

HEAD = "a" * 40


class FakeApi:
    def __init__(self, issues):
        self.issues = issues

    def get(self, path):
        n = int(path.rsplit("/", 1)[1])
        if n not in self.issues:
            raise am.urllib.error.HTTPError(path, 404, "not found", {}, None)
        return self.issues[n]

    def step_issue_for(self, ident, cache):
        if ident.startswith("L"):
            return self.issues.get(int(ident[1:]))
        return self.issues.get({"S030": 61, "S031": 62}.get(ident, -1))


def pr(path, author="alice", change="ADDED", files=1, check="SUCCESS", head=HEAD,
       reviews=(), draft=False):
    return {
        "number": 500, "isDraft": draft, "changedFiles": files, "headRefOid": head,
        "author": {"login": author},
        "files": {"nodes": [{"path": path, "changeType": change}]},
        "reviews": {"nodes": [{"author": {"login": who}, "commit": {"oid": oid}} for who, oid in reviews]},
        "commits": {"nodes": [{"commit": {"oid": head, "checkSuites": {"nodes": [
            {"conclusion": check, "workflowRun": {"event": "pull_request", "workflow": {"name": "check"}}}]}}}]},
    }


def issue(number, labels, user="alice", state="open", assignees=()):
    return {"number": number, "state": state, "labels": [{"name": l} for l in labels],
            "user": {"login": user}, "assignees": [{"login": a} for a in assignees], "title": "Proposal: x"}


ISSUES = {
    61: issue(61, ["step"]),                                   # S030, open, unclaimed
    62: issue(62, ["step", "claimed"], assignees=["bob"]),      # S031, claimed by bob
    70: issue(70, ["proposal"], user="alice"),                  # proposal by alice -> L70
    71: issue(71, ["proposal"], user="bob"),                    # proposal by bob   -> L71
    72: issue(72, ["step", "retired"]),                        # retired lemma L72
}
API = FakeApi(ISSUES)

CASES = [
    # (description, pull request, reviewers.json, expected action, text expected in the detail)
    ("proof of an open unclaimed step", pr("QPCP/Proofs/S030.lean"), [], "proof", ""),
    ("proof of a step claimed by someone else", pr("QPCP/Proofs/S031.lean"), [], "skip", "claimed by bob"),
    ("proof by the claim holder", pr("QPCP/Proofs/S031.lean", author="bob"), [], "proof", ""),
    ("proof of a retired lemma", pr("QPCP/Proofs/L72.lean"), [], "skip", "not open"),
    ("check failed", pr("QPCP/Proofs/S030.lean", check="FAILURE"), [], "skip", "check has not succeeded"),
    ("two files", pr("QPCP/Proofs/S030.lean", files=2), [], "skip", "changes 2 files"),
    # A pull request that changes more than one file runs its own copy of the
    # check workflow, so its green check means nothing (see check.yml).
    ("two files, one of them the check workflow, check green",
     dict(pr("QPCP/Proofs/S030.lean", files=2), files={"nodes": [
         {"path": "QPCP/Proofs/S030.lean", "changeType": "ADDED"},
         {"path": ".github/workflows/check.yml", "changeType": "MODIFIED"}]}), [], "skip", "changes 2 files"),
    ("modified, not added", pr("QPCP/Proofs/S030.lean", change="MODIFIED"), [], "skip", "not added"),
    ("draft", pr("QPCP/Proofs/S030.lean", draft=True), [], "skip", "draft"),
    ("not a contribution path", pr("scripts/check.py"), [], "skip", "not a contribution file"),
    # A statement is never merged automatically (#160), whatever its reviews and
    # whoever is listed as a statement reviewer.
    ("lemma with no approval", pr("QPCP/Lemmas/L70.lean"), ["carol"], "skip", "never automatically"),
    ("lemma approved by a listed reviewer", pr("QPCP/Lemmas/L70.lean", reviews=[("carol", HEAD)]),
     ["carol"], "skip", "never automatically"),
    ("lemma approved by two listed reviewers", pr("QPCP/Lemmas/L70.lean", reviews=[("carol", HEAD), ("dave", HEAD)]),
     ["carol", "dave"], "skip", "never automatically"),
    ("lemma approved by an unlisted user", pr("QPCP/Lemmas/L70.lean", reviews=[("mallory", HEAD)]),
     ["carol"], "skip", "never automatically"),
    ("lemma for someone else's proposal, approved", pr("QPCP/Lemmas/L71.lean", reviews=[("carol", HEAD)]),
     ["carol"], "skip", "never automatically"),
]


class WriteApi(FakeApi):
    """Records every write; a statement must be refused before any."""
    def __init__(self, issues):
        super().__init__(issues)
        self.writes = []

    def write(self, method, path, body=None):
        self.writes.append((method, path))


def decide(p, allowed):
    """automerge.decide, with `allowed` as the listed statement reviewers. Since #160 the
    script reads no reviewer list at all; on the code before it, the list is supplied here,
    so that a listed reviewer's approval is the strongest case the old code would merge."""
    if hasattr(am, "trusted_reviewers"):
        return am.decide(p, API, {}, {a.lower() for a in allowed})
    return am.decide(p, API, {})


def main():
    fails = 0
    for desc, p, allowed, want, text in CASES:
        action, detail = decide(p, allowed)
        detail_s = detail if isinstance(detail, str) else json.dumps(detail)
        good = action == want and text in detail_s
        fails += not good
        print(f"  {'ok  ' if good else 'FAIL'}  {desc}: {action} ({detail_s[:90]})")

    # No path merges a statement: across every shape of lemma pull request (authors,
    # reviews, files, checks), decide only ever skips it.
    shapes = []
    for number, author in ((70, "alice"), (71, "bob"), (70, "carol")):
        for reviews in ((), (("carol", HEAD),), (("carol", HEAD), ("alice", HEAD)), (("dave", "b" * 40),)):
            for check in ("SUCCESS", "FAILURE"):
                shapes.append(pr(f"QPCP/Lemmas/L{number}.lean", author=author, reviews=reviews, check=check))
    kinds = {decide(p, ["carol", "dave", "alice"])[0] for p in shapes}
    good = kinds == {"skip"}
    fails += not good
    print(f"  {'ok  ' if good else 'FAIL'}  no lemma pull request of {len(shapes)} shapes is merged: {sorted(kinds)}")

    # And the merge step itself refuses a statement, before any write.
    api = WriteApi(ISSUES)
    try:
        am.apply(pr("QPCP/Lemmas/L70.lean"), "lemma",
                 {"ident": "L70", "issue": 70, "author": "alice", "reviewers": ["carol"], "title": "Proposal: x"}, api)
        refused = False
    except ValueError:
        refused = True
    good = refused and api.writes == []
    fails += not good
    print(f"  {'ok  ' if good else 'FAIL'}  apply() refuses a statement with no write: refused={refused}, writes={api.writes}")
    good = "lemma" not in getattr(am, "MERGEABLE", ("lemma",)) and set(getattr(am, "MERGEABLE", ())) == {"proof", "refutation"}
    fails += not good
    print(f"  {'ok  ' if good else 'FAIL'}  the only mergeable kinds are proof and refutation: {getattr(am, 'MERGEABLE', None)}")
    print(f"failed {fails}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())

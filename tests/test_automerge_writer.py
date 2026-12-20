#!/usr/bin/env python3
"""The proof-automerge writer (scripts/automerge_writer.py), DISABLED: tests against a fake GitHub and
a fake compare-and-swap ledger. Nothing here touches the network.

    python3 -I tests/test_automerge_writer.py

  1. Disabled as shipped: enable.json off with allowance 0, the workflow read-only with its send job
     `if: false`, no CLI command that sends, the live adapter refuses every mutation, check.yml runs
     this suite as a read-only step.
  2. The positive path, for a proof and for a refutation, with the ACTUAL job shape of an outside
     author's contribution run (attack-tests skipped by the route): one enqueue, bound to the head.
  3. Changes between the reservation and the send, including a COHERENT new lifecycle (the pull
     request and its evidence both reopened): the full reservation identity is compared.
  4. Steps and files: disputed, retired, held by another account; forbidden or modified files.
  5. Checks: stale, spoofed, wrong attempt, the exact job set derived from check.yml's route table,
     and the verdict artifact read from its downloaded bytes (an empty or wrong digest fails; another
     evidence type never passes through the artifact interface).
  6. Incomplete reads; a missing ledger is a fault.
  7. Competing workers; lost ledger writes resolved by reading back the unique transition.
  8. Uncertain or possibly live operations keep blocking: a negative read never resolves them, a
     reconciler never decides while the owner may act, nothing is resent; a bound manual assessment.
  9. Stop and budget: the out-of-queue latch, dequeue with a durable intent, a stale worker after
     stop and re-enable, retired ids, a spent allowance, the cumulative ceiling across authorizations.
 10. After the merge: the receipt (the merge-group job required), durable dispatch intents (a lost
     response holds for a manual receipt, never dispatched again), status only after the record.
 11. Effective protection of main, bound to the snapshot's repository and base: target, include and
     exclude, inherited rulesets, complete listings, the trusted source of `check`, and the effective
     rules compared parameter by parameter with the full rulesets.
 12. The external probes of the disabled writer, each as its own test.
 13. Boundary probes of the revised writer, each as its own test.
 14. The canary route: one fixed tuple, the maintainer's capture bound by hash, and re-assessment while
     queued (deadline, base, lifecycle, holds); a merge on another first parent is no canary receipt.
 15. Stop levels as a table of allowed actions, the cumulative ceiling with the canary counted, and
     follow-ups: returned run ids validated, lost responses held for a bound receipt, automatic
     delivery recorded, an assessment of a merged operation consumed without dropping publication.
"""

import copy
import hashlib
import importlib.util
import io
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("qpcp_automerge_writer", ROOT / "scripts" / "automerge_writer.py")
W = importlib.util.module_from_spec(spec)
spec.loader.exec_module(W)

FAILS = []


def check(name, ok, detail=None):
    print(f"  {'ok  ' if ok else 'FAIL'}  {name}")
    if not ok:
        FAILS.append(name)
        if detail is not None:
            print("        ", json.dumps(detail, default=str)[:700])


NOW = "2026-12-20T03:00:00Z"
CASE = json.loads((ROOT / "tests" / "automerge_cases" / "187.json").read_text())["snapshot"]
M = CASE["main"]["sha"]
H = CASE["pr"]["head_sha"]
PR = CASE["pr"]["number"]
OTHER = "ab" * 20
CHECK_YML = (ROOT / ".github" / "workflows" / "check.yml").read_bytes()
WF_BLOB = W.blob_id(CHECK_YML)


def outside_pr_jobs(attempt=1):
    """The job shape check.yml gives an outside author's contribution (route contribution:false)."""
    j = {"merge group": "success", "route": "success", "research record": "skipped", "pull request": "success",
         "attack-tests (as-is)": "skipped", "attack-tests (S030-S031-tracked)": "skipped", "check": "success"}
    return {k: {"attempt": attempt, "conclusion": v} for k, v in j.items()}


def base_snapshot(kind="proof"):
    s = copy.deepcopy(CASE)
    s["captured_at"] = NOW
    s["system"] = {"enabled": True, "kill_switch": False, "server_gate": True, "issue_mapping": "main-controlled",
                   "health": {"state": "ok", "last_refresh": "succeeded"}}
    s["main"]["workflow_blob"] = WF_BLOB
    s["evidence"]["workflow_blob"] = WF_BLOB
    s["evidence"]["synthetic"] = False
    s["evidence"]["producer"] = "trusted-producer"
    s["evidence"]["jobs"] = outside_pr_jobs()
    s["claims"]["observed_at"] = "2026-12-20T02:59:00Z"
    s["claims"]["expires_at"] = "2026-12-20T03:30:00Z"
    if kind == "refutation":
        s["pr"]["files"][0]["filename"] = s["pr"]["files"][0]["filename"].replace("Proofs", "Refutations")
    return s


def artifact_for(s, **over):
    f = s["pr"]["files"][0]
    v = {"verdict": "ACCEPTED", "repository_id": s["repository"]["id"], "pr": s["pr"]["number"],
         "generation": s["pr"]["generation"], "path": f["filename"], "blob": f["sha"],
         "head_sha": s["pr"]["head_sha"], "base_sha": s["main"]["sha"], "run_id": s["evidence"]["run_id"],
         "run_attempt": s["evidence"]["run_attempt"]}
    v.update(over)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(W.VERDICT_MEMBER, json.dumps(v))
    data = buf.getvalue()
    return {"kind": "artifact", "artifact_id": 4242, "digest": "sha256:" + hashlib.sha256(data).hexdigest(), "archive": data}


GOOD_RULESET = {"id": 1, "target": "branch", "enforcement": "active", "bypass_actors": [], "source_type": "Repository",
                "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
                "rules": [{"type": "merge_queue", "parameters": {"merge_method": "MERGE", "min_entries_to_merge": 1,
                                                                 "max_entries_to_merge": 1, "max_entries_to_build": 1}},
                          {"type": "required_status_checks",
                           "parameters": {"required_status_checks": [{"context": "check", "integration_id": 15368}]}}]}


def good_view():
    return {"repository": {"id": CASE["repository"]["id"], "name": "qpcp-proofs", "default_branch": "main"},
            "rulesets": [copy.deepcopy(GOOD_RULESET)], "rulesets_complete": True,
            "effective_rules": [{"type": r["type"], "ruleset_id": 1, "parameters": copy.deepcopy(r["parameters"])}
                                for r in GOOD_RULESET["rules"]],
            "effective_complete": True}


def prot_of(v, repository_id=None, base_ref="main"):
    """protection_problems bound to the fixture's repository and base."""
    return W.protection_problems(v, CASE["repository"]["id"] if repository_id is None else repository_id, base_ref)


def enable_bytes(enabled=True, auth="A1", allowance=2):
    return json.dumps({"schema": W.ENABLE_SCHEMA, "enabled": enabled, "authorization": auth if enabled or auth else None,
                       "allowance": allowance}).encode()


class World:
    """A fake GitHub. Hooks replace methods to interleave events."""

    def __init__(self, kind="proof"):
        self.main = M
        self.enable = enable_bytes()
        self.view = good_view()
        self.snaps = {PR: base_snapshot(kind)}
        self.arts = {PR: artifact_for(self.snaps[PR])}
        self.state = {PR: {"merged": False, "in_queue": False, "merge_commit": None}}
        self.enqueued, self.dequeued, self.dispatched = [], [], []
        self.enqueue_mode = "ok"
        self.dispatch_mode = "ok"
        self.incomplete = set()
        self.commits, self.mg_runs, self.receipts, self.records = {}, {}, {}, set()
        self.canary, self.captures, self.fresh = None, {}, {}
        self.runs, self.auto_runs = {}, []

    def _maybe(self, what):
        if what in self.incomplete:
            raise W.Incomplete(what)

    def main_tip(self):
        self._maybe("main")
        return self.main

    def file_at(self, sha, path):
        if path in W.WORKFLOW_FILE.values():
            return b"workflow " + path.encode()
        self._maybe("enable")
        assert path == W.ENABLE_PATH
        return self.enable

    def canary_decision(self, sha):
        self._maybe("canary")
        return self.canary

    def canary_capture(self, pr):
        return self.captures.get(pr)

    def pr_fresh(self, pr):
        if pr in self.fresh:
            return dict(self.fresh[pr])
        s = self.snaps[pr]["pr"]
        return {"head_sha": s["head_sha"], "generation": s["generation"], "state": "open", "draft": False,
                "base_ref": "main", "holds": []}

    def trusted_workflow(self, sha):
        return CHECK_YML

    def protection(self):
        self._maybe("protection")
        return copy.deepcopy(self.view)

    def open_pulls(self):
        self._maybe("pulls")
        return sorted(self.snaps)

    def snapshot(self, pr):
        self._maybe("snapshot")
        s = copy.deepcopy(self.snaps[pr])
        s["main"]["sha"] = self.main
        return s

    def verdict(self, pr, ev):
        return copy.deepcopy(self.arts.get(pr))

    def enqueue(self, pr, head):
        self.enqueued.append((pr, head))
        if self.enqueue_mode == "refuse":
            raise W.Refused("the head did not match")
        if self.enqueue_mode in ("ok", "uncertain-applied"):
            self.state[pr]["in_queue"] = True
        if self.enqueue_mode.startswith("uncertain"):
            raise W.Uncertain("timeout")
        return {"position": 1}

    def dequeue(self, pr):
        self.dequeued.append(pr)
        self.state[pr]["in_queue"] = False

    def pr_state(self, pr):
        self._maybe("pr_state")
        return dict(self.state[pr])

    def run_for(self, wf, rid, event="workflow_dispatch", inputs=None, head=None, **over):
        """A run as the adapter would return it."""
        r = {"id": rid, "repository_id": CASE["repository"]["id"], "workflow_path": W.WORKFLOW_FILE[wf],
             "workflow_blob": W.blob_id(self.file_at(None, W.WORKFLOW_FILE[wf])), "event": event,
             "head_sha": head or self.main, "inputs": inputs, "status": "completed", "conclusion": "success",
             "created_at": NOW, "pull_requests": []}
        r.update(over)
        return r

    def dispatch(self, wf, inputs):
        self.dispatched.append((wf, inputs))
        rid = 900 + len(self.dispatched)
        self.runs[rid] = self.run_for(wf, rid, inputs=inputs)
        if self.dispatch_mode == "uncertain":
            raise W.Uncertain("timeout")
        return rid

    def workflow_run(self, rid):
        return copy.deepcopy(self.runs.get(rid))

    def workflow_runs(self, wf, sha):
        return [copy.deepcopy(r) for r in self.auto_runs if r["workflow_path"] == W.WORKFLOW_FILE[wf]]

    def record_at(self, sha):
        return "2026-12-20T02:00:00Z" if sha in self.records else None

    def commit(self, sha):
        return self.commits.get(sha)

    def merge_group_run(self, sha):
        return copy.deepcopy(self.mg_runs.get(sha))

    def on_main(self, sha):
        return sha in self.commits

    def followup_receipts(self, sha, pr):
        return dict(self.receipts)

    def merge_now(self, pr=PR, parents_ok=True, run_ok=True):
        mc = "cd" * 20
        self.state[pr].update(merged=True, in_queue=False, merge_commit=mc, merged_at=NOW)
        self.commits[mc] = {"parents": [M, H if parents_ok else OTHER], "tree": "ef" * 20}
        jobs = outside_pr_jobs()
        if not run_ok:
            jobs["check"]["conclusion"] = "failure"
        self.mg_runs[mc] = {"id": 77, "workflow_path": ".github/workflows/check.yml", "event": "merge_group",
                            "attempt": 1, "jobs": jobs}
        self.main = mc
        return mc


class Store:
    def __init__(self, initialized=True):
        self.version, self.L, self.mode, self.pinned = 0, (W.empty_ledger() if initialized else None), "ok", None
        self.writes = 0

    def read(self):
        if self.pinned is not None:
            v, L = self.pinned
            self.pinned = None
            return v, copy.deepcopy(L)
        return self.version, copy.deepcopy(self.L)

    def cas(self, version, L):
        if self.mode == "lose-next":            # not applied, and the reply is lost
            self.mode = "ok"
            return "unknown"
        if self.mode == "apply-lose-next":      # applied, but the reply is lost
            self.mode = "ok"
            if version == self.version:
                self.version += 1
                self.L = copy.deepcopy(L)
            return "unknown"
        if version != self.version:
            return "conflict"
        self.version += 1
        self.L = copy.deepcopy(L)
        self.writes += 1
        return self.version


def run(world, store, **kw):
    return W.run_once(world, store, NOW, **kw)


def whats(log):
    return [e["what"] for e in log]


def ops(store):
    return (store.L or {}).get("operations", [])


def reasons(log):
    return " | ".join(str(e.get("reason", "")) + " " + " ".join(map(str, e.get("reasons", []))) for e in log)


def assessment(op, outcome="no-effect"):
    return {"operation": op["id"], "state": op["state"], "outcome": outcome, "by": "maintainer",
            "at": "2026-12-20T04:00:00Z", "evidence_sha256": "1" * 64}


def to_merged(w, st):
    run(w, st)
    w.merge_now()
    run(w, st)


def probe(name, fn):
    """A test whose setup may not exist on an older writer: an exception is that test's FAIL."""
    try:
        ok, detail = fn()
    except Exception as e:                      # noqa: BLE001 (recorded, never hidden)
        ok, detail = False, f"{type(e).__name__}: {e}"
    check(name, ok, detail)


def canary_setup(w, deadline="2026-12-20T04:00:00Z", allowance=1, **cap_over):
    """A canary.json and the maintainer's capture it binds; no verdict artifact exists."""
    s = base_snapshot()
    s["evidence"]["producer"] = "maintainer-captured-canary"
    f = s["pr"]["files"][0]
    tup = {"repository_id": s["repository"]["id"], "pr": PR, "generation": s["pr"]["generation"], "head": H,
           "base": M, "path": f["filename"], "blob": f["sha"]}
    cap = dict(tup, type="maintainer-captured-canary", by="maintainer", captured_at="2026-12-20T02:58:00Z", snapshot=s,
               verifier={"result": "ACCEPTED", "path": f["filename"], "blob": f["sha"], "head": H, "base": M,
                         "run_id": s["evidence"]["run_id"], "run_attempt": s["evidence"]["run_attempt"]})
    cap.update(cap_over)
    cb = json.dumps(cap).encode()
    w.captures[PR] = cb
    w.arts = {}
    w.enable = enable_bytes(allowance=allowance)
    w.canary = json.dumps(dict(tup, schema="qpcp-automerge-canary/1", authorization="A1", deadline=deadline,
                               capture_sha256=hashlib.sha256(cb).hexdigest())).encode()
    return cap


# ---------------------------------------------------------------- 1
print("1. disabled as shipped")
en, ep = W.parse_enable((ROOT / "automerge" / "enable.json").read_bytes())
check("1. enable.json parses, enabled false, allowance 0, no authorization",
      not ep and en["enabled"] is False and en["allowance"] == 0 and en["authorization"] is None, ep)
w, st = World(), Store()
w.enable = (ROOT / "automerge" / "enable.json").read_bytes()
log = run(w, st)
check("1. with the shipped enable.json nothing is reserved or sent", not w.enqueued and not ops(st) and "no-send" in whats(log), log)
wf = (ROOT / ".github" / "workflows" / "automerge-writer.yml").read_text()
on = re.search(r"^on:\n((?:  .*\n)+)", wf, re.M).group(1)
check("1. the workflow's only trigger is workflow_dispatch", on.strip() == "workflow_dispatch:", on)
perms = re.search(r"^permissions:\n((?:  .*\n)+)", wf, re.M).group(1)
check("1. every workflow permission is read", all(l.strip().endswith(": read") for l in perms.strip().splitlines()), perms)
check("1. no job asks for its own permissions", wf.count("permissions:") == 1)
check("1. the send job is `if: false`", re.search(r"\n  send:\n(?:    .*\n)*?    if: false", wf) is not None)
check("1. the workflow runs only the read-only `plan`",
      re.findall(r"run: .*automerge_writer\.py (\w+)", wf) == ["plan"] and "persist-credentials: false" in wf)
src = (ROOT / "scripts" / "automerge_writer.py").read_text()
check("1. the CLI offers only `plan`", 'argv[0] != "plan"' in src)
live = W.GitHubReadOnly.__new__(W.GitHubReadOnly)
refused = []
for name, args in (("enqueue", (1, H)), ("dequeue", (1,)), ("dispatch", ("status", {}))):
    try:
        getattr(live, name)(*args)
    except W.Refused:
        refused.append(name)
check("1. the live adapter refuses every mutation", refused == ["enqueue", "dequeue", "dispatch"], refused)
check("1. the live adapter's snapshot and verdict are unknown (no producers): never eligible",
      live.snapshot(1) is None and live.verdict(1, {}) is None)
check("1. the only send in run_once is one enqueue call", src.count("gw.enqueue(") == 1 and "urllib" not in src)
v, L = W.PlanLedger().read()
check("1. `plan`'s ledger refuses every write", W.PlanLedger().cas(v, L) == "conflict")
cy = CHECK_YML.decode()
step = re.search(r"\n      - name: [^\n]*\n        run: python3 -I tests/test_automerge_writer\.py\n", cy)
check("1. check.yml runs this suite as a plain step (no token, no new permission)",
      step is not None and "permissions" not in step.group(0) and "env:" not in step.group(0))

# ---------------------------------------------------------------- 2
print("2. the positive path")
for kind in ("proof", "refutation"):
    w, st = World(kind), Store()
    log = run(w, st)
    o = ops(st)
    check(f"2. {kind}: exactly one enqueue, bound to the head, with the actual outside-author job shape",
          w.enqueued == [(PR, H)], log)
    check(f"2. {kind}: recorded reserved, sending, enqueued; one charge",
          o and [e["event"] for e in o[0]["events"]] == ["sending", "enqueued"] and o[0]["state"] == "enqueued"
          and o[0]["identity"]["kind"] == kind and st.L["charges"] == {"A1": 1}, o)
    log = run(w, st)
    check(f"2. {kind}: while it is queued, a second run sends nothing", len(w.enqueued) == 1 and "waiting" in whats(log), log)

# ---------------------------------------------------------------- 3
print("3. changes between the reservation and the send")


def raced(change, name):
    w, st = World(), Store()
    orig = w.snapshot
    calls = {"n": 0}

    def snap(pr):
        calls["n"] += 1
        s = orig(pr)
        if calls["n"] >= 2:
            change(w, s)
        return s
    w.snapshot = snap
    log = run(w, st)
    o = ops(st)
    check(f"3. {name}: not sent, recorded not-sent with a reason",
          not w.enqueued and o and o[0]["state"] == "not-sent" and o[0]["events"][-1]["reasons"], log)
    return w, st, log


def new_head(w, s):
    s["pr"]["head_sha"] = OTHER
    s["pr"]["commits"][-1]["sha"] = OTHER
raced(new_head, "a new head")


def main_moves(w, s):
    w.main = OTHER
    s["main"]["sha"] = OTHER
raced(main_moves, "main moved (base changed)")
raced(lambda w, s: s["pr"].update(base_ref="release"), "retargeted to another base")
raced(lambda w, s: s["pr"].update(state="closed"), "closed")
raced(lambda w, s: s["pr"].update(generation="reopened:999"), "closed and reopened (a new generation)")


def coherent_reopen(w, s):
    s["pr"]["generation"] = "reopened:999"
    s["evidence"]["pr_generation"] = "reopened:999"
    w.arts[PR] = artifact_for(s)
_, st3, log3 = raced(coherent_reopen, "a coherent new lifecycle (pull request, evidence and verdict all reopened)")
check("3. the coherent new lifecycle is named as an identity change needing a new decision",
      "identity changed" in reasons(log3) and "generation" in reasons(log3), log3)
raced(lambda w, s: s["pr"]["effective_reviews"].append({"user": "someone", "state": "CHANGES_REQUESTED"}),
      "a review requesting changes arrives")
raced(lambda w, s: s["pr"]["labels"].append("needs-maintainer"), "a hold label arrives")


def new_run(w, s):
    s["evidence"]["run_id"] += 1
    w.arts[PR] = artifact_for(s)
raced(new_run, "the evidence now comes from another run")


def disable(w, s):
    w.enable = enable_bytes(enabled=False, auth=None, allowance=0)
raced(disable, "the writer is disabled")


def reenable(w, s):
    w.enable = enable_bytes(auth="B1")
raced(reenable, "stop and re-enable under a new authorization (a stale worker)")


def unrule(w, s):
    w.view["rulesets"] = []
raced(unrule, "the merge queue rule disappears")


def latch(w, s):
    st_ = latch.store
    st_.L["stop"] = {"level": "no-new", "at": NOW, "by": "maintainer"}
    st_.version += 1
w, st = World(), Store()
latch.store = st
orig = w.snapshot
n = {"k": 0}


def snap_latch(pr):
    n["k"] += 1
    if n["k"] == 2:
        latch(w, None)
    return orig(pr)
w.snapshot = snap_latch
log = run(w, st)
check("3. the out-of-queue stop latch set during the run: nothing sent (the owner cannot even record not-sent)",
      not w.enqueued and ops(st)[0]["state"] == "reserved", (log, ops(st)))
log = run(w, st)
check("3. that reserved operation then holds every run for a manual assessment", "manual assessment" in reasons(log)
      and ops(st)[0]["state"] == "reserved", log)
st.L["operations"][0]["assessment"] = assessment(ops(st)[0])
run(w, st)
check("3. a bound assessment of the reserved operation makes it terminal", ops(st)[0]["state"] == "assessed", ops(st))

# ---------------------------------------------------------------- 4
print("4. steps and files")


def blocked(mut, name, kind="proof"):
    w, st = World(kind), Store()
    mut(w, w.snaps[PR])
    if w.arts.get(PR) is not None and w.arts[PR].get("kind") == "artifact" and not getattr(mut, "keep_art", False):
        w.arts[PR] = artifact_for(w.snaps[PR])
    log = run(w, st)
    check(f"4/5. {name}: nothing reserved or sent", not w.enqueued and not ops(st) and "no-send" in whats(log), log)


sid = CASE["pr"]["files"][0]["filename"].split("/")[-1][:-5]
blocked(lambda w, s: s["steps"][sid].update(disputed=True), "a disputed step")
blocked(lambda w, s: s["steps"][sid].update(retired=True), "a retired step")
blocked(lambda w, s: s["claims"]["holders"].update({sid: ["12345"]}), "a step held by another account")
blocked(lambda w, s: s["steps"][sid].update(status="proved"), "an already proved step (a duplicate proof)")
blocked(lambda w, s: s["steps"][sid].update(status="proved"), "a refutation of a proved step", kind="refutation")
blocked(lambda w, s: s["pr"]["files"][0].update(filename="QPCP/Lemmas/L900.lean"), "a lemma statement")
blocked(lambda w, s: s["pr"]["files"][0].update(filename=".github/workflows/check.yml"), "a workflow")
blocked(lambda w, s: s["pr"]["files"][0].update(filename="QPCP/Defs.lean"), "a definition")
blocked(lambda w, s: s["pr"]["files"][0].update(filename="lake-manifest.json"), "a dependency")
blocked(lambda w, s: s["pr"]["files"][0].update(status="modified"), "a modified (not added) proof file")
blocked(lambda w, s: (s["pr"]["files"].append(dict(s["pr"]["files"][0], filename="scripts/check.py")),
                      s["pr"].update(changed_files=2)), "a second file")
blocked(lambda w, s: s["pr"].update(author_is_maintainer=True), "a maintainer's pull request")

# ---------------------------------------------------------------- 5
print("5. checks, the exact job set and the verdict artifact")
blocked(lambda w, s: s["evidence"].update(base_sha=OTHER, merge_parents=[OTHER, H]), "a stale check (tested another base)")
blocked(lambda w, s: s["evidence"].update(workflow_path=".github/workflows/fake.yml"), "a spoofed check (another workflow)")
blocked(lambda w, s: s["evidence"].update(workflow_blob=OTHER), "a check run by a modified check.yml")
blocked(lambda w, s: s["evidence"]["jobs"]["pull request"].update(attempt=2), "a wrong-attempt job (mixed rerun)")
blocked(lambda w, s: s["evidence"].update(synthetic=True), "synthetic evidence")
blocked(lambda w, s: s["evidence"].update(pr_number=PR + 1), "evidence for another pull request number")
blocked(lambda w, s: s["evidence"]["jobs"]["merge group"].update(conclusion="failure"), "the merge group job failed")
blocked(lambda w, s: s["evidence"]["jobs"].pop("route"), "the route job missing from the run")
blocked(lambda w, s: s["evidence"]["jobs"]["pull request"].update(conclusion="skipped"), "pull request skipped")
blocked(lambda w, s: s["evidence"]["jobs"]["attack-tests (as-is)"].update(conclusion="success"),
        "attack-tests ran (not the contribution route)")
blocked(lambda w, s: s["evidence"]["jobs"]["research record"].update(conclusion="success"), "the research route ran")
blocked(lambda w, s: s["evidence"]["jobs"].update({"extra": {"attempt": 1, "conclusion": "success"}}),
        "a job the workflow does not define")
blocked(lambda w, s: s["evidence"]["jobs"].update({"attack-tests": {"attempt": 1, "conclusion": "failure"}}),
        "an unexpanded attack-tests job that failed")
for name, mut in (("the attack-tests legs absent", lambda j: [j.pop(k) for k in list(j) if k.startswith("attack-tests")]),
                  ("research absent", lambda j: j.pop("research record")),
                  ("merge group absent on pull-request evidence (route, which needs it, succeeded)", lambda j: j.pop("merge group")),
                  ("one unexpanded skipped attack-tests job", lambda j: ([j.pop(k) for k in list(j) if k.startswith("attack-tests")],
                                                                         j.update({"attack-tests": {"attempt": 1, "conclusion": "skipped"}})))):
    w, st = World(), Store()
    mut(w.snaps[PR]["evidence"]["jobs"])
    run(w, st)
    check(f"5. inapplicable jobs are not required: {name}: enqueued", len(w.enqueued) == 1, ops(st))
want = W.expected_jobs(CHECK_YML, "pull_request")
check("5. the job set is derived from check.yml's own route table (contribution: route, pull request and "
      "check required; research and attack-tests inapplicable)",
      want and want["required"] == {"route": "success", "check": "success", "pull request": "success"}
      and want["inapplicable"] == ["research record"] and "merge group" in want["optional"], want)
check("5. on merge_group the merge group job is required",
      W.expected_jobs(CHECK_YML, "merge_group")["required"].get("merge group") == "success")
check("5. a check.yml without that route table gives no job set (never a guess)",
      W.expected_jobs(b"name: check\n", "pull_request") is None)


def art(mut, name):
    w, st = World(), Store()
    mut(w)
    run(w, st)
    check(f"5. {name}: nothing sent", not w.enqueued, ops(st))


art(lambda w: w.arts.update({PR: None}), "no ACCEPTED artifact")
art(lambda w: w.arts[PR].update(digest="sha256:"), "an empty digest")
art(lambda w: w.arts[PR].update(digest="sha256:" + "0" * 64), "a digest the bytes do not have")
art(lambda w: w.arts[PR].update(archive=w.arts[PR]["archive"] + b"x"), "bytes changed after the digest")
art(lambda w: w.arts.update({PR: artifact_for(w.snaps[PR], verdict="REJECTED")}), "a REJECTED verdict")
art(lambda w: w.arts.update({PR: artifact_for(w.snaps[PR], blob=OTHER)}), "a verdict for other bytes")
art(lambda w: w.arts.update({PR: artifact_for(w.snaps[PR], run_attempt=2)}), "a verdict from another attempt")
art(lambda w: w.arts.update({PR: artifact_for(w.snaps[PR], generation="reopened:1")}), "a verdict for another lifecycle")
art(lambda w: w.arts.update({PR: dict(w.arts[PR], kind="maintainer-captured-canary")}),
    "maintainer-captured canary evidence offered through the artifact interface")
art(lambda w: w.arts.update({PR: {"verdict": "ACCEPTED", "path": "x"}}), "a shaped dict instead of an artifact")

# ---------------------------------------------------------------- 6
print("6. incomplete reads; a missing ledger")
for what in ("main", "enable", "protection", "pulls", "snapshot"):
    w, st = World(), Store()
    w.incomplete.add(what)
    log = run(w, st)
    check(f"6. an incomplete {what} read: nothing sent", not w.enqueued and not ops(st), log)
blocked(lambda w, s: s["pr"].update(listing_complete=False), "files, commits or reviews listed incompletely")
blocked(lambda w, s: s["claims"].update(complete=False), "an incomplete claims replay")
blocked(lambda w, s: s["claims"].update(expires_at="2026-12-20T02:59:30Z"), "an expired claims replay")


class BadStore(Store):
    def read(self):
        raise W.Incomplete("ledger ref unreadable")
w = World()
log = run(w, BadStore())
check("6. an unreadable ledger: stop, nothing sent", not w.enqueued and whats(log) == ["stop"], log)
w = World()
log = run(w, Store(initialized=False))
check("6. a missing ledger is a fault, never a fresh allowance", not w.enqueued and "missing ledger" in reasons(log), log)
w, st = World(), Store()
st.L["charges"] = {"A1": 3}
log = run(w, st)
check("6. a ledger whose charges contradict its operations: stop", not w.enqueued and whats(log) == ["stop"], log)
w, st = World(), Store()
w.enable = b'{"schema": "qpcp-automerge-enable/1", "enabled": "true", "authorization": "A1", "allowance": 2}'
run(w, st)
check('6. enabled given as the string "true": nothing sent', not w.enqueued)
w.enable = b'{"schema": "qpcp-automerge-enable/1", "enabled": true, "enabled": true, "authorization": "A1", "allowance": 2}'
run(w, st)
check("6. a duplicate key in enable.json: nothing sent", not w.enqueued)

# ---------------------------------------------------------------- 7
print("7. competing workers and lost ledger writes")
w, st = World(), Store()
v0, L0 = st.read()
run(w, st, worker="A")
st.pinned = (v0, L0)
w.state[PR]["in_queue"] = False
log_b = run(w, st, worker="B")
check("7. two workers: one enqueue; the other loses the compare-and-swap, never rebases, stops",
      len(w.enqueued) == 1 and "conflict" in reasons(log_b) and "never rebased" in reasons(log_b), log_b)
w, st = World(), Store()
st.mode = "lose-next"
log = run(w, st)
check("7. a reservation write lost and not applied: read back, not there, stop before any send",
      not w.enqueued and not ops(st), log)
w, st = World(), Store()
st.mode = "apply-lose-next"
log = run(w, st)
check("7. a reservation write applied but its reply lost: read back finds the transition, the run continues",
      w.enqueued == [(PR, H)] and ops(st)[0]["state"] == "enqueued", log)
w, st = World(), Store()
orig_cas = st.cas
k = {"n": 0}


def lose_outcome(version, L):
    k["n"] += 1
    if k["n"] == 3:
        return "unknown"         # the outcome write after the send: not applied, reply lost
    return orig_cas(version, L)
st.cas = lose_outcome
run(w, st)
check("7. the outcome write lost after the send: the operation stays `sending`", ops(st)[0]["state"] == "sending")
st.cas = orig_cas
log = run(w, st)
check("7. the next run does not decide for the owner: it stops for a manual assessment and writes nothing",
      len(w.enqueued) == 1 and ops(st)[0]["state"] == "sending" and "manual assessment" in reasons(log), log)

# ---------------------------------------------------------------- 8
print("8. uncertain and possibly live operations")
for applied in (True, False):
    w, st = World(), Store()
    w.enqueue_mode = "uncertain-applied" if applied else "uncertain"
    run(w, st)
    check(f"8. uncertain ({'applied' if applied else 'not applied'}): recorded unresolved, one request",
          ops(st)[0]["state"] == "unresolved" and len(w.enqueued) == 1)
    w.enqueue_mode = "ok"
    log = run(w, st)
    if applied:
        check("8. a POSITIVE observation (queued) resolves it to enqueued", ops(st)[0]["state"] == "enqueued", ops(st))
    else:
        check("8. a negative read never resolves it: still unresolved, manual assessment, nothing sent",
              ops(st)[0]["state"] == "unresolved" and len(w.enqueued) == 1 and "manual assessment" in reasons(log), log)
        for _ in range(3):
            run(w, st)
        check("8. repeated runs never send it again, in this or a fresh operation", len(w.enqueued) == 1 and len(ops(st)) == 1)
        bad = assessment(ops(st)[0])
        bad["operation"] = "x"
        st.L["operations"][0]["assessment"] = bad
        log = run(w, st)
        check("8. an assessment bound to another operation is refused", ops(st)[0]["state"] == "unresolved"
              and "not valid" in reasons(log), log)
        st.L["operations"][0]["assessment"] = True
        log = run(w, st)
        check("8. a bare truthy assessment is refused", ops(st)[0]["state"] == "unresolved", log)
        st.L["operations"][0]["assessment"] = assessment(ops(st)[0])
        run(w, st)
        check("8. a bound assessment makes it terminal", ops(st)[0]["state"] == "assessed")
        log = run(w, st)
        check("8. after the assessment, the same pull request is never resent under that authorization",
              len(w.enqueued) == 1 and "never resent" in reasons(log), log)
        w.merge_now()
        log = run(w, st)
        check("8. a late merge of an operation assessed as no effect is an incident (no operation-count cutoff)",
              ops(st)[0]["state"] == "incident" and "incident" in whats(log), log)

w, st = World(), Store()
orig = w.snapshot
calls, nested = {"n": 0}, []


def interleave(pr):
    calls["n"] += 1
    if calls["n"] == 2:
        nested.extend(run(w, st, worker="reconciler"))
    return orig(pr)
w.snapshot = interleave
log = run(w, st, worker="reserver")
check("8. a reconciler running while the owner is paused before its send decides nothing and writes nothing",
      "manual assessment" in reasons(nested) and "not-merged" not in json.dumps(st.L), nested)
check("8. the owner's send then proceeds and is recorded as its own", ops(st)[0]["state"] == "enqueued"
      and len(w.enqueued) == 1, log)
w, st = World(), Store()
w.enqueue_mode = "refuse"
run(w, st)
check("8. a definite refusal is recorded refused, charged, not retried", ops(st)[0]["state"] == "refused"
      and st.L["charges"] == {"A1": 1})
log = run(w, st)
check("8. a refused pull request is not resent under the same authorization", len(w.enqueued) == 1, log)

# ---------------------------------------------------------------- 9
print("9. stop and budget")
w, st = World(), Store()
run(w, st)
st.L["stop"] = {"level": "no-new", "at": NOW, "by": "maintainer"}
log = run(w, st)
check("9. the out-of-queue latch: the writer's queued entry is dequeued, with a durable intent first",
      w.dequeued == [PR] and ops(st)[0]["dequeue"]["state"] == "done" and "dequeued-on-stop" in whats(log), log)
run(w, st)
check("9. after its confirmed dequeue, the operation is dequeued (terminal, charged)",
      ops(st)[0]["state"] == "dequeued" and st.L["charges"] == {"A1": 1})
w2 = World()
w2.snaps[PR + 1] = base_snapshot()
log = run(w2, st)
check("9. with the latch set, nothing new is reserved", not w2.enqueued and "stop latch" in reasons(log), log)
w, st = World(), Store()
run(w, st)
w.enable = enable_bytes(enabled=False, auth=None, allowance=0)
orig_dq = w.dequeue


def lost_dequeue(pr):
    orig_dq(pr)
    raise W.Uncertain("timeout")
w.dequeue = lost_dequeue
log = run(w, st)
check("9. an uncertain dequeue leaves its intent pending", ops(st)[0]["dequeue"]["state"] == "pending", ops(st))
log = run(w, st)
check("9. a pending dequeue is never repeated: manual assessment", len(w.dequeued) == 1 and "manual assessment" in reasons(log), log)
w, st = World(), Store()
run(w, st)
w.enable = enable_bytes(enabled=False, auth=None, allowance=0)
run(w, st)
run(w, st)
run(w, st)
check("9. the stopped authorization is retired", "A1" in st.L["retired"], st.L)
w.enable = enable_bytes(auth="A1")
log = run(w, st)
check("9. re-enabling the SAME id does not revive it", len(w.enqueued) == 1 and "retired" in reasons(log), log)
w.enable = enable_bytes(auth="B2", allowance=1)
log = run(w, st)
check("9. a NEW authorization is a new decision: it may send, with its own allowance",
      len(w.enqueued) == 2 and ops(st)[-1]["authorization"] == "B2", log)
w, st = World(), Store()
w.enable = enable_bytes(allowance=1)
w.snaps[PR + 1] = base_snapshot()
w.snaps[PR + 1]["pr"]["number"] = PR + 1
w.state[PR + 1] = {"merged": False, "in_queue": False, "merge_commit": None}
w.enqueue_mode = "refuse"
run(w, st)
log = run(w, st)
check("9. a spent allowance never refills", len(w.enqueued) == 1 and "spent" in reasons(log), log)
w, st = World(), Store()
st.L["charges"] = {f"Z{i}": 1 for i in range(W.CEILING)}
st.L["operations"] = [{"id": f"op{i}", "owner": "x", "authorization": f"Z{i}", "pr": 1, "identity": {}, "state": "not-sent",
                       "reserved_at": NOW, "events": []} for i in range(W.CEILING)]
st.L["retired"] = st.L["seen"] = [f"Z{i}" for i in range(W.CEILING)]
w.enable = enable_bytes(auth="NEW", allowance=5)
log = run(w, st)
check(f"9. the cumulative ceiling ({W.CEILING}) across authorizations: a fresh id cannot refill it",
      not w.enqueued and "ceiling" in reasons(log), log)
check("9. invalid enable decisions are refused",
      all(W.parse_enable(enable_bytes(auth=a, allowance=al))[1] for a, al in (("A1", 0), (None, 2), ("A1", 11), ("bad id!", 1))))

# ---------------------------------------------------------------- 10
print("10. after the merge")
w, st = World(), Store()
to_merged(w, st)
check("10. a merge with a good receipt (the merge group job present) is recorded merged", ops(st)[0]["state"] == "merged", ops(st))
run(w, st)
check("10. verify-main is dispatched first, after a durable pending intent",
      [d[0] for d in w.dispatched] == ["verify-main"] and ops(st)[0]["followups"]["verify-main"]["state"] == "dispatched")
log = run(w, st)
check("10. status waits until the verification record of the merge exists",
      [d[0] for d in w.dispatched] == ["verify-main"] and "record" in reasons(log), log)
w.records.add(ops(st)[0]["merge_commit"])
run(w, st)
run(w, st)
check("10. then status, then triage (with pr and event=merged)",
      [d[0] for d in w.dispatched] == ["verify-main", "status", "triage"] and w.dispatched[2][1] == {"pr": str(PR), "event": "merged"},
      w.dispatched)
run(w, st)
check("10. then following, waiting for receipts", ops(st)[0]["state"] == "following")
w.snaps[PR + 1] = base_snapshot()
log = run(w, st)
check("10. owed follow-ups block every further send", len(w.enqueued) == 1 and "waiting" in whats(log), log)
w.receipts = {"verify": "succeeded", "record": "succeeded", "status": "succeeded", "triage": "succeeded"}
run(w, st)
check("10. with every receipt for the exact merge commit, complete", ops(st)[0]["state"] == "complete")
check("10. no dispatch is ever repeated", len(w.dispatched) == 3)
w, st = World(), Store()
to_merged(w, st)
orig_cas = st.cas
kk = {"n": 0}


def lose_dispatch_save(version, L):
    kk["n"] += 1
    if kk["n"] == 2:
        return "unknown"       # the save AFTER the dispatch: not applied, reply lost
    return orig_cas(version, L)
st.cas = lose_dispatch_save
run(w, st)
st.cas = orig_cas
check("10. a lost save after the dispatch leaves the intent pending", ops(st)[0]["followups"]["verify-main"]["state"] == "pending")
log = run(w, st)
check("10. the pending intent with its response lost holds for a manual receipt: never matched, never dispatched again",
      [d[0] for d in w.dispatched] == ["verify-main"] and ops(st)[0]["followups"]["verify-main"]["state"] == "pending"
      and "manual receipt" in reasons(log), log)
f = st.L["operations"][0]["followups"]["verify-main"]
f["receipt"] = {"intent": f["nonce"], "run_id": 901, "by": "maintainer", "at": NOW, "evidence_sha256": "2" * 64}
st.version += 1
run(w, st)
check("10. a bound manual receipt naming the intended run resolves the intent (validated), with no new dispatch",
      [d[0] for d in w.dispatched] == ["verify-main"] and ops(st)[0]["followups"]["verify-main"]["state"] == "dispatched"
      and ops(st)[0]["followups"]["verify-main"].get("validated") is True, ops(st)[0]["followups"])
w, st = World(), Store()
to_merged(w, st)
w.dispatch_mode = "uncertain"
run(w, st)
w.dispatch_mode = "ok"
log = run(w, st)
check("10. an uncertain dispatch: held for a manual receipt, never re-dispatched",
      len(w.dispatched) == 1 and "manual" in reasons(log), log)
w, st = World(), Store()
to_merged(w, st)
st.L["stop"] = {"level": "all", "at": NOW, "by": "maintainer"}
log = run(w, st)
check("10. the stop latch `all` holds owed publication (it stays owed)", not w.dispatched and "stays owed" in reasons(log), log)
for name, rec in (("verify-main failed", {"verify": "failed"}),
                  ("main moved before verify-main ran", {"main_moved_before_verify": True, "verify": "missing"})):
    w, st = World(), Store()
    to_merged(w, st)
    w.records.add("cd" * 20)
    for i in range(5):
        run(w, st)
    w.receipts = rec
    run(w, st)
    check(f"10. {name}: an incident", ops(st)[0]["state"] == "incident", ops(st))
for name, mut in (("parents other than [base, head]", lambda w: w.merge_now(parents_ok=False)),
                  ("a failed merge_group run", lambda w: w.merge_now(run_ok=False)),
                  ("a merge_group run without the merge group job",
                   lambda w: (w.merge_now(), w.mg_runs["cd" * 20]["jobs"].pop("merge group")))):
    w, st = World(), Store()
    run(w, st)
    mut(w)
    run(w, st)
    check(f"10. a merge with {name}: an incident", ops(st)[0]["state"] == "incident", ops(st))

# ---------------------------------------------------------------- 11
print("11. effective protection of main, bound to the snapshot")
check("11. the intended queue on main passes", prot_of(good_view()) == [])


def prot(mut, name):
    v = good_view()
    mut(v)
    p = prot_of(v)
    check(f"11. {name}: no base guarantee", p != [], p)


prot(lambda v: v["rulesets"][0]["conditions"]["ref_name"].update(exclude=["refs/heads/main"]), "the ruleset excludes main")
prot(lambda v: v["rulesets"][0].update(target="tag"), "a tag-target ruleset")
prot(lambda v: v["rulesets"][0]["conditions"]["ref_name"].update(include=["refs/heads/release"]), "the ruleset covers another branch")
prot(lambda v: (v["repository"].update(default_branch="trunk"),
                v["rulesets"][0]["conditions"]["ref_name"].update(include=["refs/heads/main"])),
     "the ruleset names main, but the default branch is another")
prot(lambda v: v["rulesets"][0].update(enforcement="evaluate"), "an evaluate-only ruleset")
prot(lambda v: v["rulesets"][0]["rules"][0]["parameters"].update(merge_method="SQUASH"), "squash method")
prot(lambda v: v["rulesets"][0]["rules"][0]["parameters"].update(max_entries_to_merge=5), "group size 5")
prot(lambda v: v["rulesets"][0]["rules"][0]["parameters"].update(max_entries_to_build=3), "build concurrency 3")
prot(lambda v: v["rulesets"][0].update(bypass_actors=[{"actor_id": 1}]), "a bypass actor")
prot(lambda v: v["rulesets"][0]["rules"].pop(1), "check not required")
prot(lambda v: v["rulesets"][0]["rules"][1]["parameters"]["required_status_checks"][0].pop("integration_id"),
     "`check` with no trusted source app")
prot(lambda v: v["rulesets"][0]["rules"][1]["parameters"]["required_status_checks"][0].update(integration_id=1),
     "`check` reported by another app")
prot(lambda v: v.update(rulesets_complete=False), "the ruleset listing incomplete (a page missing)")
prot(lambda v: v.update(effective_complete=False), "the effective-rules listing incomplete")
prot(lambda v: v.update(effective_rules=[]), "the effective rules show no queue: the views disagree")
prot(lambda v: v["rulesets"].append({"id": 9, "target": "branch", "enforcement": "active", "source_type": "Organization",
                                     "bypass_actors": [{"actor_id": 5}],
                                     "conditions": {"ref_name": {"include": ["~ALL"], "exclude": []},
                                                    "repository_name": {"include": ["~ALL"], "exclude": []}},
                                     "rules": [{"type": "deletion"}]}),
     "an inherited organization ruleset with a bypass actor")
prot(lambda v: v["rulesets"][0]["conditions"].update(something_new={"x": 1}), "a condition this reader does not understand")
prot(lambda v: v["effective_rules"][0]["parameters"].pop("max_entries_to_build"),
     "an effective merge queue missing a safety parameter")
prot(lambda v: v["effective_rules"][1].pop("parameters"), "an effective `check` rule without its parameters")
prot(lambda v: v["effective_rules"][1]["parameters"]["required_status_checks"][0].pop("integration_id"),
     "an effective `check` without its source")
prot(lambda v: v["effective_rules"].append({"type": "merge_queue", "ruleset_id": 77, "parameters": dict(GOOD_RULESET["rules"][0]["parameters"])}),
     "an effective rule from a ruleset the full view does not apply")
prot(lambda v: v["repository"].update(default_branch="trunk"), "a default branch other than main (refused explicitly)")
prot(lambda v: v["repository"].update(id=1), "a view of another repository")
check("11. a pull request whose base is not main: refused", prot_of(good_view(), base_ref="release") != [])
check("11. the repository and base binding are required arguments, with no defaults",
      W.protection_problems.__code__.co_argcount == 3 and W.protection_problems.__defaults__ is None)
w, st = World(), Store()
w.view["rulesets"][0]["conditions"]["ref_name"]["exclude"] = ["refs/heads/main"]
run(w, st)
check("11. with main excluded, nothing is sent", not w.enqueued and not ops(st))

# ---------------------------------------------------------------- 12
print("12. the external probes, each as a test")
w, st = World(), Store()
run(w, st)
check("12. baseline: one enqueue", len(w.enqueued) == 1)
w, st = World(), Store()
orig = w.snapshot
c = [0]


def reopen(pr):
    s = orig(pr)
    c[0] += 1
    if c[0] == 2:
        s["pr"]["generation"] = "reopened:999"
        s["evidence"]["pr_generation"] = "reopened:999"
    return s
w.snapshot = reopen
run(w, st)
check("12. coherent reopen before the send: no enqueue", len(w.enqueued) == 0, ops(st))
w, st = World(), Store()
orig = w.snapshot
c, nested = [0], []


def inter(pr):
    c[0] += 1
    if c[0] == 2:
        nested.extend(run(w, st, worker="reconciler"))
    return orig(pr)
w.snapshot = inter
run(w, st, worker="reserver")
check("12. a live reservation is not reconciled before its send (the ledger never says not-merged)",
      ops(st)[0]["state"] == "enqueued" and all(e["what"] == "stop" for e in nested), nested)
w, st = World(), Store()
to_merged(w, st)
real_cas, kc = st.cas, [0]


def lose_second(version, L):
    kc[0] += 1
    return "unknown" if kc[0] == 2 else real_cas(version, L)   # the save after the dispatch
st.cas = lose_second
run(w, st)
st.cas = real_cas
run(w, st)
check("12. a lost save after a dispatch: verify-main is dispatched once", [d[0] for d in w.dispatched].count("verify-main") == 1, w.dispatched)
w, st = World(), Store()
w.enqueue_mode = "uncertain"
run(w, st)
run(w, st)
w.enqueue_mode = "ok"
run(w, st)
check("12. an uncertain request and one negative read: no second enqueue", len(w.enqueued) == 1, [o["state"] for o in ops(st)])
v = good_view()
v["rulesets"][0]["conditions"]["ref_name"]["exclude"] = ["refs/heads/main"]
check("12. a ruleset excluding main fails", prot_of(v) != [])
v = good_view()
v["rulesets"][0]["target"] = "tag"
check("12. a tag-target ruleset fails", prot_of(v) != [])
w, st = World(), Store()
run(w, st)
mc = w.merge_now()
w.mg_runs[mc]["jobs"] = {"check": {"attempt": 1, "conclusion": "success"}}
check("12. a merge receipt with only `check` (no merge group job) fails",
      W.merge_receipt(w, ops(st)[0], w.state[PR])["problems"] != [])
w, st = World(), Store()
w.snaps[PR]["evidence"]["synthetic"] = True
w.arts[PR]["digest"] = "sha256:"
run(w, st)
check("12. synthetic evidence with an empty digest: no enqueue", len(w.enqueued) == 0)
w, st = World(), Store()
w.arts[PR]["digest"] = "sha256:"
run(w, st)
check("12. an empty digest alone: no enqueue", len(w.enqueued) == 0)
w, st = World(), Store()
jobs = w.snaps[PR]["evidence"]["jobs"]
for k in ("merge group", "research record"):
    jobs.pop(k)
run(w, st)
check("12. the probe's literal outside-author shape (route, pull request, check; both attack-tests legs skipped): enqueued",
      len(w.enqueued) == 1, ops(st))

# ---------------------------------------------------------------- 13
print("13. boundary probes of the revised writer, each as a test")


def t_reopen_with_artifact():
    w, st = World(), Store()
    orig, c = w.snapshot, [0]

    def reopen(pr):
        s = orig(pr)
        c[0] += 1
        if c[0] == 2:
            s["pr"]["generation"] = s["evidence"]["pr_generation"] = "reopened:999"
            w.arts[pr] = artifact_for(s)
        return s
    w.snapshot = reopen
    run(w, st)
    return len(w.enqueued) == 0, ops(st)


probe("13. a fully coherent reopen (pull request, evidence and artifact) before the send: no enqueue", t_reopen_with_artifact)


def t_view(change):
    def t():
        w, st = World(), Store()
        change(w.view)
        log = run(w, st)
        return len(w.enqueued) == 0, log
    return t


probe("13. protection of a default branch other than main: refused, no enqueue",
      t_view(lambda v: v["repository"].update(default_branch="release")))
probe("13. a protection view of another repository id than the snapshot's: no enqueue",
      t_view(lambda v: v["repository"].update(id=v["repository"]["id"] + 100)))
probe("13. effective merge-queue parameters contradicting the full ruleset (squash, nine entries): no enqueue",
      t_view(lambda v: v["effective_rules"][0].update(parameters={"merge_method": "SQUASH", "min_entries_to_merge": 1,
                                                                  "max_entries_to_merge": 9, "max_entries_to_build": 9})))
probe("13. an effective `check` from another integration than the full ruleset's: no enqueue",
      t_view(lambda v: v["effective_rules"][1].update(parameters={"required_status_checks": [{"context": "check", "integration_id": 999999}]})))


def t_assessment_on_merged():
    w, st = World(), Store()
    to_merged(w, st)
    w.dispatch_mode = "uncertain"
    run(w, st)
    op = st.L["operations"][0]
    op["assessment"] = assessment(op, outcome="incident-recorded")
    st.version += 1
    log = run(w, st)
    op = st.L["operations"][0]
    log2 = run(w, st)
    return (op["state"] == "incident" and "assessment" not in op and op["followups"]["verify-main"]["state"] == "pending"
            and "the assessment is not valid" not in reasons(log2)), {"state": op["state"], "log": log, "next": log2}


probe("13. a merged operation whose verify-main response was lost: its attached assessment is consumed (held, duties kept)",
      t_assessment_on_merged)


def t_unrelated_run():
    w, st = World(), Store()
    to_merged(w, st)
    op = st.L["operations"][0]
    op["followups"] = {"verify-main": {"state": "dispatched", "run_id": 801}, "status": {"state": "dispatched", "run_id": 802}}
    w.records.add(op["merge_commit"])
    w.runs[801] = w.run_for("verify-main", 801, inputs={})
    w.runs[802] = w.run_for("status", 802, inputs={})
    other = w.run_for("triage", 99901, inputs={"pr": str(PR + 1), "event": "merged"})
    w.runs[99901] = other
    w.auto_runs.append(w.run_for("triage", 99901, event="pull_request_target", pull_requests=[PR + 1]))
    w.dispatched_runs = lambda wf, since, head: [99901]
    w.dispatch_mode = "uncertain"
    run(w, st)
    run(w, st)
    run(w, st)
    tri = st.L["operations"][0]["followups"].get("triage") or {}
    return tri.get("run_id") != 99901 and st.L["operations"][0]["state"] == "merged", st.L["operations"][0]


probe("13. a lone triage run for another pull request is never adopted for the pending intent", t_unrelated_run)


def t_canary_base_moves():
    w, st = World(), Store()
    canary_setup(w)
    run(w, st)
    enq = len(w.enqueued) == 1
    w.main = OTHER
    run(w, st)
    dq = w.dequeued == [PR] and ops(st)[0].get("dequeue", {}).get("state") == "done"
    w2, st2 = World(), Store()
    canary_setup(w2)
    run(w2, st2)
    mc = w2.merge_now()
    w2.commits[mc]["parents"][0] = OTHER
    run(w2, st2)
    return enq and dq and ops(st2)[0]["state"] == "incident", {"queued": ops(st), "merged": ops(st2)}


probe("13. a canary whose base moves while queued is dequeued; a merge on another first parent is no canary receipt",
      t_canary_base_moves)


def t_all_level():
    table = getattr(W, "STOP_ACTIONS", None)
    doc_ok = "no mutation of any kind" not in (W.__doc__ or "")
    w, st = World(), Store()
    run(w, st)
    st.L["stop"] = {"level": "all"}
    st.version += 1
    writes = st.writes
    run(w, st)
    ok = (doc_ok and table is not None and table["all"] == {"read", "ledger", "dequeue"}
          and w.dequeued == [PR] and st.writes > writes and len(w.enqueued) == 1)
    return ok, {"doc_ok": doc_ok, "table": {k: sorted(v) for k, v in (table or {}).items() if k}, "dequeued": w.dequeued}


probe("13. the `all` level allows exactly reads, ledger writes and the dequeue of the writer's own entry, as documented",
      t_all_level)

# ---------------------------------------------------------------- 14
print("14. the canary route")
w, st = World(), Store()
calls = []
w.verdict = lambda pr, ev: calls.append(pr)
canary_setup(w)
log = run(w, st)
check("14. a canary with its bound capture: one enqueue, route canary, and the artifact interface never asked",
      len(w.enqueued) == 1 and ops(st)[0]["identity"]["route"] == "canary" and calls == [], log)
for name, kw in (("the deadline already passed", {"deadline": "2026-12-20T02:00:00Z"}),
                 ("an allowance of two", {"allowance": 2})):
    w, st = World(), Store()
    canary_setup(w, **kw)
    run(w, st)
    check(f"14. {name}: no enqueue", len(w.enqueued) == 0, ops(st))
for name, over in (("a capture posing as the trusted producer", {"snapshot": dict(base_snapshot())}),
                   ("a capture of another head", {"head": OTHER}),
                   ("a capture whose verifier result is not ACCEPTED", {"verifier": {"result": "REJECTED"}}),
                   ("a capture of another type", {"type": "artifact"})):
    w, st = World(), Store()
    canary_setup(w, **over)
    run(w, st)
    check(f"14. {name}: no enqueue", len(w.enqueued) == 0, ops(st))
w, st = World(), Store()
canary_setup(w)
w.captures[PR] = w.captures[PR] + b" "
run(w, st)
check("14. capture bytes other than the ones canary.json binds: no enqueue", len(w.enqueued) == 0)
w, st = World(), Store()
canary_setup(w)
w.captures = {}
w.arts = {PR: artifact_for(w.snaps[PR])}
run(w, st)
check("14. no capture, even with a good artifact present: no enqueue (the route never takes an artifact)", len(w.enqueued) == 0)
w, st = World(), Store()
canary_setup(w)
w.fresh[PR] = {"head_sha": H, "generation": "reopened:999", "state": "open", "draft": False, "base_ref": "main", "holds": []}
run(w, st)
check("14. a fresh read shows another lifecycle: no enqueue", len(w.enqueued) == 0)


def queued_canary():
    w, st = World(), Store()
    canary_setup(w)
    run(w, st)
    return w, st


for name, change, when in (
        ("unchanged", lambda w: None, NOW),
        ("the deadline passes", lambda w: None, "2026-12-20T04:00:01Z"),
        ("main moves", lambda w: setattr(w, "main", OTHER), NOW),
        ("the lifecycle changes", lambda w: w.fresh.__setitem__(PR, {"head_sha": H, "generation": "reopened:999", "state": "open",
                                                                     "draft": False, "base_ref": "main", "holds": []}), NOW),
        ("a project hold is labelled", lambda w: w.fresh.__setitem__(PR, {"head_sha": H, "generation": CASE["pr"]["generation"],
                                                                          "state": "open", "draft": False, "base_ref": "main",
                                                                          "holds": ["disputed"]}), NOW),
        ("canary.json is removed", lambda w: setattr(w, "canary", None), NOW)):
    w, st = queued_canary()
    change(w)
    log = W.run_once(w, st, when)
    want = [] if name == "unchanged" else [PR]
    check(f"14. while queued, {name}: {'it waits' if not want else 'dequeued, with a durable intent first'}",
          w.dequeued == want and len(w.enqueued) == 1 and (not want or ops(st)[0]["dequeue"]["state"] == "done"), log)
w, st = queued_canary()
w.merge_now()
run(w, st)
check("14. a canary merged on its fixed base: merged", ops(st)[0]["state"] == "merged", ops(st))
for name, change in (("after its deadline", lambda w: w.state[PR].update(merged_at="2026-12-20T04:30:00Z")),
                     ("with a project hold labelled", lambda w: w.fresh.__setitem__(PR, {"head_sha": H, "generation": CASE["pr"]["generation"],
                                                                                         "state": "closed", "draft": False, "base_ref": "main",
                                                                                         "holds": ["needs-maintainer"]})),
                     ("with another lifecycle", lambda w: w.fresh.__setitem__(PR, {"head_sha": H, "generation": "reopened:999",
                                                                                    "state": "closed", "draft": False, "base_ref": "main",
                                                                                    "holds": []}))):
    w, st = queued_canary()
    w.merge_now()
    change(w)
    run(w, st)
    check(f"14. a canary merged {name} (seen only afterwards): not a canary receipt, an incident with its merge commit recorded",
          ops(st)[0]["state"] == "incident" and ops(st)[0].get("merge_commit") == "cd" * 20, ops(st))
w, st = World(), Store()
run(w, st)
mc = w.merge_now()
w.commits[mc]["parents"][0] = OTHER
run(w, st)
check("14. the general route keeps its queue rule (another first parent with the group run): merged, unchanged and deferred",
      ops(st)[0]["state"] == "merged", ops(st))

# ---------------------------------------------------------------- 15
print("15. stop levels, the budget and follow-ups")
check("15. the stop table: no-new allows reads, ledger, dequeue and dispatch; all drops dispatch",
      W.STOP_ACTIONS["no-new"] == {"read", "ledger", "dequeue", "dispatch"} and W.STOP_ACTIONS["all"] == {"read", "ledger", "dequeue"})
w, st = World(), Store()
to_merged(w, st)
st.L["stop"] = {"level": "no-new"}
run(w, st)
check("15. no-new: owed publication is still dispatched", [d[0] for d in w.dispatched] == ["verify-main"], w.dispatched)
w, st = World(), Store()
st.L["stop"] = {"level": "no-new"}
run(w, st)
check("15. no-new: no reservation", not ops(st) and not w.enqueued)
w, st = World(), Store()
st.L = W.empty_ledger()
st.L["operations"] = [{"id": "c0", "state": "complete", "authorization": "CANARY-1", "pr": 500}] + \
    [{"id": f"o{i}", "state": "complete", "authorization": "A2", "pr": 501 + i} for i in range(8)]
st.L["charges"] = {"CANARY-1": 1, "A2": 8}
st.L["seen"], st.L["retired"] = ["CANARY-1", "A2"], ["CANARY-1"]
w.enable = enable_bytes(auth="A2", allowance=10)
run(w, st)
check("15. after one canary charge, the tenth charge in total is allowed (nine besides the canary)",
      len(w.enqueued) == 1 and sum(st.L["charges"].values()) == 10, st.L["charges"])
st.L["operations"][-1]["state"] = "complete"
w.snaps[PR + 1] = base_snapshot()
log = run(w, st)
check("15. then the ceiling of ten holds, though the authorization's allowance is not spent",
      len(w.enqueued) == 1 and "ceiling" in reasons(log), log)
w, st = World(), Store()
to_merged(w, st)
w.runs = {}
orig_dispatch = w.dispatch


def odd_dispatch(wf, inputs):
    rid = orig_dispatch(wf, inputs)
    w.runs[rid]["inputs"] = {"pr": "188", "event": "merged"}
    return rid
w.dispatch = odd_dispatch
run(w, st)
log = run(w, st)
check("15. the run id a dispatch returns is validated: other inputs hold, and nothing moves on",
      ops(st)[0]["state"] == "merged" and not ops(st)[0]["followups"]["verify-main"].get("validated")
      and len(w.dispatched) == 1 and "not the intended one" in reasons(log), log)
w, st = World(), Store()
to_merged(w, st)
w.dispatch_mode = "uncertain"
run(w, st)
f = st.L["operations"][0]["followups"]["verify-main"]
w.runs[555] = w.run_for("verify-main", 555, inputs={}, head=OTHER)
f["receipt"] = {"intent": f["nonce"], "run_id": 555, "by": "maintainer", "at": NOW, "evidence_sha256": "3" * 64}
st.version += 1
log = run(w, st)
check("15. a manual receipt naming a run on another head is refused", f["state"] == "pending" and "not valid" in reasons(log), log)
f["receipt"] = {"intent": "0" * 32, "run_id": 901, "by": "maintainer", "at": NOW, "evidence_sha256": "3" * 64}
st.version += 1
log = run(w, st)
check("15. a manual receipt bound to another intent is refused", "another intent" in reasons(log), log)
w, st = World(), Store()
to_merged(w, st)
w.auto_runs.append(w.run_for("verify-main", 700, event="push", head="cd" * 20))
run(w, st)
check("15. an automatic verify-main run on the merge commit is recorded as delivered; nothing is dispatched",
      not w.dispatched and ops(st)[0]["followups"]["verify-main"]["state"] == "delivered", ops(st)[0]["followups"])
w, st = World(), Store()
to_merged(w, st)
w.auto_runs.append(w.run_for("verify-main", 701, event="push", head="cd" * 20, status="in_progress", conclusion=None))
log = run(w, st)
check("15. an automatic run in progress is awaited; nothing is dispatched", not w.dispatched and "in progress" in reasons(log), log)
w, st = World(), Store()
to_merged(w, st)
w.auto_runs.append(w.run_for("verify-main", 702, event="push", head=OTHER))
run(w, st)
check("15. an automatic run on another head is not this merge's: the work is dispatched", [d[0] for d in w.dispatched] == ["verify-main"])
w, st = World(), Store()
to_merged(w, st)
w.records.add("cd" * 20)
w.auto_runs += [w.run_for("verify-main", 703, event="push", head="cd" * 20),
                w.run_for("status", 704, event="push", head="cd" * 20),
                w.run_for("triage", 705, event="pull_request_target", head=H, pull_requests=[PR])]
run(w, st)
check("15. all three delivered automatically: following, with no dispatch at all",
      not w.dispatched and ops(st)[0]["state"] == "following", ops(st)[0])
w, st = World(), Store()
to_merged(w, st)
w.records.add("cd" * 20)
w.auto_runs.append(w.run_for("status", 706, event="push", head="cd" * 20, created_at="2026-12-20T01:00:00Z"))
run(w, st)
run(w, st)
check("15. a status run that started before the verification record is not a delivery", "status" in [d[0] for d in w.dispatched], w.dispatched)
w, st = World(), Store()
to_merged(w, st)
w.dispatch_mode = "uncertain"
run(w, st)
op = st.L["operations"][0]
op["assessment"] = assessment(op, outcome="merged-accepted")
st.version += 1
log = run(w, st)
check("15. accepting a merged operation without handing off what is owed: refused, and said so",
      ops(st)[0]["state"] == "merged" and "hand off" in reasons(log), log)
op = st.L["operations"][0]
op["assessment"] = dict(assessment(op, outcome="merged-accepted"), handoff=["verify-main", "status", "triage"])
st.version += 1
run(w, st)
w.snaps[PR + 1] = base_snapshot()
log = run(w, st)
check("15. with an explicit handoff it closes, and every later send waits until the handed-off publication is confirmed",
      ops(st)[0]["state"] == "assessed" and len(w.enqueued) == 1 and "handed off" in reasons(log), log)
w.receipts = {"verify": "succeeded", "record": "succeeded", "status": "succeeded", "triage": "succeeded"}
log = run(w, st)
check("15. once reads confirm that publication, the hold is released (candidates are judged again)",
      "handed off" not in reasons(log) and any(e["what"] == "skip" and e.get("pr") == PR + 1 for e in log), log)
w, st = World(), Store()
to_merged(w, st)
op = st.L["operations"][0]
op["assessment"] = assessment(op, outcome="no-effect")
st.version += 1
log = run(w, st)
check("15. a merged operation assessed as having had no effect: refused", ops(st)[0]["state"] == "merged" and "no effect" in reasons(log), log)
w, st = World(), Store()
to_merged(w, st)
op = st.L["operations"][0]
op["assessment"] = assessment(op, outcome="incident-recorded")
st.version += 1
run(w, st)
op = st.L["operations"][0]
op["assessment"] = assessment(op, outcome="incident-recorded")
st.version += 1
log = run(w, st)
check("15. closing that incident still needs the explicit handoff of the owed follow-ups",
      ops(st)[0]["state"] == "incident" and "hand off" in reasons(log), log)

w, st = World(), Store()
run(w, st)
w.merge_now(run_ok=False)
run(w, st)
op = st.L["operations"][0]
check("15. a merge with a bad receipt is an incident that still records its merge commit (publication owed)",
      op["state"] == "incident" and op.get("merge_commit") == "cd" * 20, op)
op["assessment"] = assessment(op, outcome="incident-recorded")
st.version += 1
log = run(w, st)
check("15. closing it needs the handoff of all three follow-ups", ops(st)[0]["state"] == "incident" and "hand off" in reasons(log), log)
op = st.L["operations"][0]
op["assessment"] = dict(assessment(op, outcome="incident-recorded"), handoff=["verify-main", "status", "triage"])
st.version += 1
run(w, st)
w.snaps[PR + 1] = base_snapshot()
log = run(w, st)
check("15. with the handoff it closes, and sends wait for the handed-off publication",
      ops(st)[0]["state"] == "assessed" and "handed off" in reasons(log), log)
w, st = World(), Store()
w.enqueue_mode = "uncertain"
run(w, st)
w.merge_now()
op = st.L["operations"][0]
op["assessment"] = assessment(op, outcome="merged-accepted")
st.version += 1
log = run(w, st)
check("15. an uncertain send that in fact merged: accepting it first reads the merge, and needs the handoff",
      ops(st)[0]["state"] == "unresolved" and "hand off" in reasons(log), log)
w, st = World(), Store()
to_merged(w, st)
w.records.add("cd" * 20)
w.auto_runs += [w.run_for("verify-main", 710, event="schedule", head="cd" * 20),
                w.run_for("status", 711, event="workflow_run", head="cd" * 20),
                w.run_for("triage", 712, event="pull_request_target", head=M, pull_requests=[PR])]
run(w, st)
check("15. the workflows' own triggers count as delivery (a scheduled verify-main on the merge, status after verify-main)",
      not w.dispatched and ops(st)[0]["state"] == "following", ops(st)[0].get("followups"))
w, st = World(), Store()
to_merged(w, st)
w.records.add("cd" * 20)
w.auto_runs += [w.run_for("verify-main", 720, event="push", head="cd" * 20),
                w.run_for("status", 721, event="push", head="cd" * 20),
                w.run_for("triage", 722, event="pull_request_target", pull_requests=[PR], created_at="2026-12-20T01:00:00Z")]
run(w, st)
check("15. a triage run of this pull request from before its merge is not the merged handling: triage is dispatched",
      [d[0] for d in w.dispatched] == ["triage"], w.dispatched)
print()
print(f"passed: {len(FAILS)} failure(s)" if not FAILS else f"FAILED: {len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)

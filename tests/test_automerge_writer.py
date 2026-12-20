#!/usr/bin/env python3
"""The proof-automerge writer (scripts/automerge_writer.py), DISABLED: tests against a fake GitHub and
a fake compare-and-swap ledger. Nothing here touches the network.

    python3 -I tests/test_automerge_writer.py

  1. Disabled as shipped: enable.json off with allowance 0, the workflow read-only with its send job
     `if: false`, no CLI command that sends, the live adapter refuses every mutation.
  2. The positive path, for a proof and for a refutation: one enqueue, bound to the head.
  3. Changes between the plan and the send: head, base, retarget, close, reopen, a new
     changes-requested review, the enable decision.
  4. Steps and files: disputed, retired, held by another account; forbidden or modified files.
  5. Checks: stale base, spoofed workflow, wrong attempt, a missing job, the verdict artifact.
  6. Incomplete reads.
  7. Two competing workers; a lost ledger write.
  8. Uncertain responses: no retry, reconciled by reads, a late effect is an incident.
  9. Stop and budget: a stale worker after stop and re-enable, retired ids, a spent allowance,
     the stop path with a queued entry.
 10. After the merge: the receipt, one dispatch per run, the follow-up receipts, incidents.
 11. The server gate: the merge queue as check.yml requires it.
"""

import copy
import importlib.util
import json
import re
import sys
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
            print("        ", json.dumps(detail, default=str)[:600])


NOW = "2026-12-20T03:00:00Z"
CASE = json.loads((ROOT / "tests" / "automerge_cases" / "187.json").read_text())["snapshot"]
M = CASE["main"]["sha"]
H = CASE["pr"]["head_sha"]
PR = CASE["pr"]["number"]
OTHER = "ab" * 20


def base_snapshot(kind="proof"):
    s = copy.deepcopy(CASE)
    s["captured_at"] = NOW
    s["system"] = {"enabled": True, "kill_switch": False, "server_gate": True, "issue_mapping": "main-controlled",
                   "health": {"state": "ok", "last_refresh": "succeeded"}}
    s["evidence"]["synthetic"] = False
    s["evidence"]["producer"] = "trusted-producer"
    s["evidence"]["jobs"] = {"route": {"attempt": 1, "conclusion": "success"},
                             "pull request": {"attempt": 1, "conclusion": "success"},
                             "attack-tests (contribution)": {"attempt": 1, "conclusion": "success"},
                             "check": {"attempt": 1, "conclusion": "success"}}
    s["claims"]["observed_at"] = "2026-12-20T02:59:00Z"
    s["claims"]["expires_at"] = "2026-12-20T03:30:00Z"
    if kind == "refutation":
        s["pr"]["files"][0]["filename"] = s["pr"]["files"][0]["filename"].replace("Proofs", "Refutations")
    return s


def verdict_for(s):
    f = s["pr"]["files"][0]
    return {"verdict": "ACCEPTED", "path": f["filename"], "blob": f["sha"], "head_sha": s["pr"]["head_sha"],
            "base_sha": s["main"]["sha"], "run_id": s["evidence"]["run_id"],
            "run_attempt": s["evidence"]["run_attempt"], "artifact_id": 4242, "digest": "sha256:" + "0" * 64}


GOOD_RULES = [{"enforcement": "active", "bypass_actors": [], "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"]}},
               "rules": [{"type": "merge_queue", "parameters": {"merge_method": "MERGE", "min_entries_to_merge": 1,
                                                                "max_entries_to_merge": 1, "max_entries_to_build": 1}},
                         {"type": "required_status_checks",
                          "parameters": {"required_status_checks": [{"context": "check"}]}}]}]


def enable_bytes(enabled=True, auth="A1", allowance=2):
    return json.dumps({"schema": W.ENABLE_SCHEMA, "enabled": enabled, "authorization": auth if enabled or auth else None,
                       "allowance": allowance}).encode()


class World:
    """A fake GitHub. `before_send` runs between the reservation and the final reread."""

    def __init__(self, kind="proof"):
        self.main = M
        self.enable = enable_bytes()
        self.rules = copy.deepcopy(GOOD_RULES)
        self.snaps = {PR: base_snapshot(kind)}
        self.verdicts = {PR: verdict_for(self.snaps[PR])}
        self.state = {PR: {"merged": False, "in_queue": False, "merge_commit": None}}
        self.enqueued, self.dequeued, self.dispatched = [], [], []
        self.enqueue_mode = "ok"
        self.before_send = None
        self.incomplete = set()
        self.commits, self.mg_runs, self.receipts = {}, {}, {}
        self._reads_after_reserve = 0

    def _maybe(self, what):
        if what in self.incomplete:
            raise W.Incomplete(what)

    def main_tip(self):
        self._maybe("main")
        return self.main

    def file_at(self, sha, path):
        self._maybe("enable")
        assert path == W.ENABLE_PATH
        return self.enable

    def rulesets(self):
        self._maybe("rulesets")
        return copy.deepcopy(self.rules)

    def open_pulls(self):
        self._maybe("pulls")
        return sorted(self.snaps)

    def snapshot(self, pr):
        self._maybe("snapshot")
        s = copy.deepcopy(self.snaps[pr])
        s["main"]["sha"] = self.main
        return s

    def verdict(self, pr, ev):
        return copy.deepcopy(self.verdicts.get(pr))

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

    def dispatch(self, wf, inputs):
        self.dispatched.append((wf, inputs))
        return 900 + len(self.dispatched)

    def commit(self, sha):
        return self.commits.get(sha)

    def merge_group_run(self, sha):
        return self.mg_runs.get(sha)

    def on_main(self, sha):
        return sha in self.commits

    def followup_receipts(self, sha, pr):
        return dict(self.receipts)

    # -- helpers for scenarios
    def merge_now(self, pr=PR, parents_ok=True, run_ok=True):
        mc = "cd" * 20
        self.state[pr].update(merged=True, in_queue=False, merge_commit=mc)
        self.commits[mc] = {"parents": [M, H if parents_ok else OTHER], "tree": "ef" * 20}
        self.mg_runs[mc] = {"id": 77, "workflow_path": ".github/workflows/check.yml", "event": "merge_group",
                            "attempt": 1, "jobs": {"merge group": {"conclusion": "success", "attempt": 1},
                                                   "check": {"conclusion": "success" if run_ok else "failure", "attempt": 1}}}
        self.main = mc
        return mc


class Store:
    def __init__(self):
        self.version, self.L, self.mode, self.pinned = 0, None, "ok", None
        self.writes = 0

    def read(self):
        if self.pinned is not None:
            v, L = self.pinned
            self.pinned = None
            return v, copy.deepcopy(L)
        return self.version, copy.deepcopy(self.L)

    def cas(self, version, L):
        if self.mode == "lose-next":
            self.mode = "ok"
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
check("1. the CLI offers only `plan`", 'argv[0] != "plan"' in src and "send" not in re.findall(r'argv\[0\] [!=]= "(\w+)"', src))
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

# ---------------------------------------------------------------- 2
print("2. the positive path")
for kind in ("proof", "refutation"):
    w, st = World(kind), Store()
    log = run(w, st)
    o = ops(st)
    check(f"2. {kind}: exactly one enqueue, bound to the head", w.enqueued == [(PR, H)], log)
    check(f"2. {kind}: recorded reserved then enqueued, one charge",
          o and o[0]["state"] == "enqueued" and o[0]["kind"] == kind and st.L["charges"] == {"A1": 1}, o)
    log = run(w, st)
    check(f"2. {kind}: while it is queued, a second run sends nothing", len(w.enqueued) == 1 and "waiting" in whats(log), log)

# ---------------------------------------------------------------- 3
print("3. changes between the plan and the send")


def raced(change, name, expect_skip=False):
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
    return w, st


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
raced(lambda w, s: s["pr"]["effective_reviews"].append({"user": "someone", "state": "CHANGES_REQUESTED"}),
      "a review requesting changes arrives")
raced(lambda w, s: s["pr"]["labels"].append("needs-maintainer"), "a hold label arrives")


def disable(w, s):
    w.enable = enable_bytes(enabled=False, auth=None, allowance=0)
raced(disable, "the writer is disabled")


def reenable(w, s):
    w.enable = enable_bytes(auth="B1")
raced(reenable, "stop and re-enable under a new authorization (a stale worker)")


def unrule(w, s):
    w.rules = []
raced(unrule, "the merge queue rule disappears")

# ---------------------------------------------------------------- 4
print("4. steps and files")


def blocked(mut, name, kind="proof"):
    w, st = World(kind), Store()
    mut(w, w.snaps[PR])
    w.verdicts[PR] = verdict_for(w.snaps[PR]) if w.verdicts.get(PR) else None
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
print("5. checks and the verdict artifact")
blocked(lambda w, s: s["evidence"].update(base_sha=OTHER, merge_parents=[OTHER, H]), "a stale check (tested another base)")
blocked(lambda w, s: s["evidence"].update(workflow_path=".github/workflows/fake.yml"), "a spoofed check (another workflow)")
blocked(lambda w, s: s["evidence"].update(workflow_blob=OTHER), "a check run by a modified check.yml")
blocked(lambda w, s: s["evidence"]["jobs"]["pull request"].update(attempt=2), "a wrong-attempt job (mixed rerun)")
blocked(lambda w, s: s["evidence"]["jobs"].pop("attack-tests (contribution)"), "a missing attack-tests job")
blocked(lambda w, s: s["evidence"].update(synthetic=True), "synthetic evidence")
blocked(lambda w, s: s["evidence"].update(pr_number=PR + 1), "evidence for another pull request number")


def no_verdict(w, s):
    w.verdicts[PR] = None
blocked(no_verdict, "no ACCEPTED artifact")
w, st = World(), Store()
w.verdicts[PR]["verdict"] = "REJECTED"
run(w, st)
check("5. a REJECTED artifact: nothing sent", not w.enqueued)
w, st = World(), Store()
w.verdicts[PR]["blob"] = OTHER
run(w, st)
check("5. an artifact for other bytes: nothing sent", not w.enqueued)
w, st = World(), Store()
w.verdicts[PR]["run_attempt"] = 2
run(w, st)
check("5. an artifact from another attempt: nothing sent", not w.enqueued)

# ---------------------------------------------------------------- 6
print("6. incomplete reads")
for what in ("main", "enable", "rulesets", "pulls", "snapshot"):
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
w, st = World(), Store()
st.L = W.empty_ledger()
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
log_a = run(w, st, worker="A")
st.pinned = (v0, L0)        # worker B read the ledger before A's reservation landed
w.state[PR]["in_queue"] = False
log_b = run(w, st, worker="B")
check("7. two workers: one enqueue; the other loses the compare-and-swap and stops",
      len(w.enqueued) == 1 and any("ledger write conflict" in e.get("reason", "") for e in log_b), log_b)
w, st = World(), Store()
st.mode = "lose-next"
log = run(w, st)
check("7. a lost reservation write: stop before any send", not w.enqueued and not ops(st), log)
w, st = World(), Store()
orig = st.cas
n = {"k": 0}


def lose_after_send(version, L):
    n["k"] += 1
    return "unknown" if n["k"] == 2 else orig(version, L)
st.cas = lose_after_send
run(w, st)
check("7. the outcome write lost after the send: the operation stays reserved", ops(st)[0]["state"] == "reserved")
st.cas = orig
log = run(w, st)
check("7. the next run treats the reservation as unresolved and reconciles by reads; no resend",
      len(w.enqueued) == 1 and ops(st)[0]["state"] == "enqueued", (log, ops(st)))

# ---------------------------------------------------------------- 8
print("8. uncertain responses")
for applied in (True, False):
    w, st = World(), Store()
    w.enqueue_mode = "uncertain-applied" if applied else "uncertain"
    run(w, st)
    check(f"8. uncertain ({'applied' if applied else 'not applied'}): recorded unresolved, one request",
          ops(st)[0]["state"] == "unresolved" and len(w.enqueued) == 1)
    w.enqueue_mode = "ok"
    log = run(w, st)
    want = "enqueued" if applied else "not-merged"
    check(f"8. the next run reconciles by reads to {want}, and never retries",
          len(w.enqueued) == 1 and ops(st)[0]["state"] == want, (log, ops(st)))
    if not applied:
        log = run(w, st)
        check("8. after not-merged, the first charge is kept (no refill); a later send is a NEW operation "
              "from fresh reads, charged again, never a resend of the old one",
              st.L["charges"] == {"A1": 2} and len(w.enqueued) == 2 and ops(st)[0]["state"] == "not-merged"
              and ops(st)[1]["state"] == "enqueued" and ops(st)[1]["id"] != ops(st)[0]["id"], ops(st))
w, st = World(), Store()
w.enqueue_mode = "uncertain"
run(w, st)
run(w, st)
w.merge_now()
log = run(w, st)
check("8. a pull request merged after being recorded not-merged is an incident, and stops the writer",
      ops(st)[0]["state"] == "incident" and "incident" in whats(log), log)
w.snaps[PR + 1] = base_snapshot()
log = run(w, st)
check("8. an unassessed incident blocks every later send", len(w.enqueued) == 1 and whats(log) == ["stop"], log)
w, st = World(), Store()
w.enqueue_mode = "refuse"
run(w, st)
check("8. a definite refusal is recorded as refused, charged, not retried", ops(st)[0]["state"] == "refused"
      and st.L["charges"] == {"A1": 1})

# ---------------------------------------------------------------- 9
print("9. stop and budget")
w, st = World(), Store()
run(w, st)
w.enable = enable_bytes(enabled=False, auth=None, allowance=0)
log = run(w, st)
check("9. stop while queued: the writer's entry is dequeued and recorded", w.dequeued == [PR] and "dequeued-on-stop" in whats(log), log)
run(w, st)
check("9. the dequeued operation is terminal and stays charged", ops(st)[0]["state"] == "dequeued" and st.L["charges"] == {"A1": 1})
log = run(w, st)
check("9. the stopped authorization is retired", "A1" in st.L["retired"], st.L)
w.enable = enable_bytes(auth="A1")
log = run(w, st)
check("9. re-enabling the SAME id does not revive it", len(w.enqueued) == 1 and any("retired" in e.get("reason", "") for e in log), log)
w.enable = enable_bytes(auth="B2", allowance=1)
w.state[PR]["in_queue"] = False
log = run(w, st)
check("9. a NEW authorization may send, with its own allowance", len(w.enqueued) == 2 and ops(st)[-1]["authorization"] == "B2", log)
w, st = World(), Store()
w.enable = enable_bytes(allowance=1)
run(w, st)
w.state[PR]["in_queue"] = False
run(w, st)            # dequeued
log = run(w, st)
check("9. a spent allowance never refills (after a dequeue, nothing more is sent)",
      len(w.enqueued) == 1 and any("spent" in e.get("reason", "") for e in log), log)


def stale_worker(w, s):
    w.enable = enable_bytes(enabled=False, auth=None, allowance=0)
    w.enable = enable_bytes(auth="N3")      # stopped and re-enabled while this worker held A1's reservation
w, st = World(), Store()
orig = w.snapshot
k = {"n": 0}


def snap2(pr):
    k["n"] += 1
    if k["n"] == 2:
        stale_worker(w, None)
    return orig(pr)
w.snapshot = snap2
run(w, st)
check("9. a stale worker after stop and re-enable sends nothing under the old authorization",
      not w.enqueued and ops(st)[0]["state"] == "not-sent")
check("9. invalid enable decisions are refused",
      all(W.parse_enable(enable_bytes(auth=a, allowance=al))[1] for a, al in (("A1", 0), (None, 2), ("A1", 11), ("bad id!", 1))))

# ---------------------------------------------------------------- 10
print("10. after the merge")
w, st = World(), Store()
run(w, st)
mc = w.merge_now()
log = run(w, st)
check("10. a merge with a good receipt is recorded merged", ops(st)[0]["state"] == "merged" and ops(st)[0]["merge_commit"] == mc, log)
for i in range(3):
    run(w, st)
check("10. exactly three follow-ups dispatched, one per run",
      [d[0] for d in w.dispatched] == ["verify-main", "status", "triage"] and w.dispatched[2][1] == {"pr": str(PR), "event": "merged"},
      w.dispatched)
run(w, st)
check("10. then following, waiting for receipts", ops(st)[0]["state"] == "following")
w.snaps[PR + 1] = base_snapshot()
log = run(w, st)
check("10. owed follow-ups block every further send", len(w.enqueued) == 1 and "waiting" in whats(log), log)
w.receipts = {"verify": "succeeded", "record": "succeeded", "status": "succeeded", "triage": "succeeded"}
log = run(w, st)
check("10. with every receipt for the exact merge commit, complete", ops(st)[0]["state"] == "complete", log)
check("10. no dispatch is ever repeated", len(w.dispatched) == 3)
for name, rec in (("verify-main failed", {"verify": "failed"}),
                  ("main moved before verify-main ran", {"main_moved_before_verify": True, "verify": "missing"})):
    w, st = World(), Store()
    run(w, st)
    w.merge_now()
    for i in range(5):
        run(w, st)
    w.receipts = rec
    run(w, st)
    check(f"10. {name}: an incident", ops(st)[0]["state"] == "incident", ops(st))
for name, kw in (("parents other than [base, head]", {"parents_ok": False}), ("a failed merge_group run", {"run_ok": False})):
    w, st = World(), Store()
    run(w, st)
    w.merge_now(**kw)
    run(w, st)
    check(f"10. a merge with {name}: an incident", ops(st)[0]["state"] == "incident", ops(st))

# ---------------------------------------------------------------- 11
print("11. the server gate")
check("11. the intended merge queue passes", W.ruleset_problems(GOOD_RULES) == [])
check("11. today's protect-main (no queue, strict off) fails",
      W.ruleset_problems([{"enforcement": "active", "bypass_actors": [], "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"]}},
                           "rules": [{"type": "required_status_checks", "parameters": {"required_status_checks": [{"context": "check"}],
                                                                                       "strict_required_status_checks_policy": False}}]}]) != [])
for name, mut in (("squash method", lambda r: r[0]["rules"][0]["parameters"].update(merge_method="SQUASH")),
                  ("group size 5", lambda r: r[0]["rules"][0]["parameters"].update(max_entries_to_merge=5)),
                  ("concurrency 3", lambda r: r[0]["rules"][0]["parameters"].update(max_entries_to_build=3)),
                  ("a bypass actor", lambda r: r[0].update(bypass_actors=[{"actor_id": 1}])),
                  ("check not required", lambda r: r[0]["rules"].pop(1)),
                  ("an evaluate-only ruleset", lambda r: r[0].update(enforcement="evaluate"))):
    r = copy.deepcopy(GOOD_RULES)
    mut(r)
    check(f"11. {name}: no base guarantee", W.ruleset_problems(r) != [])
w, st = World(), Store()
w.rules = []
run(w, st)
check("11. without the queue rule, nothing is sent", not w.enqueued and not ops(st))

print()
print(f"passed: {len(FAILS)} failure(s)" if not FAILS else f"FAILED: {len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)

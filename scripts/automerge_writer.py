#!/usr/bin/env python3
"""The proof-automerge WRITER: DISABLED. The design is automerge/DESIGN.md.

    automerge_writer.py plan [<pr-number>...]   READ-ONLY: what one run would do, as JSON. It never
                                                 sends, reserves, dispatches or writes anything.

There is no command that sends. The send path (`run_once` below) is exercised only by
tests/test_automerge_writer.py, against a fake gateway and a fake ledger. automerge/enable.json says
enabled: false with allowance 0, .github/workflows/automerge-writer.yml has read-only permissions and
its send job is `if: false`, and the live gateway's mutating methods refuse unless a send was
explicitly constructed (the CLI never constructs one).

ONE RUN = AT MOST ONE MUTATION.
  1. Read the ledger (a compare-and-swap store). An unreadable or invalid ledger: stop.
  2. If an operation is open (reserved, unresolved, enqueued, merged, following) or an incident is
     unassessed, only RECONCILE it by reads, and dispatch owed follow-ups. Nothing new is sent.
  3. Read enable.json at main's tip. Retire any authorization seen disabled or replaced; a retired
     id is never honoured again. Stop unless enabled, the id is not retired, and allowance remains.
  4. Read the protect-main ruleset: a merge queue (method MERGE, group size 1..1, concurrency 1),
     `check` required, no bypass actors. Otherwise no send.
  5. For one candidate: a fresh snapshot and the decision model must say "would-merge", and the
     ACCEPTED verdict artifact must match the snapshot (path, blob, head, base).
  6. RESERVE in the ledger (charge taken now, never refunded). A lost compare-and-swap: stop.
  7. Immediately before the send, read again: enable.json, the ruleset, a new snapshot and decision,
     the verdict. Anything different: record not-sent, stop.
  8. Send enqueuePullRequest(expectedHeadOid = H). The outcome is recorded: enqueued, refused, or
     UNRESOLVED (timeout, connection loss, 5xx, an unparsable reply). Never retried.
"""

import base64
import hashlib
import importlib.util
import json
import os
import re
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


model = _load("qpcp_automerge_model", "scripts/automerge_model.py")
loads_strict = model.loads_strict

ENABLE_PATH = "automerge/enable.json"
ENABLE_SCHEMA = "qpcp-automerge-enable/1"
LEDGER_SCHEMA = "qpcp-automerge-ledger/1"
LEDGER_REF = "refs/heads/automerge-ledger"
FOLLOWUPS = ("verify-main", "status", "triage")
OPEN_STATES = ("reserved", "unresolved", "enqueued", "merged", "following")
TERMINAL_STATES = ("not-sent", "refused", "dequeued", "not-merged", "complete")
STATES = OPEN_STATES + TERMINAL_STATES + ("incident",)
AUTH_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
MAX_ALLOWANCE = 10
REQUIRED_PR_JOBS = ("route", "pull request", "check")
REQUIRED_PR_JOB_PREFIX = "attack-tests"


class Uncertain(Exception):
    """The mutation may or may not have taken effect (timeout, connection loss, 5xx, bad reply)."""


class Refused(Exception):
    """The server definitely did not perform the mutation (a definite, parsed refusal)."""


class Incomplete(Exception):
    """A read could not be completed: never a stand-in for a complete one."""


# ---------------------------------------------------------------- enable decision

def parse_enable(data):
    """(decision, problems). A decision is usable only with no problems."""
    try:
        e = loads_strict(data) if isinstance(data, (bytes, str)) else data
    except (ValueError, UnicodeDecodeError) as x:
        return None, [f"enable.json is not strict JSON ({x})"]
    p = []
    if type(e) is not dict or set(e) != {"schema", "enabled", "authorization", "allowance"}:
        return None, ["enable.json must have exactly schema, enabled, authorization and allowance"]
    if e["schema"] != ENABLE_SCHEMA:
        p.append("enable.json has another schema")
    if e["enabled"] is not True and e["enabled"] is not False:
        p.append("enabled must be true or false")
    if e["authorization"] is not None and not (type(e["authorization"]) is str and AUTH_ID.fullmatch(e["authorization"])):
        p.append("authorization must be null or a short id")
    if type(e["allowance"]) is not int or not 0 <= e["allowance"] <= MAX_ALLOWANCE:
        p.append(f"allowance must be an integer in [0, {MAX_ALLOWANCE}]")
    if e.get("enabled") is True and (e.get("authorization") is None or e.get("allowance") == 0):
        p.append("an enabled decision needs an authorization id and a positive allowance")
    return (e if not p else None), p


# ---------------------------------------------------------------- ledger

def empty_ledger():
    return {"schema": LEDGER_SCHEMA, "retired": [], "seen": [], "charges": {}, "operations": []}


def ledger_problems(L):
    if type(L) is not dict or set(L) != {"schema", "retired", "seen", "charges", "operations"}:
        return ["the ledger has the wrong keys"]
    p = []
    if L["schema"] != LEDGER_SCHEMA:
        p.append("the ledger has another schema")
    if not all(type(x) is str for x in L["retired"] + L["seen"]):
        p.append("retired and seen must list ids")
    if type(L["charges"]) is not dict or not all(type(v) is int and v >= 0 for v in L["charges"].values()):
        p.append("charges must map ids to non-negative integers")
    ids = set()
    for op in L["operations"] if type(L["operations"]) is list else [None]:
        if type(op) is not dict or op.get("state") not in STATES or op.get("id") in ids:
            p.append("an operation is malformed, has an unknown state, or repeats an id")
            break
        ids.add(op["id"])
    else:
        charged = {}
        for op in L["operations"]:
            charged[op["authorization"]] = charged.get(op["authorization"], 0) + 1
        if charged != {k: v for k, v in L["charges"].items() if v}:
            p.append("the charges do not equal the reservations recorded: contradictory")
    return p


def open_operation(L):
    ops = [o for o in L["operations"] if o["state"] in OPEN_STATES or (o["state"] == "incident" and not o.get("assessment"))]
    return ops[0] if ops else None


def remaining(L, auth, allowance):
    return allowance - L["charges"].get(auth, 0)


# ---------------------------------------------------------------- server gate

def ruleset_problems(rulesets):
    """The base guarantee needs the merge queue on main exactly as check.yml's group job expects."""
    if rulesets is None:
        return ["the rulesets could not be read"]
    active = [r for r in rulesets if r.get("enforcement") == "active"
              and "~DEFAULT_BRANCH" in (r.get("conditions", {}).get("ref_name", {}).get("include") or [])]
    if not active:
        return ["no active ruleset on the default branch"]
    p = []
    if any(r.get("bypass_actors") for r in active):
        p.append("a ruleset on main has bypass actors")
    rules = [x for r in active for x in r.get("rules", [])]
    mq = [x for x in rules if x.get("type") == "merge_queue"]
    if not mq:
        p.append("no merge queue is required on main: no base guarantee, no send")
    else:
        q = mq[0].get("parameters", {})
        want = {"merge_method": "MERGE", "min_entries_to_merge": 1, "max_entries_to_merge": 1,
                "max_entries_to_build": 1}
        bad = sorted(k for k, v in want.items() if q.get(k) != v)
        if bad:
            p.append(f"the merge queue is not configured as check.yml requires ({', '.join(bad)})")
    req = [x for x in rules if x.get("type") == "required_status_checks"]
    if not any(c.get("context") == "check" for x in req for c in x.get("parameters", {}).get("required_status_checks", [])):
        p.append("`check` is not a required status check")
    return p


# ---------------------------------------------------------------- eligibility

def verdict_problems(snap, verdict):
    """The ACCEPTED artifact from the bound check run must name exactly this file, blob, head and base."""
    if verdict is None:
        return ["no ACCEPTED verdict artifact (no producer exists in check.yml today)"]
    ev = snap.get("evidence") or {}
    f = (snap.get("pr", {}).get("files") or [{}])[0]
    want = {"verdict": "ACCEPTED", "path": f.get("filename"), "blob": f.get("sha"),
            "head_sha": snap["pr"]["head_sha"], "base_sha": snap["main"]["sha"],
            "run_id": ev.get("run_id"), "run_attempt": ev.get("run_attempt")}
    bad = sorted(k for k, v in want.items() if verdict.get(k) != v or v is None)
    if not (type(verdict.get("artifact_id")) is int and isinstance(verdict.get("digest"), str)
            and verdict["digest"].startswith("sha256:")):
        bad.append("artifact identity")
    return [f"the verdict artifact does not match ({', '.join(bad)})"] if bad else []


def evidence_jobs_ok(ev):
    jobs, a = ev.get("jobs", {}), ev.get("run_attempt")
    named = all(j in jobs and jobs[j]["conclusion"] == "success" and jobs[j]["attempt"] == a for j in REQUIRED_PR_JOBS)
    attack = [j for j in jobs if j.startswith(REQUIRED_PR_JOB_PREFIX)]
    return named and attack and all(jobs[j]["conclusion"] == "success" and jobs[j]["attempt"] == a for j in attack)


def assess(gw, pr, enable, ledger_ok):
    """(snapshot, decision, problems) for one pull request from FRESH reads. No send unless problems == []."""
    problems = []
    snap = gw.snapshot(pr)
    if snap is None:
        return None, None, ["the snapshot could not be read completely"]
    rules = ruleset_problems(gw.rulesets())
    snap = json.loads(json.dumps(snap))
    snap["system"] = {"enabled": enable is not None and enable["enabled"] is True, "kill_switch": False,
                      "server_gate": not rules, "issue_mapping": snap["system"].get("issue_mapping"),
                      "health": {"state": "ok", "last_refresh": "succeeded"} if ledger_ok else None}
    d = model.decide(snap)
    if d["decision"] != "would-merge":
        problems.append(f"the decision is {d['decision']}: " + "; ".join((d["case_reasons"] + d["activation_reasons"])[:6]))
    problems += rules
    ev = snap.get("evidence")
    if isinstance(ev, dict) and not evidence_jobs_ok(ev):
        problems.append("not every required check job succeeded in the bound attempt")
    problems += verdict_problems(snap, gw.verdict(pr, ev))
    return snap, d, problems


# ---------------------------------------------------------------- one run

class Run:
    def __init__(self, gw, store, now, worker):
        self.gw, self.store, self.now, self.worker = gw, store, now, worker
        self.log = []

    def say(self, what, **kw):
        self.log.append(dict(what=what, at=self.now, **kw))

    def save(self, version, L, why):
        """Compare-and-swap. Returns the new version, or None (lost or unknown: the run stops)."""
        r = self.store.cas(version, L)
        if r in ("conflict", "unknown") or r is None:
            self.say("stop", reason=f"ledger write {r or 'unknown'} while recording {why}")
            return None
        return r


def run_once(gw, store, now, worker=None, candidates=None):
    """One writer run. Returns its log (list of dicts). At most one mutation is sent."""
    R = Run(gw, store, now, worker or uuid.uuid4().hex[:12])
    try:
        version, L = store.read()
    except Incomplete as e:
        R.say("stop", reason=f"the ledger could not be read ({e})")
        return R.log
    if L is None:
        L = empty_ledger()
    lp = ledger_problems(L)
    if lp:
        R.say("stop", reason="the ledger is invalid: " + "; ".join(lp))
        return R.log

    op = open_operation(L)
    if op is not None:
        reconcile(R, version, L, op)
        return R.log
    if not watch_not_merged(R, version, L):
        return R.log

    # -- the enable decision, and retirement of any old authorization
    try:
        main = gw.main_tip()
        enable, ep = parse_enable(gw.file_at(main, ENABLE_PATH))
    except Incomplete as e:
        R.say("no-send", reason=f"the enable decision could not be read ({e})")
        return R.log
    if ep:
        R.say("no-send", reason="enable.json is invalid: " + "; ".join(ep))
        return R.log
    auth = enable["authorization"]
    retire = [a for a in L["seen"] if a not in L["retired"] and (a != auth or not enable["enabled"])]
    if retire:
        L["retired"] = L["retired"] + retire
        version = R.save(version, L, "retirement")
        if version is None:
            return R.log
        R.say("retired", authorizations=retire)
    if not enable["enabled"]:
        R.say("no-send", reason="automatic merging is not enabled (enable.json)")
        return R.log
    if auth in L["retired"]:
        R.say("no-send", reason=f"authorization {auth} was retired: a new enable needs a new id")
        return R.log
    if remaining(L, auth, enable["allowance"]) <= 0:
        R.say("no-send", reason=f"the allowance of authorization {auth} is spent (it never refills)")
        return R.log
    if auth not in L["seen"]:
        L["seen"] = L["seen"] + [auth]

    # -- one candidate
    try:
        pulls = candidates if candidates is not None else gw.open_pulls()
    except Incomplete as e:
        R.say("no-send", reason=f"the open pull requests could not be listed completely ({e})")
        return R.log
    chosen = None
    for pr in pulls:
        try:
            snap, d, problems = assess(gw, pr, enable, ledger_ok=True)
        except Incomplete as e:
            R.say("skip", pr=pr, reasons=[f"incomplete read: {e}"])
            continue
        if problems:
            R.say("skip", pr=pr, reasons=problems)
            continue
        chosen = (pr, snap, d)
        break
    if chosen is None:
        R.say("no-send", reason="no pull request is eligible")
        return R.log
    pr, snap, d = chosen
    t = d["tuple"]

    # -- reserve (the charge is taken now and never refunded)
    op = {"id": uuid.uuid4().hex, "worker": R.worker, "authorization": auth, "pr": pr,
          "generation": t["generation"], "kind": t["kind"], "step": t["step"], "path": t["path"],
          "head": t["head"], "base": t["base"], "repository_id": t["repository_id"],
          "state": "reserved", "reserved_at": now, "events": []}
    L["operations"] = L["operations"] + [op]
    L["charges"] = dict(L["charges"], **{auth: L["charges"].get(auth, 0) + 1})
    version = R.save(version, L, "the reservation")
    if version is None:
        return R.log
    R.say("reserved", pr=pr, head=op["head"], base=op["base"], authorization=auth)

    # -- read everything again, immediately before the send
    # The order is deliberate: the pull request's state first, then the ruleset, and the enable
    # decision LAST, closest to the send.
    why = []
    try:
        _, d2, problems2 = assess(gw, pr, enable, ledger_ok=True)
        why += problems2
        if d2 and d2.get("tuple", {}).get("head") != op["head"]:
            why.append("the head changed")
        main2 = gw.main_tip()
        if (d2 and d2.get("tuple", {}).get("base") != op["base"]) or main2 != op["base"]:
            why.append("main moved since the evidence was bound")
        enable2, ep2 = parse_enable(gw.file_at(main2, ENABLE_PATH))
        if ep2 or not enable2["enabled"] or enable2["authorization"] != auth:
            why.append("the enable decision changed (disabled, invalid or another authorization)")
    except Incomplete as e:
        why.append(f"the final reread was incomplete ({e})")
    if why:
        set_state(op, "not-sent", now, reasons=why)
        R.save(version, L, "not-sent")
        R.say("not-sent", pr=pr, reasons=why)
        return R.log

    # -- the one mutation
    op["events"].append({"at": now, "event": "send", "request": {"mutation": "enqueuePullRequest",
                                                                  "pr": pr, "expectedHeadOid": op["head"]}})
    try:
        entry = gw.enqueue(pr, op["head"])
        set_state(op, "enqueued", now, entry=entry)
        R.say("enqueued", pr=pr, head=op["head"])
    except Refused as e:
        set_state(op, "refused", now, reasons=[str(e)])
        R.say("refused", pr=pr, reason=str(e))
    except Uncertain as e:
        set_state(op, "unresolved", now, reasons=[str(e)])
        R.say("unresolved", pr=pr, reason=str(e))
    R.save(version, L, "the send's outcome")     # if this is lost, the op stays "reserved": reconciled as unresolved
    return R.log


def set_state(op, state, at, **kw):
    op["events"].append(dict(at=at, event=state, **kw))
    op["state"] = state


# ---------------------------------------------------------------- reconciliation (reads; owed dispatches only)

def reconcile(R, version, L, op):
    gw, now = R.gw, R.now
    if op["state"] == "incident":
        R.say("stop", reason=f"incident on #{op['pr']} awaits the maintainer's recorded assessment")
        return
    if op["state"] == "reserved":
        # A reservation without a recorded outcome may or may not have been sent.
        set_state(op, "unresolved", now, reasons=["a reservation with no recorded outcome"])
    try:
        st = gw.pr_state(op["pr"])
    except Incomplete as e:
        R.save(version, L, "unresolved")
        R.say("stop", reason=f"reconciliation read incomplete ({e}); nothing sent")
        return
    if op["state"] in ("unresolved", "enqueued"):
        if st["merged"]:
            receipt = merge_receipt(gw, op, st)
            if receipt["problems"]:
                set_state(op, "incident", now, reasons=receipt["problems"])
                R.say("incident", pr=op["pr"], reasons=receipt["problems"])
            else:
                op["merge_commit"] = st["merge_commit"]
                set_state(op, "merged", now, receipt=receipt)
                R.say("merged", pr=op["pr"], merge_commit=st["merge_commit"])
        elif st["in_queue"]:
            if op["state"] == "unresolved":
                set_state(op, "enqueued", now, reasons=["observed in the queue"])
            if not current_enable_ok(gw, op):
                try:
                    gw.dequeue(op["pr"])
                    R.say("dequeued-on-stop", pr=op["pr"])
                except (Refused, Uncertain) as e:
                    R.say("stop", reason=f"could not dequeue #{op['pr']} after a stop ({e}); still owed")
            else:
                R.say("waiting", pr=op["pr"], reason="in the merge queue")
        else:
            set_state(op, "not-merged" if op["state"] == "unresolved" else "dequeued", now,
                      reasons=["neither merged nor in the queue when read"])
            R.say(op["state"], pr=op["pr"])
        R.save(version, L, "reconciliation")
        return
    if op["state"] == "merged":
        op.setdefault("followups", {})
        for wf in FOLLOWUPS:
            if wf in op["followups"]:
                continue
            inputs = {"pr": str(op["pr"]), "event": "merged"} if wf == "triage" else {}
            try:
                run_id = gw.dispatch(wf, inputs)
                op["followups"][wf] = {"dispatched_at": now, "run_id": run_id, "state": "dispatched"}
            except Refused as e:
                op["followups"][wf] = {"dispatched_at": now, "state": "refused", "reason": str(e)}
            except Uncertain as e:
                op["followups"][wf] = {"dispatched_at": now, "state": "unresolved", "reason": str(e)}
            version = R.save(version, L, f"the {wf} dispatch")      # one dispatch per save: never re-sent
            if version is None:
                return
            R.say("dispatched", workflow=wf, pr=op["pr"])
            return
        set_state(op, "following", now)
        R.save(version, L, "following")
        return
    if op["state"] == "following":
        c = gw.followup_receipts(op["merge_commit"], op["pr"])
        bad = [k for k in ("verify", "record", "status", "triage") if c.get(k) == "failed"]
        bad += [f"{w} dispatch {f['state']}" for w, f in op["followups"].items() if f["state"] != "dispatched"]
        if c.get("main_moved_before_verify") and c.get("verify") != "succeeded":
            bad.append("main moved before verify-main ran on the merge commit: the exact receipt is missing")
        if bad:
            set_state(op, "incident", now, reasons=bad)
            R.say("incident", pr=op["pr"], reasons=bad)
        elif all(c.get(k) == "succeeded" for k in ("verify", "record", "status", "triage")):
            set_state(op, "complete", now, receipts=c)
            R.say("complete", pr=op["pr"], merge_commit=op["merge_commit"])
        else:
            R.say("waiting", pr=op["pr"], reason="follow-ups not yet confirmed: no further send")
        R.save(version, L, "follow-up receipts")


def merge_receipt(gw, op, st):
    p = []
    c = gw.commit(st["merge_commit"])
    if c is None:
        return {"problems": ["the merge commit could not be read"]}
    if len(c["parents"]) != 2 or c["parents"][1] != op["head"]:
        p.append("the merge commit's parents are not [base, the recorded head]")
    run = gw.merge_group_run(st["merge_commit"])
    if run is None or run.get("workflow_path") != ".github/workflows/check.yml" or run.get("event") != "merge_group":
        p.append("no merge_group run of check.yml on the merge commit")
    else:
        a = run["attempt"]
        if not (run["jobs"] and all(j["conclusion"] in ("success", "skipped") and j["attempt"] == a for j in run["jobs"].values())
                and run["jobs"].get("check", {}).get("conclusion") == "success"):
            p.append("the merge_group run did not succeed in one attempt")
    if not gw.on_main(st["merge_commit"]):
        p.append("the merge commit is not on main")
    return {"problems": p, "parents": c["parents"], "tree": c["tree"], "merge_group_run": (run or {}).get("id")}


def current_enable_ok(gw, op):
    try:
        e, ep = parse_enable(gw.file_at(gw.main_tip(), ENABLE_PATH))
    except Incomplete:
        return False
    return not ep and e["enabled"] is True and e["authorization"] == op["authorization"]


def watch_not_merged(R, version, L):
    """A pull request recorded as not merged that turns up merged or queued is an incident (a delayed request)."""
    for op in L["operations"][-MAX_ALLOWANCE * 3:]:
        if op["state"] == "not-merged":     # its send was uncertain: a late effect is possible
            try:
                st = R.gw.pr_state(op["pr"])
            except Incomplete as e:
                R.say("no-send", reason=f"could not re-read #{op['pr']} ({e})")
                return False
            if st["merged"] or st["in_queue"]:
                set_state(op, "incident", R.now, reasons=["merged or queued after being recorded as not merged"])
                R.save(version, L, "incident")
                R.say("incident", pr=op["pr"])
                return False
    return True


# ---------------------------------------------------------------- the live, read-only adapter

class GitHubReadOnly:
    """Live reads for `plan`. Every mutating method refuses: this package sends nothing."""

    def __init__(self, repo, token):
        self.shadow = _load("qpcp_automerge_shadow", "scripts/automerge_shadow.py")
        self.repo = repo
        self.reader = self.shadow.Reader(lambda path: self.shadow.http_get(path, token))

    def get(self, path):
        try:
            return self.reader.get(f"/repos/{self.repo}{path}")
        except self.shadow.Incomplete as e:
            raise Incomplete(str(e))

    def main_tip(self):
        return self.get("/commits/main")["sha"]

    def file_at(self, sha, path):
        return base64.b64decode(self.get(f"/contents/{path}?ref={sha}")["content"])

    def rulesets(self):
        return [self.get(f"/rulesets/{r['id']}") for r in self.get("/rulesets")]

    def open_pulls(self):
        return [p["number"] for p in self.get("/pulls?state=open&base=main&per_page=100")]

    def snapshot(self, pr):
        return None       # the shadow's snapshot leaves claims and evidence unknown: the decision waits

    def verdict(self, pr, ev):
        return None       # no producer exists

    def _refuse(self, *a, **k):
        raise Refused("this package sends nothing")

    enqueue = dequeue = dispatch = _refuse


class NoLedger:
    def read(self):
        return None, None

    def cas(self, version, L):
        return "conflict"


def main(argv):
    if not argv or argv[0] != "plan":
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        return 2
    gw = GitHubReadOnly(os.environ["GITHUB_REPOSITORY"], os.environ["GH_TOKEN"])
    pulls = [int(x) for x in argv[1:]] or None
    log = run_once(gw, NoLedger(), now=__import__("datetime").datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
                   candidates=pulls)
    print(json.dumps(log, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

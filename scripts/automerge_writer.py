#!/usr/bin/env python3
"""The proof-automerge WRITER: DISABLED. The design is automerge/DESIGN.md.

    automerge_writer.py plan [<pr-number>...]   READ-ONLY: what one run would do, as JSON. It never
                                                 sends, reserves, dispatches or writes anything.

There is no command that sends. The send path (`run_once`) is exercised only by
tests/test_automerge_writer.py, against a fake gateway and a fake ledger. automerge/enable.json says
enabled: false with allowance 0; .github/workflows/automerge-writer.yml has read-only permissions and
its send job is `if: false`; the live gateway's mutating methods refuse.

THE LEDGER (a Git ref, updated only by single-parent compare-and-swap transitions).
  - Every write is one transition from the version read, carrying a unique transition id. A lost
    write is resolved by reading back: the transition is there, or it is not. A conflict is never
    rebased or overwritten.
  - The ledger is initialized once by the maintainer. A missing ledger is a fault, never a fresh
    allowance.
  - `stop` is the out-of-queue latch the maintainer writes directly to the ledger ref: "no-new"
    (no reservation or enqueue; owed publication continues) or "all" (no mutation of any kind).
  - Charges are never refunded. Besides each authorization's allowance, the total across all
    authorizations never exceeds CEILING, so rotating ids cannot refill it.

OPERATIONS. One operation is open at a time, from reservation to complete follow-ups.
  reserved -> sending -> enqueued | refused | unresolved       written only by the OWNER (the worker
  reserved -> not-sent                                          that reserved it)
  While an operation is `reserved` or `sending`, its owner may still act: every other run stops,
  writes nothing about it, and asks for a manual assessment. A send is preceded by a durable
  `sending` record; if that write fails, nothing is sent.
  unresolved -> enqueued | merged | incident   only on a POSITIVE observation (queued, or merged with
  a valid receipt). A negative read never resolves it: it stays unresolved, and the writer stops
  for a manual assessment.
  enqueued -> merged | incident                (an enqueued entry that is neither queued nor merged
                                                becomes unresolved: ambiguous)
  merged -> following -> complete | incident   follow-ups, each with a durable pending intent first
  A manual assessment is valid only if it is bound to the operation's id and state; it makes the
  operation terminal and never returns the writer to sending that pull request under the same
  authorization.

ONE RUN = AT MOST ONE MUTATION (a ledger transition is not counted; it precedes the mutation).
"""

import base64
import fnmatch
import hashlib
import importlib.util
import io
import json
import os
import re
import sys
import uuid
import zipfile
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
CHECK_PATH = ".github/workflows/check.yml"
ENABLE_SCHEMA = "qpcp-automerge-enable/1"
LEDGER_SCHEMA = "qpcp-automerge-ledger/2"
LEDGER_REF = "refs/heads/automerge-ledger"
GITHUB_ACTIONS_APP = 15368          # the integration that must report `check`
FOLLOWUPS = ("verify-main", "status", "triage")
OWNER_STATES = ("reserved", "sending")
OPEN_STATES = OWNER_STATES + ("unresolved", "enqueued", "merged", "following", "incident")
TERMINAL_STATES = ("not-sent", "refused", "dequeued", "complete", "assessed")
STATES = OPEN_STATES + TERMINAL_STATES
SENT_STATES = ("sending", "enqueued", "refused", "dequeued", "unresolved", "merged", "following", "complete", "incident", "assessed")
AUTH_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
MAX_ALLOWANCE = 10
CEILING = 10                        # cumulative across every authorization
VERDICT_MEMBER = "contribution-verdict.json"
ASSESSMENT_OUTCOMES = ("no-effect", "merged-accepted", "incident-recorded")


class Uncertain(Exception):
    """The mutation may or may not have taken effect (timeout, connection loss, 5xx, bad reply)."""


class Refused(Exception):
    """The server definitely did not perform the mutation (a definite, parsed refusal)."""


class Incomplete(Exception):
    """A read could not be completed: never a stand-in for a complete one."""


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def blob_id(b):
    return hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()


def canonical(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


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

LEDGER_KEYS = {"schema", "transition", "stop", "retired", "seen", "charges", "operations"}


def empty_ledger():
    """What the maintainer writes ONCE to initialize the ledger ref. The writer never creates it."""
    return {"schema": LEDGER_SCHEMA, "transition": "init", "stop": None, "retired": [], "seen": [],
            "charges": {}, "operations": []}


def assessment_problems(op):
    a = op.get("assessment")
    if a is None:
        return ["no assessment"]
    if type(a) is not dict or set(a) != {"operation", "state", "outcome", "by", "at", "evidence_sha256"}:
        return ["the assessment has the wrong fields"]
    p = []
    if a["operation"] != op["id"]:
        p.append("the assessment names another operation")
    if a["state"] != op["state"]:
        p.append(f"the assessment was made for state {a['state']!r}, but the operation is {op['state']!r}")
    if a["outcome"] not in ASSESSMENT_OUTCOMES:
        p.append("the assessment's outcome is not one of " + ", ".join(ASSESSMENT_OUTCOMES))
    if not (type(a["by"]) is str and a["by"]) or model.instant(a["at"]) is None:
        p.append("the assessment needs who and when")
    if not (type(a["evidence_sha256"]) is str and HEX64.fullmatch(a["evidence_sha256"])):
        p.append("the assessment must bind its evidence by SHA-256")
    return p


def ledger_problems(L):
    if type(L) is not dict or set(L) != LEDGER_KEYS:
        return ["the ledger has the wrong keys"]
    p = []
    if L["schema"] != LEDGER_SCHEMA:
        p.append("the ledger has another schema")
    if L["stop"] is not None and not (type(L["stop"]) is dict and L["stop"].get("level") in ("no-new", "all")):
        p.append("stop must be null or a latch with level no-new or all")
    if not all(type(x) is str for x in L["retired"] + L["seen"]):
        p.append("retired and seen must list ids")
    if type(L["charges"]) is not dict or not all(type(v) is int and v >= 0 for v in L["charges"].values()):
        p.append("charges must map ids to non-negative integers")
    if type(L["operations"]) is not list:
        return p + ["operations must be a list"]
    ids = set()
    for op in L["operations"]:
        if type(op) is not dict or op.get("state") not in STATES or op.get("id") in ids:
            return p + ["an operation is malformed, has an unknown state, or repeats an id"]
        ids.add(op["id"])
        if op["state"] == "assessed" and assessment_problems(dict(op, state=op["assessment"]["state"]) if isinstance(op.get("assessment"), dict) else op):
            p.append(f"operation {op['id'][:8]} is assessed without a valid bound assessment")
    charged = {}
    for op in L["operations"]:
        charged[op["authorization"]] = charged.get(op["authorization"], 0) + 1
    if charged != {k: v for k, v in L["charges"].items() if v}:
        p.append("the charges do not equal the reservations recorded: contradictory")
    if sum(L["charges"].values()) > CEILING:
        p.append("the charges exceed the cumulative ceiling: contradictory")
    return p


def open_operation(L):
    for op in L["operations"]:
        if op["state"] in OPEN_STATES:
            return op
    return None


# ---------------------------------------------------------------- effective protection of the default branch

def _ref_matches(ref, default, patterns):
    for pat in patterns or []:
        if pat == "~ALL" or (pat == "~DEFAULT_BRANCH" and ref == f"refs/heads/{default}") or fnmatch.fnmatchcase(ref, pat):
            return True
    return False


def ruleset_applies(rs, repo):
    """True, False, or None (unknown: a condition this reader does not understand)."""
    if rs.get("enforcement") != "active":
        return False
    if rs.get("target") != "branch":
        return False
    ref = f"refs/heads/{repo['default_branch']}"
    cond = rs.get("conditions") or {}
    if set(cond) - {"ref_name", "repository_name", "repository_id"}:
        return None
    rn = cond.get("ref_name")
    if rn is None or not _ref_matches(ref, repo["default_branch"], rn.get("include")):
        return False
    if _ref_matches(ref, repo["default_branch"], rn.get("exclude")):
        return False
    if "repository_name" in cond:
        c = cond["repository_name"]
        name = repo["name"]
        if not any(p == "~ALL" or fnmatch.fnmatchcase(name, p) for p in c.get("include") or []):
            return False
        if any(p == "~ALL" or fnmatch.fnmatchcase(name, p) for p in c.get("exclude") or []):
            return False
    if "repository_id" in cond and repo["id"] not in (cond["repository_id"].get("repository_ids") or []):
        return False
    return True


def protection_problems(view):
    """The merge queue and a trusted `check` must protect the ACTUAL default branch, from complete listings.

    view = {"repository": {"id", "name", "default_branch"}, "rulesets": [full ruleset objects, the
    repository's and the inherited ones], "rulesets_complete": bool, "effective_rules": [{"type",
    "ruleset_id", "parameters"}] for the default branch, "effective_complete": bool}."""
    if not view or not view.get("repository"):
        return ["the repository and its default branch could not be read"]
    p = []
    if view.get("rulesets_complete") is not True:
        p.append("the rulesets were not listed completely (every page, inherited ones included)")
    if view.get("effective_complete") is not True:
        p.append("the effective rules of the default branch were not listed completely")
    applying = []
    for rs in view.get("rulesets") or []:
        a = ruleset_applies(rs, view["repository"])
        if a is None:
            p.append(f"ruleset {rs.get('id')} has a condition this reader does not understand")
        elif a:
            applying.append(rs)
    if not applying:
        return p + ["no active branch ruleset applies to the default branch"]
    if any(rs.get("bypass_actors") for rs in applying):
        p.append("a ruleset protecting the default branch has bypass actors")
    rules = [(rs["id"], r) for rs in applying for r in rs.get("rules", [])]
    mq = [r for _, r in rules if r.get("type") == "merge_queue"]
    if not mq:
        p.append("no merge queue is required on the default branch: no base guarantee, no send")
    else:
        want = {"merge_method": "MERGE", "min_entries_to_merge": 1, "max_entries_to_merge": 1, "max_entries_to_build": 1}
        for q in mq:
            bad = sorted(k for k, v in want.items() if q.get("parameters", {}).get(k) != v)
            if bad:
                p.append(f"a merge queue is not configured as check.yml requires ({', '.join(bad)})")
    checks = [c for _, r in rules if r.get("type") == "required_status_checks"
              for c in r.get("parameters", {}).get("required_status_checks", [])]
    named = [c for c in checks if c.get("context") == "check"]
    if not named:
        p.append("`check` is not a required status check")
    elif any(c.get("integration_id") != GITHUB_ACTIONS_APP for c in named):
        p.append("`check` is not bound to GitHub Actions as its source: another app could report it")
    eff = view.get("effective_rules") or []
    ids = {rs["id"] for rs in applying}
    if any(r.get("ruleset_id") not in ids for r in eff if r.get("type") in ("merge_queue", "required_status_checks")):
        p.append("the effective rules name a ruleset this reading does not apply: the views disagree")
    for t in ("merge_queue", "required_status_checks"):
        if any(r.get("type") == t for _, r in rules) and not any(r.get("type") == t for r in eff):
            p.append(f"the effective rules of the default branch do not include {t}: the views disagree")
    return p


# ---------------------------------------------------------------- the trusted job sets

JOB_NAMES = {"group": "merge group", "route": "route", "research": "research record",
             "pull-request": "pull request", "check": "check"}
ATTACK = "attack-tests"


def route_table(check_yml):
    """{"contribution:false": {"research": c, "pull-request": c, "attack-tests": c}, ...} from the
    trusted check.yml's own final gate (the one place the route's job set is decided)."""
    text = check_yml.decode() if isinstance(check_yml, bytes) else check_yml
    out = {}
    for route, a, b, c in re.findall(r'^\s+([a-z]+:(?:true|false))\)\s+want="(\w+) (\w+) (\w+)"', text, re.M):
        out[route] = {"research": a, "pull-request": b, "attack-tests": c}
    for key, name in JOB_NAMES.items():
        if key != "check" and not re.search(rf"^\s+name: {re.escape(name)}\s*$", text, re.M):
            return {}
    return out


def expected_jobs(check_yml, event):
    """The exact job set of a successful run for an OUTSIDE author's contribution, by event.

    required: listed, in the attempt, with that conclusion. inapplicable: jobs of other routes,
    justified skips: absent or skipped, never anything else. On merge_group the `merge group` job
    (it checks the group's base and parents) is required; on pull_request it does nothing, and
    `route` (which needs it) succeeding already implies it succeeded, so it may be absent there."""
    t = route_table(check_yml).get("contribution:false")
    if not t or event not in ("pull_request", "merge_group"):
        return None
    required = {"route": "success", "check": "success"}
    inapplicable = []
    for key, name in (("research", "research record"), ("pull-request", "pull request")):
        if t[key] == "success":
            required[name] = "success"
        else:
            inapplicable.append(name)
    if t["attack-tests"] == "success":
        return None                     # an outside author's route never runs attack-tests
    optional = {}
    if event == "merge_group":
        required["merge group"] = "success"
    else:
        optional["merge group"] = "success"
    return {"required": required, "optional": optional, "inapplicable": inapplicable, "event": event}


def jobs_problems(jobs, attempt, want):
    """Every listed job is known and in the attempt; required jobs succeeded; jobs of other routes
    (research, every attack-tests leg however GitHub names it) are absent or skipped."""
    if want is None:
        return ["the trusted check.yml's route table could not be read: the job set is unknown"]
    if type(jobs) is not dict:
        return ["the jobs are not listed"]
    p = []
    for name, concl in want["required"].items():
        j = jobs.get(name)
        if j is None:
            p.append(f"the job {name!r} is missing")
        elif j.get("attempt") != attempt or j.get("conclusion") != concl:
            p.append(f"the job {name!r} is {j.get('conclusion')} in attempt {j.get('attempt')}, not {concl} in {attempt}")
    for name, concl in want["optional"].items():
        j = jobs.get(name)
        if j is not None and (j.get("attempt") != attempt or j.get("conclusion") != concl):
            p.append(f"the job {name!r} is {j.get('conclusion')} in attempt {j.get('attempt')}, not {concl} in {attempt}")
    other = [n for n in jobs if n in want["inapplicable"] or n == ATTACK or n.startswith(ATTACK + " (")]
    for n in other:
        if jobs[n].get("conclusion") != "skipped" or jobs[n].get("attempt") != attempt:
            p.append(f"{n!r} belongs to another route and must be skipped (or absent), not {jobs[n].get('conclusion')}")
    unknown = sorted(n for n in jobs if n not in want["required"] and n not in want["optional"] and n not in other)
    if unknown:
        p.append(f"jobs this workflow does not define: {unknown}")
    return p


# ---------------------------------------------------------------- the verdict artifact

def verdict_problems(snap, art):
    """The ACCEPTED verdict, from the downloaded artifact bytes, never from a shaped dict."""
    if art is None:
        return ["no ACCEPTED verdict artifact (no producer exists in check.yml today)"]
    if type(art) is not dict or art.get("kind") != "artifact":
        return ["not an artifact: other evidence types (a maintainer-captured canary among them) "
                "never pass through the artifact interface"]
    d = art.get("digest")
    if not (type(art.get("artifact_id")) is int and art["artifact_id"] > 0):
        return ["the artifact has no id"]
    if not (type(d) is str and d.startswith("sha256:") and HEX64.fullmatch(d[7:])):
        return ["the artifact digest is not a complete sha256"]
    data = art.get("archive")
    if type(data) is not bytes or sha256(data) != d[7:]:
        return ["the downloaded bytes do not have the artifact's digest"]
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            names = z.namelist()
            if names != [VERDICT_MEMBER]:
                return [f"the artifact must hold exactly {VERDICT_MEMBER}"]
            v = loads_strict(z.read(VERDICT_MEMBER))
    except (zipfile.BadZipFile, ValueError, UnicodeDecodeError, KeyError) as e:
        return [f"the artifact cannot be read ({e.__class__.__name__})"]
    ev = snap.get("evidence") or {}
    f = (snap.get("pr", {}).get("files") or [{}])[0]
    want = {"verdict": "ACCEPTED", "repository_id": snap["repository"]["id"], "pr": snap["pr"]["number"],
            "generation": snap["pr"]["generation"], "path": f.get("filename"), "blob": f.get("sha"),
            "head_sha": snap["pr"]["head_sha"], "base_sha": snap["main"]["sha"],
            "run_id": ev.get("run_id"), "run_attempt": ev.get("run_attempt")}
    if type(v) is not dict:
        return ["the verdict is not an object"]
    bad = sorted(k for k, x in want.items() if x is None or v.get(k) != x)
    return [f"the verdict does not match ({', '.join(bad)})"] if bad else []


# ---------------------------------------------------------------- eligibility and identity

def identity(snap, d, art, enable_bytes, auth, prot):
    """Everything a reservation is bound to. The final reread must give exactly this."""
    ev = snap.get("evidence") or {}
    f = (snap["pr"]["files"] or [{}])[0]
    return {"repository_id": snap["repository"]["id"], "pr": snap["pr"]["number"],
            "generation": snap["pr"]["generation"], "head": snap["pr"]["head_sha"], "base": snap["main"]["sha"],
            "kind": d["tuple"].get("kind"), "step": d["tuple"].get("step"), "path": f.get("filename"),
            "blob": f.get("sha"), "evidence": json.loads(canonical(ev)),
            "verdict": {"artifact_id": (art or {}).get("artifact_id"), "digest": (art or {}).get("digest")},
            "authorization": auth, "enable_sha256": sha256(enable_bytes), "protection_sha256": prot}


def assess(gw, pr, enable, enable_bytes):
    """(identity, decision, problems) from FRESH reads. No send unless problems == []."""
    problems = []
    snap = gw.snapshot(pr)
    if snap is None:
        return None, None, ["the snapshot could not be read completely"]
    snap = json.loads(json.dumps(snap))
    view = gw.protection()
    prot = protection_problems(view)
    wf = gw.trusted_workflow(snap["main"]["sha"])
    if wf is None or blob_id(wf) != snap["main"]["workflow_blob"]:
        problems.append("the trusted check.yml at main could not be read, or is not main's blob")
        wf = b""
    snap["system"] = {"enabled": enable is not None and enable["enabled"] is True, "kill_switch": False,
                      "server_gate": not prot, "issue_mapping": snap["system"].get("issue_mapping"),
                      "health": {"state": "ok", "last_refresh": "succeeded"}}
    d = model.decide(snap)
    if d["decision"] != "would-merge":
        problems.append(f"the decision is {d['decision']}: " + "; ".join((d["case_reasons"] + d["activation_reasons"])[:6]))
    problems += prot
    ev = snap.get("evidence")
    if isinstance(ev, dict):
        problems += jobs_problems(ev.get("jobs", {}), ev.get("run_attempt"), expected_jobs(wf, "pull_request"))
    art = gw.verdict(pr, ev)
    problems += verdict_problems(snap, art)
    ident = identity(snap, d, art, enable_bytes,
                     enable["authorization"] if enable else None, sha256(canonical(view).encode()) if view else None)
    return ident, d, problems


# ---------------------------------------------------------------- one run

class Run:
    def __init__(self, gw, store, now, worker):
        self.gw, self.store, self.now, self.worker = gw, store, now, worker
        self.log = []

    def say(self, what, **kw):
        self.log.append(dict(what=what, at=self.now, **kw))

    def save(self, version, L, why):
        """One single-parent transition. Returns the new version, or None (the run stops).
        A lost write is resolved by reading back its unique transition id; a conflict is never rebased."""
        tid = uuid.uuid4().hex
        L["transition"] = tid
        r = self.store.cas(version, L)
        if r == "unknown":
            try:
                v2, L2 = self.store.read()
            except Incomplete:
                v2, L2 = None, None
            if L2 is not None and L2.get("transition") == tid:
                return v2
            self.say("stop", reason=f"ledger write lost while recording {why}; read back: not there (or unreadable)")
            return None
        if r == "conflict" or r is None:
            self.say("stop", reason=f"ledger write conflict while recording {why}: never rebased")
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
        R.say("stop", reason="no ledger: a missing ledger is a fault, never a fresh allowance (the maintainer initializes it once)")
        return R.log
    lp = ledger_problems(L)
    if lp:
        R.say("stop", reason="the ledger is invalid: " + "; ".join(lp))
        return R.log

    op = open_operation(L)
    if op is not None:
        reconcile(R, version, L, op)
        return R.log
    if not watch_late_effects(R, version, L):
        return R.log
    if L["stop"] is not None:
        R.say("no-send", reason=f"the stop latch is set ({L['stop']['level']})")
        return R.log

    # -- the enable decision, and retirement of any old authorization
    try:
        main = gw.main_tip()
        enable_bytes = gw.file_at(main, ENABLE_PATH)
        enable, ep = parse_enable(enable_bytes)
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
    if enable["allowance"] - L["charges"].get(auth, 0) <= 0:
        R.say("no-send", reason=f"the allowance of authorization {auth} is spent (it never refills)")
        return R.log
    if sum(L["charges"].values()) >= CEILING:
        R.say("no-send", reason=f"the cumulative ceiling of {CEILING} across all authorizations is reached")
        return R.log
    if auth not in L["seen"]:
        L["seen"] = L["seen"] + [auth]

    # -- one candidate; never a pull request already sent under this authorization
    sent_here = {o["pr"] for o in L["operations"] if o["authorization"] == auth and o["state"] in SENT_STATES}
    try:
        pulls = candidates if candidates is not None else gw.open_pulls()
    except Incomplete as e:
        R.say("no-send", reason=f"the open pull requests could not be listed completely ({e})")
        return R.log
    chosen = None
    for pr in pulls:
        if pr in sent_here:
            R.say("skip", pr=pr, reasons=["already sent once under this authorization: never resent automatically"])
            continue
        try:
            ident, d, problems = assess(gw, pr, enable, enable_bytes)
        except Incomplete as e:
            R.say("skip", pr=pr, reasons=[f"incomplete read: {e}"])
            continue
        if problems:
            R.say("skip", pr=pr, reasons=problems)
            continue
        chosen = (pr, ident)
        break
    if chosen is None:
        R.say("no-send", reason="no pull request is eligible")
        return R.log
    pr, ident = chosen

    # -- reserve (the charge is taken now and never refunded); this worker owns the operation
    op = {"id": uuid.uuid4().hex, "owner": R.worker, "authorization": auth, "pr": pr, "identity": ident,
          "state": "reserved", "reserved_at": now, "events": []}
    L["operations"] = L["operations"] + [op]
    L["charges"] = dict(L["charges"], **{auth: L["charges"].get(auth, 0) + 1})
    version = R.save(version, L, "the reservation")
    if version is None:
        return R.log
    R.say("reserved", pr=pr, head=ident["head"], base=ident["base"], authorization=auth)

    # -- read everything again, immediately before the send; the stop latch and enable decision LAST
    why = []
    try:
        ident2, d2, problems2 = assess(gw, pr, enable, enable_bytes)
        why += problems2
        if ident2 is not None:
            diff = sorted(k for k in ident if ident[k] != ident2.get(k))
            if diff:
                why.append(f"the reservation's identity changed ({', '.join(diff)}): a new decision is needed")
        main2 = gw.main_tip()
        if main2 != ident["base"]:
            why.append("main moved since the evidence was bound")
        eb2 = gw.file_at(main2, ENABLE_PATH)
        if sha256(eb2) != ident["enable_sha256"]:
            why.append("the enable decision changed")
        _, L_now = store.read()
        if L_now is None or L_now.get("stop") is not None:
            why.append("the stop latch is set, or the ledger is gone")
    except Incomplete as e:
        why.append(f"the final reread was incomplete ({e})")
    if why:
        set_state(op, "not-sent", now, reasons=why)
        R.save(version, L, "not-sent")
        R.say("not-sent", pr=pr, reasons=why)
        return R.log

    # -- the durable send intent; if it cannot be written, nothing is sent
    set_state(op, "sending", now, request={"mutation": "enqueuePullRequest", "pr": pr, "expectedHeadOid": ident["head"]})
    version = R.save(version, L, "the send intent")
    if version is None:
        return R.log

    # -- the one mutation
    try:
        entry = gw.enqueue(pr, ident["head"])
        set_state(op, "enqueued", now, entry=entry)
        R.say("enqueued", pr=pr, head=ident["head"])
    except Refused as e:
        set_state(op, "refused", now, reasons=[str(e)])
        R.say("refused", pr=pr, reason=str(e))
    except Uncertain as e:
        set_state(op, "unresolved", now, reasons=[str(e)])
        R.say("unresolved", pr=pr, reason=str(e))
    R.save(version, L, "the send's outcome")     # if lost, the op stays `sending`: manual assessment
    return R.log


def set_state(op, state, at, **kw):
    op["events"].append(dict(at=at, event=state, **kw))
    op["state"] = state


# ---------------------------------------------------------------- reconciliation (reads; owed duties only)

def manual(R, op, why):
    R.say("stop", pr=op["pr"], reason=f"{why}: manual assessment of operation {op['id'][:8]} needed; nothing sent")


def reconcile(R, version, L, op):
    gw, now = R.gw, R.now
    if op["state"] in OWNER_STATES + ("incident", "unresolved") and op.get("assessment") is not None:
        ap = assessment_problems(op)
        if ap:
            R.say("stop", reason="the assessment is not valid: " + "; ".join(ap))
            return
        op["assessed_from"] = op["state"]
        set_state(op, "assessed", now, assessment=op["assessment"])
        R.save(version, L, "the assessment")
        R.say("assessed", pr=op["pr"], outcome=op["assessment"]["outcome"])
        return
    if op["state"] in OWNER_STATES:
        manual(R, op, f"operation is {op['state']}: its owner may still act (a send may be in flight)")
        return
    if op["state"] == "incident":
        manual(R, op, f"incident on #{op['pr']}")
        return
    try:
        st = gw.pr_state(op["pr"])
    except Incomplete as e:
        manual(R, op, f"reconciliation read incomplete ({e})") if op["state"] == "unresolved" else \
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
            R.save(version, L, "reconciliation")
            return
        if st["in_queue"]:
            if op["state"] == "unresolved":
                set_state(op, "enqueued", now, reasons=["observed in the queue"])
                version = R.save(version, L, "observed in the queue")
                if version is None:
                    return
            if L["stop"] is not None or not current_enable_ok(gw, op):
                dequeue_on_stop(R, version, L, op)
            else:
                R.say("waiting", pr=op["pr"], reason="in the merge queue")
            return
        if op["state"] == "enqueued" and (op.get("dequeue") or {}).get("state") == "done":
            set_state(op, "dequeued", now, reasons=["removed by this writer's confirmed dequeue after a stop"])
            R.save(version, L, "dequeued")
            R.say("dequeued", pr=op["pr"])
            return
        if op["state"] == "enqueued":
            set_state(op, "unresolved", now, reasons=["neither queued nor merged when read: ambiguous"])
            R.save(version, L, "ambiguous")
        manual(R, op, "not observed queued or merged; one negative read is never a no-effect outcome")
        return
    if op["state"] == "merged":
        followups(R, version, L, op)
        return
    if op["state"] == "following":
        c = gw.followup_receipts(op["merge_commit"], op["pr"])
        bad = [k for k in ("verify", "record", "status", "triage") if c.get(k) == "failed"]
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
            return
        R.save(version, L, "follow-up receipts")


def dequeue_on_stop(R, version, L, op):
    """A cleanup duty after a stop: durable intent first; a lost outcome is never retried."""
    dq = op.get("dequeue")
    if dq is not None:
        if dq["state"] == "pending":
            manual(R, op, "a dequeue was intended and its outcome is unknown")
        else:
            R.say("waiting", pr=op["pr"], reason=f"dequeue {dq['state']}; the entry is still listed")
        return
    op["dequeue"] = {"state": "pending", "at": R.now, "nonce": uuid.uuid4().hex}
    version = R.save(version, L, "the dequeue intent")
    if version is None:
        return
    try:
        R.gw.dequeue(op["pr"])
        op["dequeue"]["state"] = "done"
        R.say("dequeued-on-stop", pr=op["pr"])
    except Refused as e:
        op["dequeue"]["state"] = "refused"
        R.say("stop", reason=f"could not dequeue #{op['pr']} after a stop ({e})")
    except Uncertain as e:
        op["dequeue"]["state"] = "pending"
        R.say("stop", reason=f"dequeue of #{op['pr']} uncertain ({e}); manual assessment")
        return
    R.save(version, L, "the dequeue outcome")


def followups(R, version, L, op):
    """verify-main, then status only once the verification record exists, then triage. Each dispatch
    is preceded by a durable pending intent; a pending intent is reconciled by reads, never re-sent."""
    gw, now = R.gw, R.now
    op.setdefault("followups", {})
    for wf in FOLLOWUPS:
        f = op["followups"].get(wf)
        if f is not None and f["state"] == "dispatched":
            continue
        if f is not None and f["state"] == "pending":
            runs = gw.dispatched_runs(wf, f["intent_at"], op["merge_commit"])
            if runs is None or len(runs) != 1:
                manual(R, op, f"the {wf} dispatch intent has {'an unreadable' if runs is None else len(runs)} "
                              "matching run(s): never dispatched again")
                return
            f.update(state="dispatched", run_id=runs[0], reconciled=True)
            version = R.save(version, L, f"the reconciled {wf} dispatch")
            if version is None:
                return
            continue
        if f is not None:
            manual(R, op, f"the {wf} dispatch is {f['state']}")
            return
        if wf == "status" and not gw.record_exists(op["merge_commit"]):
            R.say("waiting", pr=op["pr"], reason="status waits until the verification record of the merge exists")
            return
        if L["stop"] is not None and L["stop"]["level"] == "all":
            R.say("stop", reason="the stop latch (all) holds owed publication; it stays owed")
            return
        inputs = {"pr": str(op["pr"]), "event": "merged"} if wf == "triage" else {}
        op["followups"][wf] = {"state": "pending", "intent_at": now, "nonce": uuid.uuid4().hex, "inputs": inputs}
        version = R.save(version, L, f"the {wf} dispatch intent")
        if version is None:
            return
        try:
            run_id = gw.dispatch(wf, inputs)
            op["followups"][wf].update(state="dispatched", run_id=run_id)
        except Refused as e:
            op["followups"][wf].update(state="refused", reason=str(e))
        except Uncertain as e:
            R.say("stop", reason=f"the {wf} dispatch is uncertain ({e}); its intent stays pending")
            return
        R.save(version, L, f"the {wf} dispatch")      # if lost: pending, reconciled by reads next time
        R.say("dispatched", workflow=wf, pr=op["pr"])
        return
    set_state(op, "following", now)
    R.save(version, L, "following")


def merge_receipt(gw, op, st):
    p = []
    c = gw.commit(st["merge_commit"])
    if c is None:
        return {"problems": ["the merge commit could not be read"]}
    if len(c["parents"]) != 2 or c["parents"][1] != op["identity"]["head"]:
        p.append("the merge commit's parents are not [base, the recorded head]")
    run = gw.merge_group_run(st["merge_commit"])
    wf = gw.trusted_workflow(c["parents"][0]) if c.get("parents") else None
    if run is None or run.get("workflow_path") != CHECK_PATH or run.get("event") != "merge_group":
        p.append("no merge_group run of check.yml on the merge commit")
    else:
        p += jobs_problems(run.get("jobs", {}), run.get("attempt"), expected_jobs(wf or b"", "merge_group"))
    if not gw.on_main(st["merge_commit"]):
        p.append("the merge commit is not on main")
    return {"problems": p, "parents": c["parents"], "tree": c["tree"], "merge_group_run": (run or {}).get("id")}


def current_enable_ok(gw, op):
    try:
        e, ep = parse_enable(gw.file_at(gw.main_tip(), ENABLE_PATH))
    except Incomplete:
        return False
    return not ep and e["enabled"] is True and e["authorization"] == op["authorization"]


def watch_late_effects(R, version, L):
    """EVERY operation whose request may still take effect (assessed as no effect after an uncertain
    send) is re-read on every run, across all authorizations: a late merge or queue entry is an incident."""
    for op in L["operations"]:
        if op["state"] == "assessed" and op["assessment"]["outcome"] == "no-effect":
            try:
                st = R.gw.pr_state(op["pr"])
            except Incomplete as e:
                R.say("no-send", reason=f"could not re-read #{op['pr']} ({e})")
                return False
            if st["merged"] or st["in_queue"]:
                set_state(op, "incident", R.now, reasons=["merged or queued after being assessed as no effect"])
                op.pop("assessment", None)
                R.save(version, L, "incident")
                R.say("incident", pr=op["pr"])
                return False
    return True


# ---------------------------------------------------------------- the live, read-only adapter

class GitHubReadOnly:
    """Live reads for `plan`, from complete listings. Every mutating method refuses."""

    def __init__(self, repo, token):
        self.shadow = _load("qpcp_automerge_shadow", "scripts/automerge_shadow.py")
        self.repo = repo
        self.reader = self.shadow.Reader(lambda path: self.shadow.http_get(path, token))

    def get(self, path):
        try:
            return self.reader.get(f"/repos/{self.repo}{path}")
        except self.shadow.Incomplete as e:
            raise Incomplete(str(e))

    def pages(self, path, uniq):
        try:
            return self.shadow.all_pages(self.reader, f"/repos/{self.repo}{path}", uniq)
        except self.shadow.Incomplete as e:
            raise Incomplete(str(e))

    def main_tip(self):
        return self.get(f"/commits/{self.get('')['default_branch']}")["sha"]

    def file_at(self, sha, path):
        return base64.b64decode(self.get(f"/contents/{path}?ref={sha}")["content"])

    def trusted_workflow(self, sha):
        return self.file_at(sha, CHECK_PATH)

    def protection(self):
        r = self.get("")
        listed = self.pages("/rulesets?includes_parents=true", lambda x: x["id"])
        full = [self.get(f"/rulesets/{x['id']}") for x in listed]
        eff = self.pages(f"/rules/branches/{r['default_branch']}", lambda x: (x.get("ruleset_id"), x.get("type")))
        return {"repository": {"id": r["id"], "name": r["name"], "default_branch": r["default_branch"]},
                "rulesets": full, "rulesets_complete": True, "effective_rules": eff, "effective_complete": True}

    def open_pulls(self):
        try:
            got = self.shadow.stable_pages(self.reader, f"/repos/{self.repo}/pulls?state=open&base=main",
                                           lambda p: p["number"], lambda p: (p["head"]["sha"], p["updated_at"]))
        except self.shadow.Incomplete as e:
            raise Incomplete(str(e))
        return [p["number"] for p in got]

    def snapshot(self, pr):
        return None       # lifecycle, claims and evidence are not produced yet: the decision waits

    def verdict(self, pr, ev):
        return None       # no producer exists

    def _refuse(self, *a, **k):
        raise Refused("this package sends nothing")

    enqueue = dequeue = dispatch = _refuse


class PlanLedger:
    """For `plan` only: an initialized empty ledger in memory that refuses every write."""

    def read(self):
        return 0, empty_ledger()

    def cas(self, version, L):
        return "conflict"


def main(argv):
    if not argv or argv[0] != "plan":
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        return 2
    gw = GitHubReadOnly(os.environ["GITHUB_REPOSITORY"], os.environ["GH_TOKEN"])
    pulls = [int(x) for x in argv[1:]] or None
    log = run_once(gw, PlanLedger(), now=__import__("datetime").datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
                   candidates=pulls)
    print(json.dumps(log, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

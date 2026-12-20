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
  - `stop` is the out-of-queue latch the maintainer writes directly to the ledger ref. Its exact
    allowed action classes are STOP_ACTIONS below: "no-new" forbids reservations and enqueues (cleanup
    and owed publication continue); "all" also forbids follow-up dispatches (publication stays owed),
    but still reads, writes the ledger and dequeues this writer's own queue entry. It is NOT "no
    mutation of any kind".
  - Charges are never refunded: a reservation spends one, whatever its outcome (not-sent, refused,
    uncertain). Besides each authorization's allowance, the total across all authorizations ever
    recorded never exceeds CEILING (the canary included), so rotating ids cannot refill it.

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
  merged -> following -> complete | incident   follow-ups, each with a durable pending intent first;
  a dispatch's returned run id is kept and that run is validated (repository, workflow and version,
  event, head, inputs). A lost response holds for a manual receipt bound to the intent; a run is never
  adopted by workflow, time and head alone. Work already delivered automatically is recorded, not
  dispatched again.
  A manual assessment is valid only if it is bound to the operation's id and state; it makes the
  operation terminal and never returns the writer to sending that pull request under the same
  authorization. On a merged operation it never drops the publication still owed: it records an
  incident (held), or hands the owed work off explicitly, and every later send waits until reads
  confirm that work.

ROUTES. The general route needs a trusted verdict producer, which does not exist. The CANARY route is
selected only by a main-controlled automerge/canary.json (absent as shipped): one fixed tuple, one
charge, a deadline, and a maintainer-captured evidence type that never enters through the artifact
interface. While queued it is re-assessed every run; any change dequeues it. A merge whose first
parent is not the fixed base is not a canary receipt.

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
CANARY_PATH = "automerge/canary.json"
CANARY_SCHEMA = "qpcp-automerge-canary/1"
CANARY_EVIDENCE = "maintainer-captured-canary"
TARGET = "main"                      # this writer is main-only: base ref, default branch and protection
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

# The stop latch: exactly which action classes each level allows.
#   read      GitHub and ledger reads
#   ledger    ledger transitions recording observations, receipts, assessments, retirements, and the
#             durable intent of an allowed action
#   reserve   a new reservation (it spends a charge)
#   enqueue   the one send
#   dequeue   removing this writer's own queue entry (cleanup after a stop, or an invalidated canary)
#   dispatch  a follow-up dispatch (owed publication)
STOP_ACTIONS = {
    None: frozenset({"read", "ledger", "reserve", "enqueue", "dequeue", "dispatch"}),
    "no-new": frozenset({"read", "ledger", "dequeue", "dispatch"}),
    "all": frozenset({"read", "ledger", "dequeue"}),
}


def allowed(L, action):
    level = (L.get("stop") or {}).get("level") if L.get("stop") is not None else None
    return action in STOP_ACTIONS[level]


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


def owed(op):
    """The follow-ups of a merged operation not yet dispatched-and-validated or delivered."""
    fs = op.get("followups") or {}
    return [wf for wf in FOLLOWUPS
            if not ((fs.get(wf) or {}).get("state") in ("dispatched", "delivered") and (fs.get(wf) or {}).get("validated"))]


def assessment_problems(op):
    """An assessment is bound to the operation's id and state, with who, when, an outcome and its
    evidence hash. On an operation with a merge commit it must also hand off, explicitly, exactly the
    follow-ups still owed (`handoff`): publication duties are never dropped silently."""
    a = op.get("assessment")
    if a is None:
        return ["no assessment"]
    base = {"operation", "state", "outcome", "by", "at", "evidence_sha256"}
    if type(a) is not dict or set(a) not in (base, base | {"handoff"}):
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
    if op.get("merge_commit"):
        if a["outcome"] == "no-effect":
            p.append("a merged operation cannot be assessed as having had no effect")
        terminal = op["state"] not in ("merged", "following") or a["outcome"] == "merged-accepted"
        if terminal and a.get("handoff") != owed(op):
            p.append("closing a merged operation must hand off exactly the follow-ups still owed "
                     f"({', '.join(owed(op)) or 'none'}): its publication is never dropped")
        if not terminal and "handoff" in a:
            p.append("an incident-recorded assessment of a merged operation keeps it held; it hands nothing off")
    elif "handoff" in a:
        p.append("only a merged operation has follow-ups to hand off")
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


# ---------------------------------------------------------------- effective protection of main

def _ref_matches(ref, default, patterns):
    for pat in patterns or []:
        if pat == "~ALL" or (pat == "~DEFAULT_BRANCH" and ref == f"refs/heads/{default}") or fnmatch.fnmatchcase(ref, pat):
            return True
    return False


def ruleset_applies(rs, repo, ref):
    """True, False, or None (unknown: a condition this reader does not understand), for `ref`."""
    if rs.get("enforcement") != "active":
        return False
    if rs.get("target") != "branch":
        return False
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


MQ_KEYS = ("merge_method", "min_entries_to_merge", "max_entries_to_merge", "max_entries_to_build")
SAFETY_TYPES = ("merge_queue", "required_status_checks")


def _normalized(rtype, params):
    """The safety-relevant parameters of one rule, or None if any is missing."""
    if type(params) is not dict:
        return None
    if rtype == "merge_queue":
        if any(k not in params for k in MQ_KEYS):
            return None
        return tuple((k, params[k]) for k in MQ_KEYS)
    checks = params.get("required_status_checks")
    if type(checks) is not list or any(type(c) is not dict or "context" not in c or "integration_id" not in c
                                       for c in checks):
        return None
    return tuple(sorted((c["context"], c["integration_id"]) for c in checks))


def protection_problems(view, repository_id, base_ref):
    """The merge queue and a trusted `check` must protect `main`, the pull request's actual base, in the
    repository the snapshot names, from complete listings. Both arguments are required: the view is
    bound to the snapshot's repository id and base ref. A default branch other than main is refused.

    view = {"repository": {"id", "name", "default_branch"}, "rulesets": [full ruleset objects, the
    repository's and the inherited ones], "rulesets_complete": bool, "effective_rules": [{"type",
    "ruleset_id", "parameters"}] for refs/heads/main, "effective_complete": bool}."""
    if not view or not view.get("repository"):
        return ["the repository and its default branch could not be read"]
    repo = view["repository"]
    p = []
    if repo.get("id") != repository_id:
        p.append(f"the protection view is of repository {repo.get('id')}, not the snapshot's {repository_id}")
    if base_ref != TARGET:
        p.append(f"the pull request's base is {base_ref!r}: this writer is main-only")
    if repo.get("default_branch") != TARGET:
        p.append(f"the default branch is {repo.get('default_branch')!r}, not main: refused (this writer is main-only)")
    if view.get("rulesets_complete") is not True:
        p.append("the rulesets were not listed completely (every page, inherited ones included)")
    if view.get("effective_complete") is not True:
        p.append("the effective rules of main were not listed completely")
    ref = f"refs/heads/{TARGET}"
    applying = []
    for rs in view.get("rulesets") or []:
        a = ruleset_applies(rs, repo, ref)
        if a is None:
            p.append(f"ruleset {rs.get('id')} has a condition this reader does not understand")
        elif a:
            applying.append(rs)
    if not applying:
        return p + ["no active branch ruleset applies to main"]
    if any(rs.get("bypass_actors") for rs in applying):
        p.append("a ruleset protecting main has bypass actors")
    rules = [(rs["id"], r) for rs in applying for r in rs.get("rules", [])]
    mq = [r for _, r in rules if r.get("type") == "merge_queue"]
    if not mq:
        p.append("no merge queue is required on main: no base guarantee, no send")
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
    # the cross-check: the two views must agree on every safety-relevant parameter, rule by rule
    full, eff = {}, {}
    for rid, r in rules:
        if r.get("type") in SAFETY_TYPES:
            full.setdefault((rid, r["type"]), []).append(_normalized(r["type"], r.get("parameters")))
    for r in view.get("effective_rules") or []:
        if r.get("type") in SAFETY_TYPES:
            eff.setdefault((r.get("ruleset_id"), r["type"]), []).append(_normalized(r["type"], r.get("parameters")))
    if any(None in v for v in list(full.values()) + list(eff.values())):
        p.append("a safety-relevant rule parameter is missing from one of the views: held")
    for key in sorted(set(full) | set(eff), key=str):
        if sorted(map(str, full.get(key, []))) != sorted(map(str, eff.get(key, []))):
            p.append(f"the effective rules of main disagree with the full ruleset view ({key[1]} of ruleset "
                     f"{key[0]}): parameters or check source differ, or a rule is missing")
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
    prot = protection_problems(view, snap["repository"]["id"], snap["pr"]["base_ref"])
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


# ---------------------------------------------------------------- the canary route

CANARY_TUPLE = ("repository_id", "pr", "generation", "head", "base", "path", "blob")


def parse_canary(data, enable):
    """(decision, problems). automerge/canary.json on main: the one fixed tuple, its deadline, the
    SHA-256 of the maintainer's capture, and the authorization it belongs to (allowance one)."""
    try:
        c = loads_strict(data) if isinstance(data, (bytes, str)) else data
    except (ValueError, UnicodeDecodeError) as x:
        return None, [f"canary.json is not strict JSON ({x})"]
    keys = {"schema", "authorization", "deadline", "capture_sha256"} | set(CANARY_TUPLE)
    if type(c) is not dict or set(c) != keys:
        return None, ["canary.json must have exactly " + ", ".join(sorted(keys))]
    p = []
    if c["schema"] != CANARY_SCHEMA:
        p.append("canary.json has another schema")
    if c["authorization"] != enable["authorization"]:
        p.append("the canary belongs to another authorization")
    if enable["allowance"] != 1:
        p.append("a canary is allowed exactly one charge (allowance 1)")
    if model.instant(c["deadline"]) is None:
        p.append("the canary needs a deadline")
    if not (type(c["capture_sha256"]) is str and HEX64.fullmatch(c["capture_sha256"])):
        p.append("the canary must bind its capture by SHA-256")
    if type(c["repository_id"]) is not int or type(c["pr"]) is not int:
        p.append("the canary's repository id and pull request are numbers")
    if any(not (type(c[k]) is str and c[k]) for k in ("generation", "head", "base", "path", "blob")):
        p.append("the canary's generation, head, base, path and blob are required")
    return (c if not p else None), p


def canary_problems(cap, c, snap):
    """The maintainer-captured-canary evidence, from its bytes: never through the artifact interface."""
    p = []
    if type(cap) is not dict or cap.get("type") != CANARY_EVIDENCE:
        return [f"the capture is not of type {CANARY_EVIDENCE}"]
    if any(cap.get(k) != c[k] for k in CANARY_TUPLE):
        p.append("the capture names another tuple than canary.json")
    if not (type(cap.get("by")) is str and cap["by"]) or model.instant(cap.get("captured_at")) is None:
        p.append("the capture needs who and when")
    f = (snap["pr"]["files"] or [{}])[0]
    got = {"repository_id": snap["repository"]["id"], "pr": snap["pr"]["number"], "generation": snap["pr"]["generation"],
           "head": snap["pr"]["head_sha"], "base": snap["main"]["sha"], "path": f.get("filename"), "blob": f.get("sha")}
    bad = sorted(k for k in CANARY_TUPLE if got[k] != c[k])
    if bad:
        p.append(f"the captured snapshot does not match the canary tuple ({', '.join(bad)})")
    ev = snap.get("evidence") or {}
    if ev.get("producer") != CANARY_EVIDENCE or ev.get("synthetic") is not False:
        p.append(f"the captured evidence must be marked producer {CANARY_EVIDENCE}, not synthetic")
    v = cap.get("verifier")
    want = {"result": "ACCEPTED", "path": c["path"], "blob": c["blob"], "head": c["head"], "base": c["base"],
            "run_id": ev.get("run_id"), "run_attempt": ev.get("run_attempt")}
    if type(v) is not dict or set(v) != set(want) or any(v[k] != x for k, x in want.items()):
        p.append("the captured verifier result is not ACCEPTED for exactly this tuple and run")
    return p


def assess_canary(gw, c, c_bytes, enable, enable_bytes, now):
    """(identity, decision, problems) for the canary: the capture's bytes, the model on the captured
    snapshot (no loosening: the only activation reason allowed is the capture's own producer), and
    FRESH reads of main, the pull request, its holds and the protection."""
    pr = c["pr"]
    problems = []
    if model.instant(now) > model.instant(c["deadline"]):
        problems.append("the canary's deadline has passed")
    cap_bytes = gw.canary_capture(pr)
    if cap_bytes is None or sha256(cap_bytes) != c["capture_sha256"]:
        return None, None, problems + ["the maintainer's capture is missing or is not the bytes canary.json binds"]
    try:
        cap = loads_strict(cap_bytes)
    except (ValueError, UnicodeDecodeError):
        return None, None, problems + ["the maintainer's capture is not strict JSON"]
    snap = cap.get("snapshot") if type(cap) is dict else None
    if type(snap) is not dict:
        return None, None, problems + ["the capture holds no snapshot"]
    snap = json.loads(json.dumps(snap))
    if model.schema_errors(snap):
        return None, None, problems + ["the captured snapshot fails its schema"]
    problems += canary_problems(cap, c, snap)
    if model.instant(cap.get("captured_at")) is not None and model.instant(cap["captured_at"]) > model.instant(now):
        problems.append("the capture is dated after now")
    view = gw.protection()
    prot = protection_problems(view, c["repository_id"], snap["pr"]["base_ref"])
    problems += prot
    wf = gw.trusted_workflow(c["base"])
    if wf is None or blob_id(wf) != snap["main"]["workflow_blob"]:
        problems.append("the trusted check.yml at the fixed base could not be read, or is not the captured blob")
        wf = b""
    snap["system"] = {"enabled": enable["enabled"] is True, "kill_switch": False, "server_gate": not prot,
                      "issue_mapping": snap["system"].get("issue_mapping"),
                      "health": {"state": "ok", "last_refresh": "succeeded"}}
    d = model.decide(snap)
    only = [f"the evidence is {CANARY_EVIDENCE}, not from the trusted evidence producer"]
    if d["decision"] != "eligible" or d["activation_reasons"] != only:
        problems.append(f"the captured decision is {d['decision']}: "
                        + "; ".join((d["case_reasons"] + [r for r in d["activation_reasons"] if r not in only])[:6]))
    problems += jobs_problems(snap["evidence"].get("jobs", {}), snap["evidence"].get("run_attempt"),
                              expected_jobs(wf, "pull_request"))
    # fresh observations: the fixed base is main's tip, the lifecycle and head are unchanged, no hold
    if gw.main_tip() != c["base"]:
        problems.append("main is not the canary's fixed base")
    fr = gw.pr_fresh(pr)
    if fr is None:
        problems.append("the pull request could not be read fresh")
    else:
        if fr.get("head_sha") != c["head"] or fr.get("generation") != c["generation"]:
            problems.append("the pull request's head or lifecycle generation changed")
        if fr.get("state") != "open" or fr.get("draft") is not False or fr.get("base_ref") != TARGET:
            problems.append("the pull request is not an open, non-draft pull request into main")
        if fr.get("holds"):
            problems.append("a project hold applies: " + ", ".join(map(str, fr["holds"])))
    ident = {"route": "canary", **{k: c[k] for k in CANARY_TUPLE}, "kind": d["tuple"].get("kind"),
             "step": d["tuple"].get("step"), "deadline": c["deadline"], "canary_sha256": sha256(c_bytes),
             "capture_sha256": c["capture_sha256"], "authorization": enable["authorization"],
             "enable_sha256": sha256(enable_bytes), "protection_sha256": sha256(canonical(view).encode()) if view else None}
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
    if not watch_late_effects(R, version, L) or not watch_handoffs(R, L):
        return R.log
    if not allowed(L, "reserve"):
        R.say("no-send", reason=f"the stop latch is set ({L['stop']['level']}): no reservation")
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

    # -- the route: only a main-controlled canary.json selects the canary
    try:
        c_bytes = gw.canary_decision(main)
    except Incomplete as e:
        R.say("no-send", reason=f"whether a canary is decided could not be read ({e})")
        return R.log
    canary = None
    if c_bytes is not None:
        canary, cp = parse_canary(c_bytes, enable)
        if cp:
            R.say("no-send", reason="canary.json is invalid: " + "; ".join(cp))
            return R.log

    def judge(pr):
        if canary is not None:
            return assess_canary(gw, canary, c_bytes, enable, enable_bytes, now)
        return assess(gw, pr, enable, enable_bytes)

    # -- one candidate; never a pull request already sent under this authorization
    sent_here = {o["pr"] for o in L["operations"] if o["authorization"] == auth and o["state"] in SENT_STATES}
    try:
        pulls = [canary["pr"]] if canary is not None else candidates if candidates is not None else gw.open_pulls()
    except Incomplete as e:
        R.say("no-send", reason=f"the open pull requests could not be listed completely ({e})")
        return R.log
    chosen = None
    for pr in pulls:
        if pr in sent_here:
            R.say("skip", pr=pr, reasons=["already sent once under this authorization: never resent automatically"])
            continue
        try:
            ident, d, problems = judge(pr)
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
        ident2, d2, problems2 = judge(pr)
        why += problems2
        if ident2 is not None:
            diff = sorted(k for k in ident if ident[k] != ident2.get(k))
            if diff:
                why.append(f"the reservation's identity changed ({', '.join(diff)}): a new decision is needed")
        main2 = gw.main_tip()
        if main2 != ident["base"]:
            why.append("main moved since the evidence was bound")
        if (gw.canary_decision(main2) or b"") != (c_bytes or b""):
            why.append("the canary decision changed")
        eb2 = gw.file_at(main2, ENABLE_PATH)
        if sha256(eb2) != ident["enable_sha256"]:
            why.append("the enable decision changed")
        _, L_now = store.read()
        if L_now is None or not allowed(L_now, "enqueue"):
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
    if op["state"] in OWNER_STATES + ("incident", "unresolved", "merged", "following") and op.get("assessment") is not None:
        if not op.get("merge_commit"):
            try:
                st = gw.pr_state(op["pr"])
            except Incomplete as e:
                R.say("stop", pr=op["pr"], reason=f"the pull request could not be read before the assessment ({e})")
                return
            if st["merged"]:
                op["merge_commit"], op["merged_at"] = st["merge_commit"], st.get("merged_at")
        ap = assessment_problems(op)
        if ap:
            R.say("stop", pr=op["pr"], reason="the assessment is not valid: " + "; ".join(ap))
            return
        a = op.pop("assessment")
        if op["state"] in ("merged", "following") and a["outcome"] == "incident-recorded":
            # consumed into a HELD state: the follow-ups and their duties stay on the operation
            set_state(op, "incident", now, assessment=a, reasons=["recorded by a manual assessment; publication still owed"])
            R.save(version, L, "the assessment (incident)")
            R.say("incident", pr=op["pr"], reasons=["recorded by a manual assessment"])
            return
        op["assessment"] = a
        op["assessed_from"] = op["state"]
        set_state(op, "assessed", now, assessment=a)
        R.save(version, L, "the assessment")
        R.say("assessed", pr=op["pr"], outcome=a["outcome"], handoff=a.get("handoff"))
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
            op["merge_commit"] = st["merge_commit"]      # observed either way: its publication is owed
            op["merged_at"] = st.get("merged_at")
            if receipt["problems"]:
                set_state(op, "incident", now, reasons=receipt["problems"])
                R.say("incident", pr=op["pr"], reasons=receipt["problems"])
            else:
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
            why = []
            if L["stop"] is not None:
                why.append(f"the stop latch is set ({L['stop']['level']})")
            if not current_enable_ok(gw, op):
                why.append("the enable decision no longer names this authorization")
            if op["identity"].get("route") == "canary":
                why += canary_still_valid(gw, op, now)
            if why:
                dequeue(R, version, L, op, why)
            else:
                R.say("waiting", pr=op["pr"], reason="in the merge queue")
            return
        if op["state"] == "enqueued" and (op.get("dequeue") or {}).get("state") == "done":
            set_state(op, "dequeued", now, reasons=["removed by this writer's confirmed dequeue"])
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


def canary_still_valid(gw, op, now):
    """While a canary is queued: the same fixed tuple, before its deadline, on its fixed base, with
    the same lifecycle and no project hold. Any difference is a reason to dequeue it."""
    why = []
    ident = op["identity"]
    try:
        main = gw.main_tip()
        enable_bytes = gw.file_at(main, ENABLE_PATH)
        enable, ep = parse_enable(enable_bytes)
        c_bytes = gw.canary_decision(main)
    except Incomplete as e:
        return [f"the canary could not be re-read while queued ({e})"]
    if ep or c_bytes is None:
        return ["the enable or canary decision is gone or invalid"]
    c, cp = parse_canary(c_bytes, enable)
    if cp:
        return ["canary.json is invalid: " + "; ".join(cp)]
    try:
        ident2, _, problems = assess_canary(gw, c, c_bytes, enable, enable_bytes, now)
    except Incomplete as e:
        return [f"the canary could not be re-assessed while queued ({e})"]
    why += problems
    if ident2 is not None:
        diff = sorted(k for k in ident if ident[k] != ident2.get(k))
        if diff:
            why.append(f"the canary's identity changed while queued ({', '.join(diff)})")
    return why


def dequeue(R, version, L, op, why):
    """Cleanup: remove this writer's own entry (allowed at every stop level). Durable intent first; a
    lost outcome is never retried."""
    if not allowed(L, "dequeue"):
        R.say("stop", reason="dequeue is not allowed at this stop level")
        return
    dq = op.get("dequeue")
    if dq is not None:
        if dq["state"] == "pending":
            manual(R, op, "a dequeue was intended and its outcome is unknown")
        else:
            R.say("waiting", pr=op["pr"], reason=f"dequeue {dq['state']}; the entry is still listed")
        return
    op["dequeue"] = {"state": "pending", "at": R.now, "nonce": uuid.uuid4().hex, "reasons": why}
    version = R.save(version, L, "the dequeue intent")
    if version is None:
        return
    try:
        R.gw.dequeue(op["pr"])
        op["dequeue"]["state"] = "done"
        R.say("dequeued-on-stop", pr=op["pr"], reasons=why)
    except Refused as e:
        op["dequeue"]["state"] = "refused"
        R.say("stop", reason=f"could not dequeue #{op['pr']} ({e})")
    except Uncertain as e:
        op["dequeue"]["state"] = "pending"
        R.say("stop", reason=f"dequeue of #{op['pr']} uncertain ({e}); manual assessment")
        return
    R.save(version, L, "the dequeue outcome")


WORKFLOW_FILE = {wf: f".github/workflows/{wf}.yml" for wf in FOLLOWUPS}
# Automatic triggers, from each workflow file's `on:` block (workflow_dispatch excluded).
AUTOMATIC_EVENTS = {"verify-main": ("push", "schedule"),
                    "status": ("schedule", "push", "issues", "pull_request_target", "release", "workflow_run"),
                    "triage": ("pull_request_target",)}
RECEIPT_KEYS = {"intent", "run_id", "by", "at", "evidence_sha256"}


def followup_inputs(op, wf):
    return {"pr": str(op["pr"]), "event": "merged"} if wf == "triage" else {}


def run_problems(gw, op, wf, run, dispatched):
    """Is `run` the follow-up owed for this merge? Bound to the repository, the workflow file and its
    version at the merge commit, the event, the head and (for a dispatch) the exact inputs."""
    if type(run) is not dict:
        return ["the run could not be read"]
    p = []
    mc = op["merge_commit"]
    if run.get("repository_id") != op["identity"]["repository_id"]:
        p.append("another repository")
    if run.get("workflow_path") != WORKFLOW_FILE[wf]:
        p.append("another workflow")
    try:
        wfb = gw.file_at(mc, WORKFLOW_FILE[wf])
    except Incomplete:
        wfb = None
    if wfb is None or run.get("workflow_blob") != blob_id(wfb):
        p.append("another version of the workflow than the merge commit's")
    if dispatched:
        if run.get("event") != "workflow_dispatch":
            p.append("not a workflow_dispatch run")
        if run.get("inputs") != followup_inputs(op, wf):
            p.append("other inputs than the intent's")
        if run.get("head_sha") != mc:
            p.append("another head than the merge commit")
    else:
        if run.get("event") not in AUTOMATIC_EVENTS[wf]:
            p.append("not an automatic run of this follow-up")
        if wf == "triage":
            merged_at = model.instant(op.get("merged_at"))
            if op["pr"] not in (run.get("pull_requests") or []) or merged_at is None \
                    or model.instant(run.get("created_at")) is None or model.instant(run["created_at"]) < merged_at:
                p.append("not a run for this pull request's merge")
        elif wf == "verify-main" and run.get("head_sha") != mc:
            p.append("another head than the merge commit")
    if wf == "status":
        rec = gw.record_at(mc)
        if rec is None or model.instant(run.get("created_at")) is None or model.instant(run["created_at"]) < model.instant(rec):
            p.append("status did not start after the verification record of this merge")
    return p


def followups(R, version, L, op):
    """verify-main, then status only once the verification record of the merge exists, then triage.
    For each: work already delivered automatically is recorded; a run in progress is awaited; only
    unfulfilled work gets a durable pending intent and then one dispatch. The run id the dispatch
    returns is kept and that run validated. A lost response is NEVER matched by workflow, time and head:
    the intent holds for a manual receipt bound to it, and is never dispatched again."""
    gw, now = R.gw, R.now
    op.setdefault("followups", {})
    for wf in FOLLOWUPS:
        f = op["followups"].get(wf)
        if f is not None and f["state"] in ("dispatched", "delivered") and f.get("validated"):
            continue
        if f is not None and f["state"] == "dispatched":
            run = gw.workflow_run(f["run_id"])
            if run is None:
                R.say("waiting", pr=op["pr"], reason=f"the {wf} run {f['run_id']} is not readable yet")
                return
            rp = run_problems(gw, op, wf, run, dispatched=True)
            if rp:
                manual(R, op, f"the {wf} run {f['run_id']} returned by the dispatch is not the intended one ({'; '.join(rp)})")
                return
            f["validated"] = True
            version = R.save(version, L, f"the validated {wf} run")
            if version is None:
                return
            continue
        if f is not None and f["state"] == "pending":
            rc = f.get("receipt")
            if rc is None:
                manual(R, op, f"the {wf} dispatch's response was lost: a manual receipt bound to intent "
                              f"{f['nonce'][:8]} is needed; it is never dispatched again")
                return
            bad = []
            if type(rc) is not dict or set(rc) != RECEIPT_KEYS:
                bad.append("the receipt has the wrong fields")
            else:
                if rc["intent"] != f["nonce"]:
                    bad.append("the receipt names another intent")
                if not (type(rc["by"]) is str and rc["by"]) or model.instant(rc["at"]) is None:
                    bad.append("the receipt needs who and when")
                if not (type(rc["evidence_sha256"]) is str and HEX64.fullmatch(rc["evidence_sha256"])):
                    bad.append("the receipt must bind its evidence by SHA-256")
                if not bad:
                    bad += run_problems(gw, op, wf, gw.workflow_run(rc["run_id"]), dispatched=True)
            if bad:
                manual(R, op, f"the manual receipt for the {wf} intent is not valid ({'; '.join(bad)})")
                return
            f.update(state="dispatched", run_id=rc["run_id"], validated=True, resolved="manual receipt")
            version = R.save(version, L, f"the {wf} intent resolved by its receipt")
            if version is None:
                return
            continue
        if f is not None:
            manual(R, op, f"the {wf} dispatch is {f['state']}")
            return
        if wf == "status" and gw.record_at(op["merge_commit"]) is None:
            R.say("waiting", pr=op["pr"], reason="status waits until the verification record of the merge exists")
            return
        # -- automatic delivery first
        runs = gw.workflow_runs(wf, op["merge_commit"])
        if runs is None:
            R.say("stop", reason=f"the {wf} runs could not be listed completely; nothing dispatched")
            return
        mine = [r for r in runs if not run_problems(gw, op, wf, r, dispatched=False)]
        done = [r for r in mine if r.get("status") == "completed" and r.get("conclusion") == "success"]
        if done:
            op["followups"][wf] = {"state": "delivered", "run_id": done[0]["id"], "validated": True, "at": now}
            version = R.save(version, L, f"the delivered {wf} run")
            if version is None:
                return
            R.say("delivered", workflow=wf, pr=op["pr"], run=done[0]["id"])
            continue
        if any(r.get("status") != "completed" for r in mine):
            R.say("waiting", pr=op["pr"], reason=f"an automatic {wf} run is in progress")
            return
        if mine:
            manual(R, op, f"the automatic {wf} run did not succeed; it is not dispatched again automatically")
            return
        if not allowed(L, "dispatch"):
            R.say("stop", reason=f"the stop latch ({L['stop']['level']}) holds owed publication; it stays owed")
            return
        inputs = followup_inputs(op, wf)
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
            R.say("stop", reason=f"the {wf} dispatch is uncertain ({e}); its intent stays pending for a manual receipt")
            return
        R.save(version, L, f"the {wf} dispatch")      # if lost: pending, held for a manual receipt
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
    if op["identity"].get("route") == "canary":
        ident = op["identity"]
        if (c["parents"] or [None])[0] != ident["base"]:
            p.append("the merge's first parent is not the canary's fixed base: not a canary receipt")
        at = model.instant(st.get("merged_at"))
        if at is None or at > model.instant(ident["deadline"]):
            p.append("the canary merged after its deadline, or its merge time is unknown: not a canary receipt")
        fr = gw.pr_fresh(op["pr"])
        if fr is None:
            p.append("the merged canary could not be read fresh")
        elif fr.get("generation") != ident["generation"] or fr.get("holds"):
            p.append("the merged canary shows another lifecycle or a project hold: not a canary receipt")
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


def watch_handoffs(R, L):
    """A merged operation closed by an assessment handed its publication off; every later send waits
    until reads confirm that publication for its exact merge commit."""
    for op in L["operations"]:
        if op["state"] == "assessed" and op.get("merge_commit"):
            c = R.gw.followup_receipts(op["merge_commit"], op["pr"])
            if not all(c.get(k) == "succeeded" for k in ("verify", "record", "status", "triage")):
                R.say("no-send", reason=f"the publication handed off for #{op['pr']} is not yet confirmed by reads")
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
        """main's tip; a default branch other than main is refused, never followed."""
        d = self.get("")["default_branch"]
        if d != TARGET:
            raise Incomplete(f"the default branch is {d!r}, not main: this writer is main-only")
        return self.get(f"/commits/{TARGET}")["sha"]

    def file_at(self, sha, path):
        return base64.b64decode(self.get(f"/contents/{path}?ref={sha}")["content"])

    def trusted_workflow(self, sha):
        return self.file_at(sha, CHECK_PATH)

    def protection(self):
        r = self.get("")
        listed = self.pages("/rulesets?includes_parents=true", lambda x: x["id"])
        full = [self.get(f"/rulesets/{x['id']}") for x in listed]
        eff = self.pages(f"/rules/branches/{TARGET}", lambda x: (x.get("ruleset_id"), x.get("type")))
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

    # Not read by this adapter yet; each answer holds the writer.
    def canary_decision(self, sha):
        raise Incomplete("the canary decision is not read by this adapter")

    def canary_capture(self, pr):
        return None

    def pr_fresh(self, pr):
        return None

    def workflow_run(self, run_id):
        return None

    def workflow_runs(self, wf, sha):
        return None

    def record_at(self, sha):
        return None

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

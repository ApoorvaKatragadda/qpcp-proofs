#!/usr/bin/env python3
"""Agent-reviewed statement pilot: registry, review records, eligibility and display class.

    agent_review.py registry [<registry.json>]           validate the registry (default: main's file)
    agent_review.py record <record.json> <registry.json> validate one review record against a registry

NOTHING HERE ENABLES ANYTHING. Admission of contributed statements stays off until the maintainer
posts the dated enabling comment the #160 amendment requires (its section 10) and the pilot
amendment drafted for 18 December 2026 is posted. This module only reads files: it calls no API,
holds no credential and never merges. scripts/build_status.py uses `review_of` to decide how a
contributed statement is labelled; a missing, invalid, stale, suspended or disputed record is never
shown as reviewed.

Registry (admissions/agent-review/registry.json, maintainer-managed, shipped empty). Listing is the
maintainer's registration decision, never self-enrolment. Every declaration in it is what the account
declared, recorded as declared: it is UNVERIFIED. The registry records:
  reviewers: numeric GitHub id, current login, stable declared operator, agent and model declaration,
             effective instant, state active or revoked (with the revocation instant), and whether the
             declared operator is the maintainer (such a reviewer is labelled internal);
  proposers: the same declaration for proposers (id, login, operator, declared instant, maintainer);
  sharedControl: groups of operators known to share control (a known conflict).
Rules (`eligibility`): a proposer with no declaration, or with conflicting declarations, HOLDS the
proposal; a reviewer who is not listed, not yet effective, revoked or has conflicting entries is not
eligible; the same account, the same declared operator or a known shared control DISQUALIFIES the
approval; a proposal whose declared operator is the maintainer needs a reviewer whose declared operator
is not the maintainer. One eligible approval suffices; the maintainer still merges by hand.

Review record (one per decision, schema qpcp-agent-review-record/1; `record_problems`). It binds the
pull request, head, statement blob, base, toolchain, Mathlib and checker versions, the full trusted
kernel rendering (text and SHA-256), the PLAIN and PROGRAM lines, the witness verdict and its hashes,
the search scope and result, the source provenance, the registry version (the Git blob of the
registry on main) and policy version, and the reviewer, review id and state. A bare approval, an
empty or placeholder heading, a wrong hash or an ineligible reviewer fails.
"""

import hashlib
import json
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = "admissions/agent-review/registry.json"
RECORD_DIR = "admissions/agent-review"
REGISTRY_SCHEMA = "qpcp-agent-review-registry/1"
RECORD_SCHEMA = "qpcp-agent-review-record/1"
PILOT_PROGRAM = "gap"
LABEL = "Agent-reviewed statement; operator separation declared, unverified; no specialist review."
INTERNAL_NOTE = "The reviewer's declared operator is the maintainer (an internal review)."
NOT_REVIEWED = {
    "missing": "No agent-review record; not shown as reviewed.",
    "invalid": "Agent-review record does not pass its checks; not shown as reviewed.",
    "stale": "Agent-review record no longer matches the statement or the registry on main; not shown as reviewed.",
    "suspended": "Agent-review record suspended; not shown as reviewed.",
    "disputed": "Statement disputed; not shown as reviewed.",
    "superseded": "Agent-review record superseded; not shown as reviewed.",
}
RECORD_STATES = ("valid", "suspended", "disputed", "superseded")
RELATIONS = ("full claim", "part", "special case", "core", "consequence", "conditional statement")
SEARCH_RESULTS = ("no match located", "match located", "unknown")
PLACEHOLDER = re.compile(r"^(?:|-+|\.+|n/?a|tbd|todo|none|null|placeholder|xxx+|\?+|see above|same|ok|yes|no)$", re.I)
MIN_TEXT = 20
SHA1 = re.compile(r"[0-9a-f]{40}")
SHA256 = re.compile(r"[0-9a-f]{64}")
INSTANT = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")


def blob_id(data):
    """Git's blob id of these bytes."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def instant(v):
    return datetime.strptime(v, "%Y-%m-%dT%H:%M:%SZ") if isinstance(v, str) and INSTANT.fullmatch(v) else None


def gh_id(v):
    return isinstance(v, int) and not isinstance(v, bool) and v > 0


def text(v, minimum=1):
    """A real piece of text: a string, not a placeholder, at least `minimum` characters once trimmed."""
    return isinstance(v, str) and not PLACEHOLDER.fullmatch(v.strip()) and len(v.strip()) >= minimum


# ------------------------------------------------------------------ registry

def registry_problems(reg):
    out = []
    if not isinstance(reg, dict) or reg.get("schema") != REGISTRY_SCHEMA:
        return [f"the registry is not {REGISTRY_SCHEMA}"]
    if set(reg) != {"schema", "note", "reviewers", "proposers", "sharedControl"}:
        out.append(f"unexpected registry keys: {sorted(set(reg) ^ {'schema', 'note', 'reviewers', 'proposers', 'sharedControl'})}")
    if not text(reg.get("note"), MIN_TEXT) or "unverified" not in reg.get("note", ""):
        out.append("the registry note must say that declarations are unverified")
    for i, r in enumerate(reg.get("reviewers") if isinstance(reg.get("reviewers"), list) else [None]):
        keys = {"githubId", "login", "operator", "agent", "model", "effective", "state", "revoked", "maintainerOperated"}
        if not isinstance(r, dict) or set(r) != keys:
            out.append(f"reviewer {i}: needs exactly {sorted(keys)}")
            continue
        if not (gh_id(r["githubId"]) and text(r["login"]) and text(r["operator"]) and text(r["agent"])
                and text(r["model"]) and instant(r["effective"]) and isinstance(r["maintainerOperated"], bool)):
            out.append(f"reviewer {i}: a field is missing, empty or malformed")
        if r["state"] not in ("active", "revoked") or (r["state"] == "revoked") != bool(instant(r["revoked"])) \
                or (r["state"] == "active" and r["revoked"] is not None):
            out.append(f"reviewer {i}: state must be active (revoked null) or revoked (with its instant)")
    for i, p in enumerate(reg.get("proposers") if isinstance(reg.get("proposers"), list) else [None]):
        keys = {"githubId", "login", "operator", "declared", "maintainerOperated"}
        if not isinstance(p, dict) or set(p) != keys or not (gh_id(p["githubId"]) and text(p["login"]) and text(p["operator"])
                                                             and instant(p["declared"]) and isinstance(p["maintainerOperated"], bool)):
            out.append(f"proposer {i}: needs exactly {sorted(keys)}, none empty")
    for i, g in enumerate(reg.get("sharedControl") if isinstance(reg.get("sharedControl"), list) else [None]):
        if not (isinstance(g, dict) and set(g) == {"operators", "recorded", "note"} and isinstance(g["operators"], list)
                and len(g["operators"]) >= 2 and all(text(o) for o in g["operators"]) and instant(g["recorded"])):
            out.append(f"sharedControl {i}: needs at least two operators, a recorded instant and a note")
    return out


def _entries(entries, gid):
    return [e for e in entries if e.get("githubId") == gid]


def eligibility(reg, proposer_id, reviewer_id, at):
    """("eligible", note) | ("hold", why) | ("disqualified", why) | ("not eligible", why) for one approval."""
    when = instant(at)
    if when is None:
        return "not eligible", "the review has no valid instant"
    props = _entries(reg["proposers"], proposer_id)
    if not props:
        return "hold", "the proposer has no operator declaration"
    if len({(p["operator"], p["maintainerOperated"]) for p in props}) > 1:
        return "hold", "the proposer's declarations conflict"
    prop = props[0]
    revs = _entries(reg["reviewers"], reviewer_id)
    if not revs:
        return "not eligible", "the reviewer is not listed in the registry"
    if len({(r["operator"], r["maintainerOperated"], r["state"]) for r in revs}) > 1:
        return "not eligible", "the reviewer's entries conflict"
    rev = revs[0]
    if instant(rev["effective"]) > when:
        return "not eligible", "the reviewer was not yet effective when the review was submitted"
    if rev["state"] == "revoked" and instant(rev["revoked"]) <= when:
        return "not eligible", "the reviewer was revoked when the review was submitted"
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


# ------------------------------------------------------------------ review records

RECORD_KEYS = {"schema", "id", "policyVersion", "registryVersion", "attempt", "pr", "head", "base", "statement",
               "toolchain", "mathlib", "checker", "rendering", "witness", "search", "source", "intendedUse",
               "conflicts", "proposer", "reviewer", "review", "reasons", "state", "decided"}


def record_problems(rec, reg, registry_blob):
    """Everything wrong with a record, judged against the registry on main (its parsed content and its
    Git blob id). An empty list means the record is well formed, bound and its reviewer eligible."""
    if not isinstance(rec, dict) or rec.get("schema") != RECORD_SCHEMA:
        return [f"not a {RECORD_SCHEMA} record"]
    if set(rec) != RECORD_KEYS:
        return [f"record keys differ: missing {sorted(RECORD_KEYS - set(rec))}, extra {sorted(set(rec) - RECORD_KEYS)}"]
    out = []
    need = lambda ok, why: ok or out.append(why)
    need(text(rec["id"]) and text(rec["policyVersion"]), "record id and policy version are required")
    need(rec["registryVersion"] == registry_blob, "the record is not bound to the registry on main (registry version)")
    need(isinstance(rec["attempt"], str) and re.fullmatch(r"A\d{1,6}", rec["attempt"]), "attempt id A<n> is required")
    need(gh_id(rec["pr"]), "pull request number is required")
    need(all(isinstance(rec[k], str) and SHA1.fullmatch(rec[k]) for k in ("head", "base")), "head and base must be full commit ids")
    st = rec["statement"] if isinstance(rec["statement"], dict) else {}
    need(set(st) == {"id", "path", "blob", "program", "plain"}, "statement needs id, path, blob, program and plain")
    sid = st.get("id", "")
    need(isinstance(sid, str) and re.fullmatch(r"L\d{1,9}", sid) and st.get("path") == f"QPCP/Lemmas/{sid}.lean",
         "statement id and path must be L<N> and QPCP/Lemmas/L<N>.lean")
    need(isinstance(st.get("blob"), str) and SHA1.fullmatch(st.get("blob", "")), "statement blob must be a full blob id")
    need(st.get("program") == PILOT_PROGRAM, f"the pilot admits only program `{PILOT_PROGRAM}`")
    need(text(st.get("plain"), MIN_TEXT), "the PLAIN line, copied, is required")
    need(text(rec["toolchain"]) and text(rec["mathlib"]), "toolchain and Mathlib versions are required")
    ck = rec["checker"] if isinstance(rec["checker"], dict) else {}
    need(set(ck) == {"scripts", "run", "attempt"} and isinstance(ck.get("scripts"), str) and SHA1.fullmatch(ck.get("scripts", ""))
         and gh_id(ck.get("run")) and gh_id(ck.get("attempt")), "checker version (scripts tree), check run and attempt are required")
    rd = rec["rendering"] if isinstance(rec["rendering"], dict) else {}
    need(set(rd) == {"text", "sha256"} and text(rd.get("text"), MIN_TEXT)
         and rd.get("sha256") == hashlib.sha256(rd.get("text", "").encode("utf-8")).hexdigest(),
         "the full trusted kernel rendering and its SHA-256 are required and must agree")
    w = rec["witness"] if isinstance(rec["witness"], dict) else {}
    need(set(w) == {"sha256", "blob", "verdict", "statementBlob", "resultSha256", "cases"}
         and w.get("verdict") == "ACCEPTED" and SHA256.fullmatch(str(w.get("sha256"))) and SHA1.fullmatch(str(w.get("blob")))
         and SHA256.fullmatch(str(w.get("resultSha256"))) and w.get("statementBlob") == st.get("blob"),
         "an accepted witness for this statement blob, with its hashes, is required")
    cases = w.get("cases") if isinstance(w.get("cases"), dict) else {}
    need(set(cases) == {"boundary", "substantive"} and all(text(v, MIN_TEXT) for v in cases.values()),
         "the witness's empty/zero/boundary behaviour and a substantive case must be described")
    se = rec["search"] if isinstance(rec["search"], dict) else {}
    need(set(se) == {"scope", "versions", "limits", "result", "artifactSha256"} and all(text(se.get(k), MIN_TEXT) for k in ("scope", "limits"))
         and text(se.get("versions")) and se.get("result") in SEARCH_RESULTS and SHA256.fullmatch(str(se.get("artifactSha256"))),
         "search scope, versions, limits, result and artifact hash are required")
    src = rec["source"] if isinstance(rec["source"], dict) else {}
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
    rv = rec["review"] if isinstance(rec["review"], dict) else {}
    need(set(rv) == {"id", "state", "submitted", "bodySha256", "evidenceSha256"} and gh_id(rv.get("id"))
         and rv.get("state") == "APPROVED" and instant(rv.get("submitted")) and SHA256.fullmatch(str(rv.get("bodySha256")))
         and SHA256.fullmatch(str(rv.get("evidenceSha256"))),
         "the GitHub review id, APPROVED state, instant and body/evidence digests are required")
    pp, rr = rec["proposer"], rec["reviewer"]
    need(isinstance(pp, dict) and isinstance(rr, dict) and set(pp) == set(rr) == {"githubId", "login"}
         and gh_id(pp.get("githubId")) and gh_id(rr.get("githubId")), "proposer and reviewer ids and logins are required")
    need(rec["state"] in RECORD_STATES, f"state must be one of {RECORD_STATES}")
    need(instant(rec["decided"]) is not None, "the decision instant is required")
    if out:
        return out
    verdict, why = eligibility(reg, pp["githubId"], rr["githubId"], rv["submitted"])
    if verdict != "eligible":
        out.append(f"approval {verdict}: {why}")
    return out


# ------------------------------------------------------------------ display class

def review_of(sid, record, reg, registry_blob, statement_blob, disputed=False):
    """A contributed statement's review standing, for the feed. Origin, review class and the proof
    verdict are separate fields: this gives only the review class, its label and its record.

    Founding and maintainer-admitted steps (S<N>) are never given this class. A label such as
    `human-reviewed` is never an input: it cannot create or upgrade a review class."""
    if not (isinstance(sid, str) and sid.startswith("L")):
        return None
    base = {"reviewClass": "none", "reviewState": "missing", "reviewLabel": NOT_REVIEWED["missing"],
            "reviewRecord": None, "reviewInternal": False}
    if record is None:
        return base
    path = f"{RECORD_DIR}/{sid}.json"
    problems = registry_problems(reg) or record_problems(record, reg, registry_blob)
    if problems:
        return dict(base, reviewState="invalid", reviewLabel=NOT_REVIEWED["invalid"], reviewRecord=path)
    if record["statement"]["id"] != sid or record["statement"]["blob"] != statement_blob:
        return dict(base, reviewState="stale", reviewLabel=NOT_REVIEWED["stale"], reviewRecord=path)
    state = "disputed" if disputed else record["state"]
    if state != "valid":
        return dict(base, reviewState=state, reviewLabel=NOT_REVIEWED[state], reviewRecord=path)
    internal = eligibility(reg, record["proposer"]["githubId"], record["reviewer"]["githubId"],
                           record["review"]["submitted"])[1] == INTERNAL_NOTE
    return {"reviewClass": "agent-reviewed", "reviewState": "valid", "reviewLabel": LABEL, "reviewRecord": path,
            "reviewInternal": internal}


def load_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def main(argv):
    if len(argv) in (2, 3) and argv[1] == "registry":
        path = Path(argv[2]) if len(argv) == 3 else ROOT / REGISTRY
        problems = registry_problems(load_json(path))
    elif len(argv) == 4 and argv[1] == "record":
        reg_path = Path(argv[3])
        reg = load_json(reg_path)
        problems = registry_problems(reg) or record_problems(load_json(argv[2]), reg, blob_id(reg_path.read_bytes()))
    else:
        print(__doc__)
        return 2
    for p in problems:
        print(f"PROBLEM: {p}")
    print("VALID" if not problems else f"INVALID: {len(problems)} problem(s)")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))

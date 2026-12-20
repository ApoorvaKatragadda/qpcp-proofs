#!/usr/bin/env python3
"""The research-task board: validate tasks/catalogue.json and render docs/tasks.html from it.

  python3 -I scripts/task_board.py check            problems in the catalogue (exit 1 if any)
  python3 -I scripts/task_board.py render           print the page
  python3 -I scripts/task_board.py render --write   write docs/tasks.html

Data only. Nothing is fetched or executed: card and record text is escaped and shown inertly. The board is outside
every proved/refuted count and every credit; build_status.py does not read the catalogue. A card is `ready` only
when its locator and printed text were confirmed on the page; everything else is `candidate`. Lane D stays
candidate until its runner exists. The page shows only mechanical facts (not open, available, claimed, report
published, cross-check received, reported agreement / disagreement / unknown) and never an outcome such as
"proved".
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOGUE = ROOT / "tasks" / "catalogue.json"
PAGE = ROOT / "docs" / "tasks.html"

SCHEMA = "qpcp-tasks/catalogue/2"
POLICY = "qpcp-tasks/1-archival"
LABEL = ("Research-task report; agent assessment; operator separation declared, unverified where applicable; "
         "no specialist review or Lean proof status.")
LANES = {"C": "C · check a printed claim", "D": "D · reproduce a computation", "E": "E · work an open question"}
STATES = ("ready", "candidate")
ID = re.compile(r"^(C|D|E)-([IVXL]+|CN|XLIII-R2|XLIII-REC)-(\d{2})(-X\d+)?$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
# The only facts the board may show about work on a card. "proved" and every other outcome word are not here.
ACTIVATION = ("not open", "available", "claimed")
POSITIONS = ("agreement", "disagreement", "unknown")
EXCLUDING_ACTIONS = ("withdraws", "refutes", "supersedes")
# This catalogue is a DRAFT: the only activity a card may carry is this one. The operational states (available,
# claimed, reports, cross-checks) arrive deliberately with the first activation change, with record validation.
DRAFT_ACTIVITY = {"activation": "not open", "issue": None, "reports": [], "crossChecks": []}
KINDS = ("Theorem", "Lemma", "Proposition", "Corollary")
REF_RE = re.compile(r"\b(Theorem|Lemma|Proposition|Corollary)\s+(\d+(?:\.\d+)*)\b")
NUMBER = re.compile(r"^\d+(?:\.\d+)*$")
DEF_STATUS = ("located", "standard convention", "out-of-scope background", "unresolved in this reading")
SOURCE_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*\.pdf$")
BARE_KEYS = ("ledgerId", "relatedLedgerIds")


def load(path=CATALOGUE):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _text(v):
    return isinstance(v, str) and v.strip() != "" and v.strip().upper() not in ("TBD", "N/A", "-", "TODO")


def ref_problem(r):
    """A structured reference: (volume, kind, number) with the bound PDF page. None if well formed."""
    if not (isinstance(r, dict) and set(r) == {"volume", "kind", "number", "pdfPage"}):
        return "a reference must have exactly volume, kind, number and pdfPage"
    if r["kind"] not in KINDS or not (isinstance(r["number"], str) and NUMBER.match(r["number"])):
        return "a reference needs a statement kind and a number"
    if not (isinstance(r["pdfPage"], int) and not isinstance(r["pdfPage"], bool) and r["pdfPage"] >= 1):
        return "a reference needs its bound PDF page"
    if not _text(r["volume"]):
        return "a reference needs its volume"
    return None


def ref_key(r):
    return (r["volume"], r["kind"], r["number"])


def card_problems(c, cat):
    """Problems with one card (strings). An empty list means the card is well formed for its state."""
    p = []
    cid = c.get("id")
    m = ID.match(cid or "") if isinstance(cid, str) else None
    if not m:
        return [f"{cid!r}: bad task id"]
    if m.group(1) != c.get("lane"):
        p.append(f"{cid}: lane {c.get('lane')!r} does not match its id")
    if not (isinstance(c.get("revision"), int) and not isinstance(c.get("revision"), bool) and c["revision"] >= 1):
        p.append(f"{cid}: revision must be an integer >= 1")
    if c.get("state") not in STATES:
        p.append(f"{cid}: state must be ready or candidate")
    if c.get("policy") != POLICY:
        p.append(f"{cid}: policy must be {POLICY}")
    src = c.get("source") or {}
    known = (cat.get("sources") or {}).get(src.get("file"))
    if not known:
        p.append(f"{cid}: source file is not in the catalogue's source table")
    elif src.get("sha256") != known.get("sha256") or not HEX64.match(src.get("sha256") or ""):
        p.append(f"{cid}: source SHA-256 does not match the source table")
    elif src.get("volume") != known.get("volume"):
        p.append(f"{cid}: source volume does not match the source table")
    pages = src.get("pdfPages")
    if not (isinstance(pages, list) and pages and all(isinstance(x, int) and not isinstance(x, bool) and x >= 1
                                                       for x in pages)):
        p.append(f"{cid}: source.pdfPages must be a non-empty list of page numbers")
    elif known and max(pages) > known.get("pdfPages", 0):
        p.append(f"{cid}: a PDF page is past the end of the file")
    printed = src.get("printedPages")
    if not (isinstance(printed, list) and isinstance(pages, list) and len(printed) == len(pages)
            and all(x is None or _text(x) for x in printed)):
        p.append(f"{cid}: source.printedPages must give one printed page (or null) per PDF page")
    if not _text(src.get("locator")):
        p.append(f"{cid}: source.locator is required")
    for k in ("title", "expectedOutput"):
        if not _text(c.get(k)):
            p.append(f"{cid}: {k} is required")
    stop = c.get("stop") or {}
    if not (isinstance(stop.get("minutes"), int) and not isinstance(stop.get("minutes"), bool)
            and 15 <= stop["minutes"] <= 480 and _text(stop.get("rule"))):
        p.append(f"{cid}: stop needs minutes (15-480) and a rule")
    if c.get("activity") != DRAFT_ACTIVITY:
        p.append(f"{cid}: in this draft catalogue every card is not open, with no issue, no report and no cross-check")
    if c["revision"] > 1 if isinstance(c.get("revision"), int) else False:
        sc = c.get("scopeChange") or {}
        if not (sc.get("fromRevision") == c["revision"] - 1 and _text(sc.get("change")) and _text(sc.get("date"))):
            p.append(f"{cid}: a new revision states its scope change (fromRevision, date, change)")
    for k in BARE_KEYS:
        if k in c:
            p.append(f"{cid}: {k} is a bare ledger key; use structured references (volume, kind, number, pdfPage)")
    target, related = c.get("target"), c.get("relatedTargets")
    refs = ([] if target is None else [target]) + (related if isinstance(related, list) else [])
    if not isinstance(related, list):
        p.append(f"{cid}: relatedTargets must be a list of references")
    for r in refs:
        bad = ref_problem(r)
        if bad:
            p.append(f"{cid}: {bad}")
    if not any(ref_problem(r) for r in refs):
        named = {(src.get("volume"), k, n) for k, n in REF_RE.findall(f"{src.get('locator') or ''} {c.get('title') or ''}")}
        structured = {ref_key(r) for r in refs}
        if named != structured:
            p.append(f"{cid}: the locator and title name {sorted(named)}, but the structured references are {sorted(structured)}")
    for d in (c.get("definitions") if c.get("lane") != "E" else (c.get("question") or {}).get("definitionsNeeded")) or []:
        if not (isinstance(d, dict) and d.get("status") in DEF_STATUS):
            p.append(f"{cid}: every definition has a status ({', '.join(DEF_STATUS)})")
        elif d["status"] == "unresolved in this reading" and c.get("state") == "ready":
            p.append(f"{cid}: a ready card has no definition left unresolved in this reading ({d.get('term')})")
    lane, state = c.get("lane"), c.get("state")
    if lane == "C":
        claim = c.get("claim") or {}
        if state == "ready":
            if not _text(claim.get("quote")):
                p.append(f"{cid}: a ready C card needs the printed claim, quoted")
            if not (isinstance(c.get("hypotheses"), list) and c["hypotheses"]):
                p.append(f"{cid}: a ready C card lists its standing hypotheses")
            if not isinstance(c.get("definitions"), list):
                p.append(f"{cid}: a ready C card says where its definitions are")
            if not _text(claim.get("scope")):
                p.append(f"{cid}: a ready C card states its scope (whole statement or named conclusions)")
    if lane == "E" and state == "ready":
        q = c.get("question") or {}
        for k in ("sourceWording", "question", "partialResult", "failureCriterion"):
            if not _text(q.get(k)):
                p.append(f"{cid}: a ready E card needs question.{k}")
        if q.get("answeredLater") != "no hit":
            p.append(f"{cid}: a ready E card needs a later-volume search with no hit")
    if lane == "D" and state == "ready":
        p.append(f"{cid}: lane D is not open; its cards stay candidate")
    if lane == "D":
        comp = c.get("computation") or {}
        if not (_text(comp.get("comparisonRule")) and _text(comp.get("formula"))):
            p.append(f"{cid}: a D card needs its formula and a comparison rule fixed in advance")
    conf = c.get("confirmation") or {}
    if state == "ready":
        if not (conf.get("quoteVerified") is True and conf.get("locatorConfirmed") is True):
            p.append(f"{cid}: ready needs quoteVerified and locatorConfirmed")
        if lane == "C" and conf.get("imageChecked") is not True:
            p.append(f"{cid}: a ready C card needs the page image checked")
        if not _text(conf.get("method")) or not _text(conf.get("date")):
            p.append(f"{cid}: ready needs the confirmation method and date")
        screen = c.get("correctionsScreen") or {}
        if screen.get("result") != "nothing found" or not _text(screen.get("searched")):
            p.append(f"{cid}: ready needs a corrections screen that found nothing")
    else:
        if not _text(c.get("candidateReason")):
            p.append(f"{cid}: a candidate card says why it is not ready")
    excluded = {ref_key(e["ref"]) for e in cat.get("excludedTargets") or [] if not ref_problem(e.get("ref"))}
    marked = {ref_key(e["ref"]) for e in cat.get("markedTargets") or [] if not ref_problem(e.get("ref"))}
    for r in refs:
        if ref_problem(r):
            continue
        if ref_key(r) in excluded:
            p.append(f"{cid}: names {r['kind']} {r['number']} of {r['volume']}, which a later volume withdraws, refutes or supersedes")
        elif ref_key(r) in marked and not c.get("correctedVersion"):
            p.append(f"{cid}: names {r['kind']} {r['number']} of {r['volume']}, which a later volume corrects or weakens; "
                     "a card must name the corrected version")
    numbers = {e.get("claimNumber") for e in cat.get("excludedClaimNumbers") or [] if isinstance(e, dict)}
    named_c = set(re.findall(r"\bC\d{2,4}\b", f"{c.get('title') or ''} {src.get('locator') or ''}"))
    for n in sorted(named_c & numbers):
        if not c.get("correctedVersion"):
            p.append(f"{cid}: names claim {n}, which a correction withdraws, refutes or supersedes in some version; "
                     "a card naming it must say which version it targets (correctedVersion)")
    for s in c.get("subclaims") or []:
        if not (_text(s.get("id")) and (_text(s.get("quote")) or _text(s.get("paraphrase")))):
            p.append(f"{cid}: each subclaim needs an id and a quote or a paraphrase")
    return p


def problems(cat):
    p = []
    if cat.get("schema") != SCHEMA:
        p.append(f"schema must be {SCHEMA}")
    if not (isinstance(cat.get("catalogueVersion"), int) and cat["catalogueVersion"] >= 1):
        p.append("catalogueVersion must be an integer >= 1")
    if cat.get("policy") != POLICY:
        p.append(f"policy must be {POLICY}")
    if cat.get("label") != LABEL:
        p.append("the standing label differs from the policy's")
    if cat.get("activated") is not False:
        p.append("this catalogue activates nothing (activated must be false)")
    for k in ("asOf", "searchNote", "readyMeans"):
        if not _text(cat.get(k)):
            p.append(f"the catalogue needs {k}")
    for f, s in (cat.get("sources") or {}).items():
        if not (HEX64.match(s.get("sha256") or "") and _text(s.get("volume"))):
            p.append(f"source {f}: needs sha256 and volume")
        if not (isinstance(f, str) and SOURCE_NAME.match(f) and s.get("path") == f"docs/volumes/{f}"):
            p.append(f"source {f!r}: the path must be the relative PDF path docs/volumes/<the source filename> "
                     "(no scheme, no traversal)")
    for key, actions in (("excludedTargets", EXCLUDING_ACTIONS), ("markedTargets", None)):
        for e in cat.get(key) or []:
            if "ledgerId" in e or ref_problem(e.get("ref")) or not _text(e.get("correctionQuote")) \
                    or (actions and e.get("action") not in actions):
                p.append(f"{key}: each entry needs a structured ref, the correction quote"
                         + (" and an excluding action" if actions else "") + " (no bare ledger key)")
    for e in cat.get("excludedClaimNumbers") or []:
        if not (isinstance(e, dict) and re.match(r"^C\d{2,4}$", e.get("claimNumber") or "") and e.get("corrections")
                and _text(e.get("versionNote"))):
            p.append("excludedClaimNumbers: each entry needs the claim number, its corrections and a version note")
    seen = set()
    for c in cat.get("cards") or []:
        key = c.get("id")
        if key in seen:
            p.append(f"{key}: duplicate task id")
        seen.add(key)
        p += card_problems(c, cat)
    return p


CATALOGUE_URL = "https://github.com/qpcpconjecture/qpcp-proofs/blob/main/tasks/catalogue.json"


def serialize(cat):
    return json.dumps(cat, ensure_ascii=False, indent=1) + "\n"


def catalogue_digest(cat):
    """The sha256 of the catalogue's bytes as written (the page names the exact catalogue it was made from)."""
    import hashlib
    return hashlib.sha256(serialize(cat).encode("utf-8")).hexdigest()


def counts(cat):
    """Inventory and workload totals only: cards by lane and state. No outcome is counted."""
    out = {}
    for c in cat.get("cards") or []:
        k = (c.get("lane"), c.get("state"))
        out[k] = out.get(k, 0) + 1
    return out


def facts(c):
    """The mechanical facts the board shows for a card, and nothing else."""
    act = c.get("activity") or {}
    xs = act.get("crossChecks") or []
    pos = {k: sum(1 for x in xs if x.get("position") == k) for k in POSITIONS}
    return {
        "activation": act.get("activation", "not open"),
        "reportsPublished": len(act.get("reports") or []),
        "crossChecksReceived": len(xs),
        "reported": pos,
    }


def _e(s):
    return html.escape("" if s is None else str(s), quote=True)


def _pages(src):
    out = []
    for pdf, pr in zip(src.get("pdfPages") or [], src.get("printedPages") or []):
        out.append(f"PDF p. {pdf}" + (f" (printed {pr})" if pr else " (no printed number)"))
    return "; ".join(out)


def _unresolved(c):
    """Definitions this reading did not locate (by their recorded status, never by matching words)."""
    defs = c.get("definitions") or (c.get("question") or {}).get("definitionsNeeded") or []
    return [d.get("term") for d in defs if isinstance(d, dict) and d.get("status") == "unresolved in this reading"]


_not_located = _unresolved


def _tree(v):
    """Any card field as inert nested HTML (escaped text; no links)."""
    if isinstance(v, dict):
        return "<ul>" + "".join(f"<li><b>{_e(k)}</b>: {_tree(x)}</li>" for k, x in v.items()) + "</ul>"
    if isinstance(v, list):
        return "<ul>" + "".join(f"<li>{_tree(x)}</li>" for x in v) + "</ul>" if v else "none"
    return _e(v)


FULL_CARD = (("revision", "Revision"), ("scopeChange", "Scope change"), ("target", "Target (volume, kind, number, PDF page)"),
             ("relatedTargets", "Other statements named"), ("claim", "Claim"), ("subclaims", "Subclaims"),
             ("hypotheses", "Standing hypotheses"), ("definitions", "Definitions"), ("question", "Question"),
             ("computation", "Computation"), ("proof", "Proof and dependency locations"),
             ("excludedContext", "Excluded source context (not part of the work)"),
             ("outOfScopeProvenance", "Out-of-scope provenance (not checked)"), ("reuse", "Reuse"),
             ("boundedScopeNote", "Bounded scope"), ("confirmation", "Confirmation provenance"),
             ("correctionsScreen", "Correction search"), ("candidateReason", "Why candidate"), ("stop", "Stop"))


def _full_card(c):
    items = "".join(f"<dt>{_e(label)}</dt><dd>{_tree(c[k])}</dd>" for k, label in FULL_CARD if k in c and c[k] is not None)
    return f'<details id="{_e(c["id"])}"><summary>full card</summary><dl>{items}</dl></details>'


def _question(c):
    if c["lane"] == "C":
        cl = c.get("claim") or {}
        q = f"“{cl['quote']}”" if cl.get("quote") else "(printed claim not yet transcribed)"
        if (cl.get("formulaTranscription") or {}).get("text"):
            q += f" [transcription from the page image, not a quote: {cl['formulaTranscription']['text']}]"
        if cl.get("scope"):
            q += f" — scope: {cl['scope']}"
        subs = c.get("subclaims") or []
        if subs:
            q += " — subclaims: " + "; ".join(
                f"({s['id']}) " + (f"[{s['role']}] " if s.get("role") else "")
                + (f"“{s['quote']}”" if s.get("quote") else f"{s.get('paraphrase', '')} (paraphrase)") for s in subs)
        nl = _unresolved(c)
        if nl:
            q += " — definitions not located in this reading: " + "; ".join(nl)
        return q
    if c["lane"] == "E":
        q = c.get("question") or {}
        out = f"{q.get('question', '')} (paraphrase of: “{q.get('sourceWording', '')}”)"
        nl = _unresolved(c)
        if nl:
            out += " — definitions not located in this reading: " + "; ".join(nl)
        return out
    comp = c.get("computation") or {}
    return f"“{comp.get('printedQuote', '')}” — {comp.get('formula', '')}"


def _fact_text(f):
    s = {"not open": "not open (draft; nothing activated)", "available": "available", "claimed": "claimed"}[f["activation"]]
    parts = [s, f"reports published: {f['reportsPublished']}", f"cross-checks received: {f['crossChecksReceived']}"]
    if f["crossChecksReceived"]:
        parts.append("reported: " + ", ".join(f"{k} {v}" for k, v in f["reported"].items()))
    return "; ".join(parts)


def render(cat):
    n = counts(cat)
    total = len(cat.get("cards") or [])
    srcs = cat.get("sources") or {}
    rows = []
    for lane in ("C", "E", "D"):
        for state in STATES:
            cards = [c for c in cat["cards"] if c["lane"] == lane and c["state"] == state]
            if not cards:
                continue
            rows.append(f'  <h2 id="{lane.lower()}-{state}">{_e(LANES[lane])}: {state} ({len(cards)})</h2>')
            rows.append('  <table class="tasks">')
            rows.append("    <thead><tr><th>Lane</th><th>Task</th><th>Source and page</th><th>Question</th>"
                        "<th>Expected output</th><th>State</th></tr></thead>")
            rows.append("    <tbody>")
            for c in cards:
                src = c["source"]
                f = facts(c)
                state_cell = _e(c["state"]) + "<br>" + _e(_fact_text(f))
                if c["state"] == "candidate":
                    state_cell += '<br><span class="muted">' + _e(c.get("candidateReason", "")) + "</span>"
                rows.append(
                    "      <tr>"
                    f"<td>{_e(c['lane'])}</td>"
                    f"<td class=\"mono\">{_e(c['id'])} r{_e(c['revision'])}<br><span class=\"muted\">{_e(c['title'])}</span></td>"
                    f"<td>{_e(src['volume'])}, {_e(src['locator'])}<br>{_e(_pages(src))}<br>"
                    f"<a href=\"volumes/{_e(src['file']) if SOURCE_NAME.match(src['file']) else ''}#page={_e(src['pdfPages'][0])}\">{_e(src['file'])}</a>"
                    f"<br><span class=\"mono muted\">sha256 {_e(src['sha256'][:16])}…</span></td>"
                    f"<td>{_e(_question(c))}{_full_card(c)}</td>"
                    f"<td>{_e(c['expectedOutput'])}<br><span class=\"muted\">stop: {_e(c['stop']['minutes'])} min; {_e(c['stop']['rule'])}</span></td>"
                    f"<td>{state_cell}</td>"
                    "</tr>")
            rows.append("    </tbody>")
            rows.append("  </table>")
    totals = "; ".join(f"lane {l}: {n.get((l, 'ready'), 0)} ready, {n.get((l, 'candidate'), 0)} candidate" for l in ("C", "E", "D"))
    excluded = len(cat.get("excludedTargets") or [])
    return "\n".join([
        "<!DOCTYPE html>",
        '<html lang="en">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        "<title>Research-task board (draft) · qpcp-proofs</title>",
        '<link rel="stylesheet" href="assets/site.css">',
        "</head>",
        "<body>",
        '<header id="site-header"></header>',
        '<main class="wrap">',
        "  <h1>Research-task board (draft)</h1>",
        f'  <p class="small sans" id="task-totals">Catalogue version {_e(cat["catalogueVersion"])}, policy <span class="mono">{_e(cat["policy"])}</span> (draft, not in force). '
        f"{total} cards: {_e(totals)}. {excluded} archive statements are excluded because a later volume withdraws, refutes or supersedes them. "
        "These are inventory and workload totals, not results.</p>",
        f'  <p class="small sans" id="task-catalogue">As of {_e(cat["asOf"])}. The full data: '
        f'<a href="{_e(CATALOGUE_URL)}">tasks/catalogue.json</a> (schema <span class="mono">{_e(cat["schema"])}</span>, '
        f'catalogue version {_e(cat["catalogueVersion"])}, sha256 <span class="mono">{_e(catalogue_digest(cat))}</span>). '
        f'Each card\'s <i>full card</i> view shows every field. {_e(cat["searchNote"])}</p>',
        '  <section id="task-standing" class="note">',
        f'    <p id="task-label"><b>{_e(cat["label"])}</b></p>',
        "    <ul>",
        "      <li>Nothing on this page is open yet: no card is activated, no task issue exists and <span class=\"mono\">/claim</span> does not apply to these cards.</li>",
        "      <li>A card is <b>ready</b> only when its locator and printed text were confirmed on the page; every other card is a <b>candidate</b> and is not offered.</li>",
        f'      <li id="ready-means">{_e(cat["readyMeans"])}</li>',
        "      <li>Lane D is not open: there is no runner yet, so its cards are candidates only.</li>",
        "      <li>Lane E notes stay within the existing idea-note allowance; a ready E card is not a promise that its note can be published.</li>",
        "      <li>Task records are outside formal admission, the proved and refuted step counts and proof-contribution credit. The board shows only mechanical facts: not open, available, claimed, reports published, cross-checks received, and reported agreement, disagreement or unknown.</li>",
        "      <li>Quoted text is the manuscripts' own; everything else is a paraphrase. The manuscripts are unreviewed archive material.</li>",
        "    </ul>",
        "  </section>",
        *rows,
        "</main>",
        '<footer id="site-footer"></footer>',
        '<script src="assets/site.js"></script>',
        '<script>window.QPCP.chrome("research.html");</script>',
        "</body>",
        "</html>",
        "",
    ])


def main(argv):
    args = argv[1:]
    if args == ["check"]:
        p = problems(load())
        for x in p:
            print(f"PROBLEM: {x}")
        print("VALID" if not p else f"INVALID: {len(p)} problem(s)")
        return 0 if not p else 1
    if args in (["render"], ["render", "--write"]):
        cat = load()
        p = problems(cat)
        if p:
            print(f"refusing to render: {len(p)} problem(s); run `check`", file=sys.stderr)
            return 1
        out = render(cat)
        if args[-1] == "--write":
            PAGE.write_text(out, encoding="utf-8")
        else:
            sys.stdout.write(out)
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))

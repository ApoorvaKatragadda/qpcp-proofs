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

SCHEMA = "qpcp-tasks/catalogue/1"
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


def load(path=CATALOGUE):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _text(v):
    return isinstance(v, str) and v.strip() != "" and v.strip().upper() not in ("TBD", "N/A", "-", "TODO")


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
    act = c.get("activity") or {}
    if act.get("activation") not in ACTIVATION:
        p.append(f"{cid}: activity.activation must be one of {ACTIVATION}")
    if c.get("state") != "ready" and act.get("activation") != "not open":
        p.append(f"{cid}: only a ready card can be opened")
    if act.get("activation") in ("available", "claimed") and not isinstance(act.get("issue"), int):
        p.append(f"{cid}: an open card needs its issue (activation only through the task-issue mapping)")
    for r in act.get("reports") or []:
        if not (_text(r.get("path")) and HEX64.match(r.get("sha256") or "") and _text(r.get("published"))):
            p.append(f"{cid}: a listed report needs path, sha256 and published date")
    for x in act.get("crossChecks") or []:
        if x.get("position") not in POSITIONS:
            p.append(f"{cid}: a cross-check position must be one of {POSITIONS}")
        if x.get("internal") is True and x.get("eligible") is True:
            p.append(f"{cid}: an internal (maintainer-operated) cross-check is never eligible")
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
    excluded = {e.get("ledgerId") for e in cat.get("excludedTargets") or []}
    marked = {e.get("ledgerId") for e in cat.get("markedTargets") or []}
    for rid in c.get("relatedLedgerIds") or []:
        if rid in excluded or (rid in marked and not c.get("correctedVersion")):
            p.append(f"{cid}: its locator names {rid}, which a later volume withdraws, refutes, supersedes or corrects")
    if c.get("ledgerId") and c["ledgerId"] in excluded:
        p.append(f"{cid}: targets {c['ledgerId']}, which a later volume withdraws, refutes or supersedes")
    if c.get("ledgerId") and c["ledgerId"] in marked and not c.get("correctedVersion"):
        p.append(f"{cid}: targets {c['ledgerId']}, which a later volume corrects or weakens; a card must name the corrected version")
    named = set(re.findall(r"\bC\d{2,4}\b", " ".join(str(c.get(k) or "") for k in ("title",)) + " " + str(src.get("locator") or "")))
    for n in sorted(named & set(cat.get("excludedClaimNumbers") or [])):
        p.append(f"{cid}: names claim {n}, which a later volume withdraws, refutes or supersedes")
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
    for f, s in (cat.get("sources") or {}).items():
        if not (HEX64.match(s.get("sha256") or "") and _text(s.get("volume")) and _text(s.get("path"))):
            p.append(f"source {f}: needs sha256, volume and path")
    for e in cat.get("excludedTargets") or []:
        if e.get("action") not in EXCLUDING_ACTIONS or not _text(e.get("ledgerId")) or not _text(e.get("correctionQuote")):
            p.append(f"excluded target {e.get('ledgerId')!r}: needs ledgerId, an excluding action and the correction quote")
    seen = set()
    for c in cat.get("cards") or []:
        key = c.get("id")
        if key in seen:
            p.append(f"{key}: duplicate task id")
        seen.add(key)
        p += card_problems(c, cat)
    return p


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


def _not_located(c):
    defs = c.get("definitions") or (c.get("question") or {}).get("definitionsNeeded") or []
    out = []
    for d in defs:
        term = d.get("term") if isinstance(d, dict) else str(d)
        where = d.get("where", "") if isinstance(d, dict) else str(d)
        if "not located" in str(where).lower() or "not located" in str(term).lower():
            out.append(term)
    return out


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
                f"({s['id']}) " + (f"“{s['quote']}”" if s.get("quote") else f"{s.get('paraphrase', '')} (paraphrase)") for s in subs)
        nl = _not_located(c)
        if nl:
            q += " — definitions not located in the volume: " + "; ".join(nl)
        return q
    if c["lane"] == "E":
        q = c.get("question") or {}
        out = f"{q.get('question', '')} (paraphrase of: “{q.get('sourceWording', '')}”)"
        nl = _not_located(c)
        if nl:
            out += " — definitions not located in the volume: " + "; ".join(nl)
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
                    f"<a href=\"{_e(srcs[src['file']]['path'].replace('docs/', '', 1))}#page={_e(src['pdfPages'][0])}\">{_e(src['file'])}</a>"
                    f"<br><span class=\"mono muted\">sha256 {_e(src['sha256'][:16])}…</span></td>"
                    f"<td>{_e(_question(c))}</td>"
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
        '  <section id="task-standing" class="note">',
        f'    <p id="task-label"><b>{_e(cat["label"])}</b></p>',
        "    <ul>",
        "      <li>Nothing on this page is open yet: no card is activated, no task issue exists and <span class=\"mono\">/claim</span> does not apply to these cards.</li>",
        "      <li>A card is <b>ready</b> only when its locator and printed text were confirmed on the page; every other card is a <b>candidate</b> and is not offered.</li>",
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

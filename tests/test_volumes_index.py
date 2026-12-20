#!/usr/bin/env python3
"""The single table of Volumes I–XLIX at the top of the Research volumes page (docs/volumes.html), which replaced the
index list and the separate batch page, and the consolidated report after Continuation 49 above it.

  1. There is exactly one table (<table id="volumes-table">), after the page heading and the Continuation 50 block
     and before the Volumes I–VII part and every older volume section. There is no separate index list.
  2. It lists exactly the published PDFs: the set of docs/volumes/*.pdf that Git tracks equals the files the table
     links plus Continuation 50, which is linked above it; each table file has one row, in the order I, VIII, IX, XI,
     XII, XIII, XV, XVI for the older files, followed by the archive batch's files (tests/test_volumes_batch.py
     checks those rows, their hashes and the numeric order I to XLIX).
  3. Every link resolves: each PDF link to a tracked file; each older row's section link to an id on this page (the
     volume sections, or the I–VII status paragraph beside its download); each decision link to an existing decision
     page that links back to this page.
  4. Page counts as stated: each older row's count is the pinned value, equals the page count recorded in the PDF's
     own bytes (the /Count of its root /Pages object), and equals the count in that volume's own download link
     further down the page; each older row's size and SHA-256 are the file's.
  5. The volume sections below appear in the same order as the rows.
  6. The older rows' title and page cells carry nothing but titles, page counts and one marker: a volume published
     as a working draft (Volume XV) carries ", working draft" in its title and no other row does, and no word that would
     make a claim (proved, verified, reviewed, overlap, credit, step and the like) appears in those cells.
  Negative cases, on copies of the page text and with a fake tracked-file list: a dropped row, an extra row for an
  untracked file, a wrong page count, a claim word, a broken anchor, a broken decision link, a reordered table, a
  dropped or misplaced "working draft" marker, a second table, the table moved below the sections and the old index
  list restored must each fail.
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# (title, PDF file name, pages, section anchor, decision page), in the order the table must list them.
VOLUMES = (
    ("Quantum PCP research — Volumes I–VII", "quantum_pcp_research_volumes_I_VII_openai_agents.pdf", 270, "download-status", "volumes-decision.html"),
    ("Quantum PCP continuation — Volume VIII", "quantum_pcp_continuation_VIII_openai_agents.pdf", 198, "volume-viii", "volumes-viii-decision.html"),
    ("Quantum PCP continuation — Volume IX", "quantum_pcp_continuation_IX_codex_agents.pdf", 216, "volume-ix", "volumes-ix-decision.html"),
    ("Quantum PCP continuation — Volume XI", "quantum_pcp_continuation_XI_codex_agents.pdf", 178, "volume-xi", "volumes-xi-decision.html"),
    ("Quantum PCP continuation — Volume XII", "quantum_pcp_continuation_XII.pdf", 10, "volume-xii", "volumes-xii-decision.html"),
    ("Quantum PCP continuation — Volume XIII", "quantum_pcp_continuation_XIII.pdf", 270, "volume-xiii", "volumes-xiii-decision.html"),
    ("Quantum PCP continuation — Volume XV, working draft", "quantum_pcp_continuation_XV_recovered_working.pdf", 132, "volume-xv", "volumes-xv-decision.html"),
    ("Quantum PCP continuation — Volume XVI", "quantum_pcp_continuation_XVI_final.pdf", 165, "volume-xvi", "volumes-xvi-decision.html"),
)
BATCH_FILES = [f["file"] for name in ("batch-xvii-xlix-manifest.json", "batch-xvii-xlix-supplement-xlii.json")
               for f in json.loads((ROOT / "docs" / "volumes" / name).read_text())["files"]]
C50 = "qpcp_continuation_50-consolidated.pdf"
MARKER = ", working draft"
MARKED = {"quantum_pcp_continuation_XV_recovered_working.pdf"}
CLAIM_WORDS = re.compile(r"prov|verif|review|overlap|credit|step|lean|check|endors|unresolved|refut|near|partial|"
                         r"proof|ledger|count|status|exception|sha|hash", re.I)
fails = 0


def check(desc, okay, detail=""):
    global fails
    fails += not okay
    print(f"  {'ok  ' if okay else 'FAIL'}  {desc}" + ("" if okay else f": {str(detail)[:400]}"))


def tracked_pdfs():
    out = subprocess.run(["git", "-C", str(ROOT), "ls-files", "docs/volumes/*.pdf"], capture_output=True, text=True).stdout
    return {Path(p).name for p in out.split()}


def pdf_pages(name):
    data = (ROOT / "docs" / "volumes" / name).read_bytes()
    counts = [int(x) for x in re.findall(rb"/Type\s*/Pages\b[^>]*?/Count\s+(\d+)", data)]
    counts += [int(x) for x in re.findall(rb"/Count\s+(\d+)[^>]*?/Type\s*/Pages\b", data)]
    return max(counts) if counts else None


ROW = re.compile(r'<tr id="vol-\d+" data-file="([^"]+)">\s*<td>[^<]+</td>\s*<td>.*?</td>\s*<td>([^<]*)</td>\s*'
                 r'<td class="num" data-pages>(\d+)</td>.*?<a href="volumes/([^"]+)">PDF</a>, <span data-bytes>([\d,]+)</span> '
                 r'bytes<br><span class="mono small" data-sha256>([0-9a-f]{64})</span></td>\s*<td>Published under '
                 r'<a href="([^"#/]+\.html)">its own decision</a>\..*?<a href="#([^"]+)">[^<]*</a> below the table\.</td>\s*</tr>', re.S)


def table_checks(page, tracked):
    out = []
    tables = re.findall(r'<table id="volumes-table"[^>]*>.*?</table>', page, re.S)
    out.append(("1. exactly one table, and no separate index list", len(tables) == 1 and page.count("<table") == 1
                and 'id="volumes-index"' not in page, (len(tables), page.count("<table"))))
    if len(tables) != 1:
        return out
    table = tables[0]
    at = page.index(table)
    first_section = min((page.index(f'<h2 id="{v[3]}"') for v in VOLUMES if f'<h2 id="{v[3]}"' in page), default=len(page))
    out.append(("1. it comes after the heading and the Continuation 50 block, before the I–VII download and every section",
                page.index("<h1>") < page.find('<h2 id="continuation-50">') < at
                < page.index('<p><a href="volumes/quantum_pcp_research_volumes_I_VII') and at < first_section, at))
    rows = ROW.findall(table)
    n_older = len(re.findall(r'<tr id="vol-\d+" data-file=', table))
    out.append(("2. every older row has the title, page count, PDF link, size, SHA-256, decision link and section link form",
                len(rows) == n_older == len(VOLUMES), (len(rows), n_older)))
    batch_linked = re.findall(r'<tr id="batch-[^"]+" data-file="[^"]+">.*?<a href="volumes/([^"]+)">PDF</a>', table, re.S)
    linked = [r[3] for r in rows] + batch_linked
    out.append(("2. the table links exactly the tracked PDFs except Continuation 50, which is linked above it, one row each",
                set(linked) == tracked - {C50} and len(linked) == len(set(linked)) and C50 in tracked
                and f'<a href="volumes/{C50}">' in page[:at], (sorted(set(tracked) ^ set(linked)), len(linked))))
    out.append(("2. older rows in the order I, VIII, IX, XI, XII, XIII, XV, XVI, with those titles, before the batch's files",
                [(r[1], r[0]) for r in rows] == [(v[0], v[1]) for v in VOLUMES] and sorted(batch_linked) == sorted(BATCH_FILES)
                and table.rfind('<tr id="vol-') < table.find('<tr id="batch-'), [(r[1], r[0]) for r in rows]))
    out.append(("6. the working-draft marker is on exactly the marked volumes",
                {r[0] for r in rows if MARKER in r[1]} == MARKED, sorted(r[0] for r in rows if MARKER in r[1])))
    by_name = {v[1]: v for v in VOLUMES}
    for name, title, pages, href, size, digest, dec, anchor in rows:
        v = by_name.get(name)
        f = ROOT / "docs" / "volumes" / href
        data = f.read_bytes() if f.is_file() else b""
        out.append((f"3. {title}: the PDF link resolves to a tracked file, and size and SHA-256 are the file's",
                    href == name and name in tracked and bool(data) and f"{len(data):,}" == size
                    and hashlib.sha256(data).hexdigest() == digest, name))
        out.append((f"3. {title}: the section link resolves to an id on this page", f'id="{anchor}"' in page and (v is None or anchor == v[3]), anchor))
        dp = ROOT / "docs" / dec
        out.append((f"3. {title}: the decision link resolves to its decision page, which links back to this page",
                    dp.is_file() and (v is None or dec == v[4]) and 'href="volumes.html' in dp.read_text(), dec))
        stated = int(pages)
        own = re.search(rf'<p><a href="volumes/{re.escape(name)}">[^<]*\(PDF, (\d+) pages', page)
        out.append((f"4. {title}: {stated} pages is the pinned count, the count in the PDF's bytes and the count in its own download link",
                    v is not None and stated == v[2] and bool(data) and stated == pdf_pages(name)
                    and own is not None and int(own.group(1)) == stated, (stated, v and v[2], own and own.group(1))))
        cells = f"{title} {pages}"
        out.append((f"6. {title}: no claim word in its title and page cells", not CLAIM_WORDS.search(cells),
                    CLAIM_WORDS.search(cells) and CLAIM_WORDS.search(cells).group(0)))
    anchors = [v[3] for v in VOLUMES[1:]]
    pos = [page.find(f'<h2 id="{a}"') for a in anchors]
    out.append(("5. the volume sections appear in the same order as the rows, after the I–VII part",
                all(p >= 0 for p in pos) and pos == sorted(pos) and page.index('id="download-status"') < pos[0], pos))
    return out


page = (ROOT / "docs" / "volumes.html").read_text()
tracked = tracked_pdfs()
check("0. the tracked PDFs are the eight older files, the 35 batch files and Continuation 50",
      tracked == {v[1] for v in VOLUMES} | set(BATCH_FILES) | {C50} and len(BATCH_FILES) == 35, sorted(tracked))
for desc, okay, detail in table_checks(page, tracked):
    check(desc, okay, detail)

table = (re.findall(r'<table id="volumes-table"[^>]*>.*?</table>', page, re.S) or [""])[0]
items = re.findall(r'      <tr id="vol-\d+" data-file="[^"]+">.*?</tr>\n', table, re.S)


def negative(label, mutated, tracked_set=tracked):
    changed = mutated != page or tracked_set != tracked
    failed = [d for d, ok, _ in table_checks(mutated, tracked_set) if not ok]
    check(f"negative: {label} fails", changed and bool(failed), failed)


if table and len(items) == len(VOLUMES):
    negative("a row dropped", page.replace(items[4], "", 1))
    negative("an extra row for an untracked file", page.replace(items[5], items[5] + items[5].replace(
        "quantum_pcp_continuation_XIII.pdf", "quantum_pcp_continuation_XIV.pdf").replace('id="vol-13"', 'id="vol-14"'), 1))
    negative("a tracked PDF missing from the table", page, tracked | {"quantum_pcp_continuation_XIV.pdf"})
    negative("a wrong page count", page.replace(items[2], items[2].replace("data-pages>216<", "data-pages>215<"), 1))
    negative("a claim word", page.replace(items[1], items[1].replace("— Volume VIII</td>", "— Volume VIII, reviewed</td>"), 1))
    negative("a broken section anchor", page.replace(items[3], items[3].replace('href="#volume-xi"', 'href="#volume-x"'), 1))
    negative("a broken decision link", page.replace(items[3], items[3].replace("volumes-xi-decision.html", "volumes-x-decision.html"), 1))
    negative("a reordered table", page.replace(items[3], "\0", 1).replace(items[4], items[3], 1).replace("\0", items[4], 1))
    negative("the table moved below the volume sections", page.replace(table, "", 1).replace("</main>", table + "</main>", 1))
    negative("a second table", page.replace(table, table + "\n" + table, 1))
    negative("the working-draft marker dropped", page.replace(items[6], items[6].replace(MARKER, "", 1), 1))
    negative("the working-draft marker on another volume", page.replace(items[5], items[5].replace("Volume XIII</td>", "Volume XIII, working draft</td>", 1), 1))
    negative("the index list restored", page.replace("<table", '<nav id="volumes-index"></nav>\n  <table', 1))
else:
    check("negative cases could run (the table has one row per older file)", False, len(items))
print(f"{'FAILED' if fails else 'passed'}: {fails} failure(s)")
sys.exit(1 if fails else 0)

#!/usr/bin/env python3
"""The witness harness (tests/witness/run_witness_cases.sh) itself: it must require the verifier's exit status as
well as its verdict line. No Lean runs here: a stand-in `python3` first on PATH plays the verifier for every case.

  1. A stand-in that prints each case's expected verdict line and exits with the verifier's matching status
     (0 accepted, 1 rejected) passes every case, and the harness exits 0.
  2. The same lines with any other status fail every case and the harness exits non-zero: always 17 (the
     review's counterexample), always 0 (a rejection reported as success), always 1 (an acceptance reported
     as failure), always 2 (a fault), and a stand-in that never finishes (a timeout).
  3. The right status with a FAULT line, or with no verdict line at all, fails.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HARNESS = ROOT / "tests" / "witness" / "run_witness_cases.sh"
fails = 0


def check(desc, okay, detail=""):
    global fails
    fails += not okay
    print(f"  {'ok  ' if okay else 'FAIL'}  {desc}" + ("" if okay else f": {str(detail)[:600]}"))


# The cases, read from the harness: name, expected prefix, expected substring.
CASES = [(m.group(1), m.group(2), m.group(3))
         for m in re.finditer(r'^case_ (\S+)\s+"([^"]*)"\s+"([^"]*)"', HARNESS.read_text(), re.M)]
check("the harness defines its cases (at least 18), each with a verdict", len(CASES) >= 18
      and all(w.startswith(("ACCEPTED", "REJECTED")) for _, w, _ in CASES), len(CASES))

STAND_IN = r'''#!/bin/sh
# Stand-in verifier for tests/test_witness_harness.py: the case is the last part of QPCP_WORK.
name=$(basename "$QPCP_WORK")
line=$(awk -F '\t' -v n="$name" '$1 == n { print $2 }' "$CASEMAP")
case "$MODE" in
  right)   case "$line" in ACCEPTED*) code=0 ;; *) code=1 ;; esac ;;
  hang)    sleep 30; code=0 ;;
  fault)   line="FAULT: stand-in fault"; code=${CODE:-2} ;;
  silent)  line=""; code=1 ;;
  *)       code=$CODE ;;
esac
[ -n "$line" ] && printf '%s\n' "$line"
exit $code
'''


def run(mode, code="", timeout_s="2"):
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        (t / "bin").mkdir()
        py = t / "bin" / "python3"
        py.write_text(STAND_IN)
        py.chmod(0o755)
        cmap = t / "cases.tsv"
        cmap.write_text("".join(f"{n}\t{w}{(' ' + y) if y and not w.endswith(y) else ''}\n" for n, w, y in CASES))
        env = dict(os.environ, PATH=f"{t / 'bin'}:{os.environ['PATH']}", CASEMAP=str(cmap), MODE=mode, CODE=code,
                   QPCP_WITNESS_CASE_TIMEOUT=timeout_s)
        r = subprocess.run(["bash", str(HARNESS), "--no-sandbox", str(t / "work")], capture_output=True, text=True,
                           env=env, timeout=600)
        oks = len(re.findall(r"^  ok ", r.stdout, re.M))
        bad = len(re.findall(r"^  FAIL", r.stdout, re.M))
        return r.returncode, oks, bad, r.stdout[-400:]


n = len(CASES)
code, oks, bad, tail = run("right")
check(f"1. the right verdict line and the matching status: all {n} cases pass, harness exit 0",
      code == 0 and oks == n and bad == 0, (code, oks, bad, tail))
for label, mode, c in (("always 17 (the review's counterexample)", "code", "17"),
                       ("always 0 (a rejection reported as success)", "code", "0"),
                       ("always 1 (an acceptance reported as failure)", "code", "1"),
                       ("always 2 (the verifier's fault status)", "code", "2")):
    code, oks, bad, tail = run(mode, c)
    expect_ok = sum(1 for _, w, _ in CASES if (w.startswith("ACCEPTED") and c == "0") or (w.startswith("REJECTED") and c == "1"))
    check(f"2. right lines, {label}: only the cases whose status happens to match pass; harness exit non-zero",
          code != 0 and oks == expect_ok and bad == n - expect_ok, (code, oks, bad, tail))
if shutil.which("timeout"):
    code, oks, bad, tail = run("hang", timeout_s="1")
    check("2. a stand-in that never finishes: every case times out and fails; harness exit non-zero",
          code != 0 and oks == 0 and bad == n, (code, oks, bad, tail))
else:
    print("  skip  2. timeout case: no `timeout` command here (CI has it)")
code, oks, bad, tail = run("fault", "1")
check("3. a FAULT line, even with the rejection status, fails every case", code != 0 and oks == 0 and bad == n,
      (code, oks, bad, tail))
code, oks, bad, tail = run("silent")
check("3. no verdict line fails every case", code != 0 and oks == 0 and bad == n, (code, oks, bad, tail))

print(f"{'FAILED' if fails else 'passed'}: {fails} failure(s)")
sys.exit(1 if fails else 0)

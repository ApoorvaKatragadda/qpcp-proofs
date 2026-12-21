#!/usr/bin/env python3
"""Manual capture (agent-review pilot): five boundary cases that a capture must not pass. Each is built only from the
runner's and the assessor's public behaviour, so the file runs unchanged against an older head too.

  1. The runner's real default work path. With $TMPDIR at /tmp (Linux's default) and no work root given, the folders
     the runner hands the verifier must pass the verifier's own rule (sandbox_verify.Env: work under /tmp, which the
     sandbox replaces, is a FAULT). The stand-in verifier here applies exactly that rule, then succeeds.
  2. A capture whose steps record no command, verdict or output digests is not valid.
  3. A capture whose steps record another command (not the trusted verifier) and malformed digests is not valid.
  4. A capture whose staged SHA-256 is not the staged bytes' is not valid.
  5. A head that adds the statement path as a symbolic link fails the runner's one-file boundary.

Fixture ids only (L900901); no Lean runs. Exit 0 only if every case holds.
"""

import contextlib
import inspect
import io
import json
import os
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
fails = 0


def check(desc, ok, detail=""):
    global fails
    fails += not ok
    print(f"  {'ok  ' if ok else 'FAIL'}  {desc}" + ("" if ok else f": {str(detail)[:500]}"))


# The agent-review suite's own fixture world (records, evidence, the runner module), loaded without its exit.
f = ROOT / "tests" / "test_agent_review.py"
ns = {"__file__": str(f), "__name__": "fixture"}
with contextlib.redirect_stdout(io.StringIO()):
    exec(compile(f.read_text().replace("sys.exit(1 if fails else 0)", ""), str(f), "exec"), ns)
ar, mc = ns["ar"], ns["mc"]


def mutated(change):
    rec, ev, actual = ns["mc_world"]()
    cap = json.loads(ev["capture.json"])
    change(cap)
    raw = json.dumps(cap).encode()
    ev["capture.json"] = raw
    rec["rendering"]["capture"]["digest"] = ar.sha256(raw)
    return ns["mc_assess"](rec, ev, actual)


def bare(cap):
    cap["steps"] = [{"step": "statement", "exit": 0}, {"step": "witness", "exit": 0}]


def invented(cap):
    for st in cap["steps"]:
        st.update(argv=["not-the-verifier", "--no-sandbox"], stdoutSha256="bad", stderrSha256="bad")


def restaged(cap):
    cap["staged"][0]["sha256"] = "0" * 64


for desc, change in (("2. steps with no command, verdict or output digests", bare),
                     ("3. another command and malformed output digests", invented),
                     ("4. a staged SHA-256 that is not the staged bytes'", restaged)):
    state, problems = mutated(change)
    check(f"{desc}: the capture is not valid", state != "valid", (state, problems))

scratch = ROOT / ".lake"
if str(scratch.resolve()).startswith(("/tmp/", "/private/tmp/")):  # a checkout under /tmp: work outside it
    scratch = Path.home() / ".cache" / "qpcp-tests"
scratch.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory(dir=str(scratch), prefix="test-capture-boundaries-") as td:
    g = Path(td) / "trusted"
    g.mkdir()
    git = lambda *a, **k: subprocess.run(["git", "-C", str(g), "-c", "user.name=fixture", "-c",
                                          "user.email=fixture@example.invalid", "-c", "commit.gpgsign=false", *a],
                                         capture_output=True, text=True, check=True, **k).stdout.strip()
    git("init", "-q")
    for name, body in (("scripts/check.py", "print('checker')\n"), ("lean-toolchain", "leanprover/lean4:v4.36.0\n"),
                       ("lake-manifest.json", json.dumps({"packages": [{"name": "mathlib", "rev": "4" * 40}]})),
                       ("QPCP/Lemmas/.gitkeep", "")):
        (g / name).parent.mkdir(parents=True, exist_ok=True)
        (g / name).write_text(body)
    git("add", "-A")
    git("commit", "-q", "-m", "base")
    base = git("rev-parse", "HEAD")
    (g / "QPCP/Lemmas/L900901.lean").write_text("def QPCP.Lemma.L900901 : Prop := True\n")
    git("add", "-A")
    git("commit", "-q", "-m", "one lemma")
    head = git("rev-parse", "HEAD")
    git("checkout", "-q", base)
    (g / "QPCP/Lemmas/L900901.lean").symlink_to("untrusted-link-target")
    git("add", "-A")
    git("commit", "-q", "-m", "a symbolic link")
    link_head = git("rev-parse", "HEAD")
    git("checkout", "-q", base)

    problems = mc.boundary(g, 4242, link_head, base, "L900901")
    check("5. a head adding the statement path as a symbolic link fails the one-file boundary", bool(problems), problems)

    # 1. The real default path. A stand-in elan home with the pinned toolchain (for a runner that needs one).
    elan = Path(td) / "elan"
    tb = elan / "toolchains" / "leanprover--lean4---v4.36.0" / "bin"
    tb.mkdir(parents=True)
    for tool in ("lake", "lean"):
        (tb / tool).write_text("#!/bin/sh\nexit 0\n")
        (tb / tool).chmod(0o755)
    stub = Path(td) / "stub_verify.py"
    stub.write_text(textwrap.dedent(r"""
        import json, os, sys
        from pathlib import Path
        sys.path.insert(0, %r)
        import sandbox_verify as sv
        try:
            sv.Env(False)
        except sv.Fault as e:
            print("FAULT: " + str(e)); sys.exit(2)
        w = Path(os.environ["QPCP_WORK"]); (w / "result").mkdir(parents=True, exist_ok=True)
        if sys.argv[1] == "contribution":
            t = "def QPCP.Lemma.%%s : Prop :=\n  True" %% sys.argv[3]
            (w / "result" / "statement-preview.txt").write_text(t + "\n")
            (w / "result" / "statement-preview.json").write_text(json.dumps({"complete": True, "characters": len(t)}))
        else:
            (w / "result" / "witness.json").write_text(json.dumps({"kind": "witness", "verdict": "ACCEPTED"}))
        print("ACCEPTED: " + sys.argv[1]); sys.exit(0)
    """ % str(ROOT / "scripts")))
    wfile = Path(td) / "witness.lean"
    wfile.write_text("theorem QPCP.Witness.L900901 : True := trivial\n")
    params = inspect.signature(mc.capture).parameters
    kw = {"_verifier": stub, "_require_sandbox": False}
    if "elan_home" in params:
        kw["elan_home"] = elan
    saved = {k: os.environ.get(k) for k in ("TMPDIR", "XDG_CACHE_HOME", "RUNNER_TEMP")}
    os.environ.update(TMPDIR="/tmp", XDG_CACHE_HOME=str(Path(td) / "cache"))
    os.environ.pop("RUNNER_TEMP", None)
    tempfile.tempdir = None
    try:
        code, cap = mc.capture(g, 4242, head, base, "L900901", wfile, "operator-maintainer", Path(td) / "out",
                               "MC-L900901-1", **kw)
        got = (code, [(s["step"], s["exit"]) for s in cap["steps"]])
        lines = [(Path(td) / "out" / "steps" / f"{s['step']}.stdout") for s in cap["steps"]]
        faults = [p.read_text() for p in lines if p.is_file() and "FAULT" in p.read_text()]
    except mc.Refused as e:
        got, faults = ("refused", str(e)), []
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        tempfile.tempdir = None
    check("1. the runner's default work path (TMPDIR=/tmp, no work root) passes the verifier's own work-folder rule",
          got == (0, [("statement", 0), ("witness", 0)]) and not faults, (got, faults))

print(f"capture boundaries: {'FAILED' if fails else 'passed'}: {fails} failure(s)")
sys.exit(1 if fails else 0)

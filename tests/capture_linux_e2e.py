#!/usr/bin/env python3
"""Manual capture, end to end (agent-review pilot; prepared, not enabled): runner -> capture -> assessor.

    python3 -I tests/capture_linux_e2e.py            (CI, attack-tests, Linux with bubblewrap: the real path)
    python3 -I tests/capture_linux_e2e.py --stand-in (anywhere: the same flow with a stand-in verifier, no Lean)

The real path needs Linux, bubblewrap, the pinned toolchain under the elan home and the Mathlib cache, as the
witness cases do (scripts/install_elan.sh, `lake exe cache get`, scripts/install_sandbox.sh). It cannot run on
macOS. It is read-only towards GitHub: it uses no token, writes no ref, posts nothing and never merges.

  1. The trusted fixture base is this checkout's own commit (HEAD), which must be clean: its scripts are the
     reviewed runner and checker under test.
  2. A one-file child proposal is made as Git objects only (never checked out): the base plus
     QPCP/Lemmas/L900901.lean, the fixture statement tests/witness/L900901.lemma.lean, mode 100644.
  3. The runner's own command line captures it with the fixture witness tests/witness/L900901.honest.lean, on the
     default work root ($RUNNER_TEMP/qpcp-capture in CI), through the real sandbox_verify.py under bubblewrap.
  4. A record is built from the capture with clearly synthetic policy, registry, reviewer and approval fixtures
     (example accounts 90000xx, the example.invalid amendment, the test suite's own fixture registry), and the
     assessor must find it valid. The registry fixture is served at a synthetic commit id: nothing is written to the
     repository's refs and the production registry is neither read for the decision nor changed.
  5. Negative cases on the same capture: a tampered retained output, a changed step command, a symbolic-link child
     and a work root under /tmp are each refused or found invalid.

It prints the exact revisions, the command, the exits, the capture's and the logs' digests and the assessor's
result. Exit 0 only if the valid case is valid and every negative case is refused.
"""

import contextlib
import copy
import hashlib
import io
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STAND_IN = "--stand-in" in sys.argv[1:]
IDENT, PR, CAPTURE_ID = "L900901", 900901, "MC-L900901-1"
fails = 0


def check(desc, ok, detail=""):
    global fails
    fails += not ok
    print(f"  {'ok  ' if ok else 'FAIL'}  {desc}" + ("" if ok else f": {str(detail)[:900]}"))


def git(*a, binary=False, env=None, input=None):
    r = subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, env=env, input=input)
    if r.returncode != 0:
        raise SystemExit(f"git {' '.join(a)} failed: {r.stderr.decode(errors='replace').strip()}")
    return r.stdout if binary else r.stdout.decode().strip()


sha = lambda b: hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()

if not STAND_IN and (platform.system() != "Linux" or shutil.which("bwrap") is None):
    print("FAIL  the end-to-end capture needs Linux with bubblewrap (it runs in CI, attack-tests); "
          "use --stand-in elsewhere")
    sys.exit(1)

# The test suite's fixtures: the synthetic registry (REG_MC), the record template and helpers. Loaded, not run as a test.
f = ROOT / "tests" / "test_agent_review.py"
ns = {"__file__": str(f), "__name__": "fixture"}
with contextlib.redirect_stdout(io.StringIO()):
    exec(compile(f.read_text().replace("sys.exit(1 if fails else 0)", ""), str(f), "exec"), ns)
ar = ns["ar"]

# 1-2. The trusted base and the one-file child, as objects only.
base = git("rev-parse", "HEAD")
if git("status", "--porcelain", "--untracked-files=all"):
    raise SystemExit("the checkout is not clean; run this before anything writes into it")
lemma = (ROOT / "tests" / "witness" / f"{IDENT}.lemma.lean").read_bytes()
witness_file = ROOT / "tests" / "witness" / f"{IDENT}.honest.lean"


def child(mode, content):
    blob = git("hash-object", "-w", "--stdin", input=content) if mode != "160000" else base
    with tempfile.TemporaryDirectory() as td:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(td) / "index"))
        git("read-tree", base, env=env)
        git("update-index", "--add", "--cacheinfo", f"{mode},{blob},QPCP/Lemmas/{IDENT}.lean", env=env)
        tree = git("write-tree", env=env)
    return git("-c", "user.name=qpcp-ci", "-c", "user.email=qpcp-ci@example.invalid", "-c", "commit.gpgsign=false",
               "commit-tree", tree, "-p", base, "-m", "fixture: one-file proposal (capture end-to-end test)")


head = child("100644", lemma)
print(f"base (trusted fixture, this checkout): {base}\nhead (one-file child, objects only): {head}")

# 3. The capture, through the runner's own command line.
# Outside the checkout and outside /tmp: $RUNNER_TEMP in CI, else the system's temporary folder or the user's cache.
scratch = Path(os.environ.get("RUNNER_TEMP") or tempfile.gettempdir())
if str(scratch.resolve()).startswith(("/tmp", "/private/tmp")):
    scratch = Path.home() / ".cache"
scratch.mkdir(parents=True, exist_ok=True)
outer = Path(tempfile.mkdtemp(prefix="qpcp-capture-e2e-", dir=str(scratch)))
out = outer / "capture"
cmd = [sys.executable, "-I", str(ROOT / "scripts" / "maintainer_capture.py"), "capture", "--pr", str(PR), "--head", head,
       "--base", base, "--ident", IDENT, "--witness", str(witness_file), "--operator", "synthetic-ci-operator",
       "--out", str(out), "--capture-id", CAPTURE_ID]
env = dict(os.environ)
if STAND_IN:
    # Anywhere: the runner module itself, with a stand-in verifier and a stand-in toolchain (tests only).
    spec_env = {"elan": outer / "elan", "work": outer / "work"}
    tb = spec_env["elan"] / "toolchains" / "leanprover--lean4---v4.36.0" / "bin"
    tb.mkdir(parents=True)
    for tool in ("lake", "lean"):
        (tb / tool).write_text("#!/bin/sh\nexit 0\n")
        (tb / tool).chmod(0o755)
    spec_env["work"].mkdir(mode=0o700)
    stub = outer / "stand_in_verify.py"
    scripts_tree = git("rev-parse", f"{base}:scripts")
    mathlib = ar.mathlib_rev(git("show", f"{base}:lake-manifest.json", binary=True))
    toolchain = git("show", f"{base}:lean-toolchain")
    stub.write_text(f"""
import hashlib, json, os, sys
from pathlib import Path
w = Path(os.environ["QPCP_WORK"]); (w / "result").mkdir(parents=True)
blob = lambda d: hashlib.sha1(b"blob %d\\0" % len(d) + d).hexdigest()
print("work directory: " + str(w), file=sys.stderr)
if sys.argv[1] == "contribution":
    t = "def QPCP.Lemma.%s : Prop :=\\n  ∀ (n : ℕ), 0 < n → n ≤ 3 → n * n ≤ 9" % sys.argv[3]
    (w / "result" / "statement-preview.txt").write_text(t + "\\n")
    (w / "result" / "statement-preview.json").write_text(json.dumps({{"complete": True, "characters": len(t), "limit": 20000}}))
    print("ACCEPTED: lemma " + sys.argv[3]); sys.exit(0)
d, s = Path(sys.argv[3]).read_bytes(), Path(sys.argv[4]).read_bytes()
(w / "result" / "witness.json").write_text(json.dumps({{"kind": "witness", "ident": sys.argv[2], "verdict": "ACCEPTED",
    "reason": None, "witnessBlob": blob(d), "witnessSha256": hashlib.sha256(d).hexdigest(), "statementBlob": blob(s),
    "toolchain": {toolchain!r}, "mathlib": {mathlib!r}, "scriptsTree": {scripts_tree!r}}}))
print("ACCEPTED: witness " + sys.argv[2]); sys.exit(0)
""")
    sys.path.insert(0, str(ROOT / "scripts"))
    import maintainer_capture as mc  # noqa: E402
    code, _ = mc.capture(ROOT, PR, head, base, IDENT, witness_file, "synthetic-ci-operator", out, CAPTURE_ID,
                         work_root=spec_env["work"], elan_home=spec_env["elan"], _verifier=stub, _require_sandbox=False)
    print(f"capture (stand-in verifier): exit {code}")
else:
    print("command: " + " ".join(cmd))
    r = subprocess.run(cmd, cwd=str(ROOT), env=env, capture_output=True, text=True)
    print(f"capture: exit {r.returncode}\n{r.stdout.strip()}")
    if r.stderr.strip():
        print(r.stderr.strip()[-3000:])
    code = r.returncode
check("the runner captured the one-file proposal (both steps ACCEPTED, complete rendering)", code == 0)
if not (out / "capture.json").is_file():
    print(f"end to end: FAILED: {fails + 1} failure(s) (no capture.json)")
    sys.exit(1)
raw = (out / "capture.json").read_bytes()
cap = json.loads(raw)
print(f"capture.json sha256 {sha(raw)}")
for s in cap["steps"]:
    print(f"  step {s['step']}: exit {s['exit']}, verdict {s['verdict']!r}, argv {' '.join(s['argv'])}, "
          f"stdout {s['stdoutSha256']}, stderr {s['stderrSha256']}")

# 4. A record bound to it, with synthetic policy, registry, reviewer and approval fixtures.
gv = ar.GitView(ROOT)
REG_COMMIT, REG_BYTES = ns["MC_COMMIT"], ns["REG_MC_BYTES"]


class FixtureGit(ar.GitView):
    """The repository itself, plus the synthetic registry fixture served at a synthetic commit id."""

    def commit(self, c):
        return c == REG_COMMIT or super().commit(c)

    def on_history(self, c):
        return c == REG_COMMIT or super().on_history(c)

    def object_at(self, c, path):
        return ar.blob_id(REG_BYTES) if (c, path) == (REG_COMMIT, ar.REGISTRY) else super().object_at(c, path)

    def file_at(self, c, path):
        return REG_BYTES if (c, path) == (REG_COMMIT, ar.REGISTRY) else super().file_at(c, path)


rec, _, _ = ns["mc_world"]()
at = datetime.strptime(cap["at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
fmt = lambda t: t.strftime("%Y-%m-%dT%H:%M:%SZ")
wres = (out / "witness.json").read_bytes()
src = lemma.decode()
inputs = ar.inputs_of(src, lambda p: gv.file_at(base, p))
body = "Synthetic fixture approval (capture end-to-end test); not a review."
appr = json.dumps({"id": 777, "user": {"id": rec["reviewer"]["githubId"], "login": rec["reviewer"]["login"]},
                   "state": "APPROVED", "submitted_at": rec["review"]["submitted"], "commit_id": head, "body": body}).encode()
rec.update(pr=PR, head=head, base=base, inputs=inputs, toolchain=cap["trusted"]["toolchain"], mathlib=cap["trusted"]["mathlib"])
rec["statement"]["blob"] = ar.blob_id(lemma)
rec["checker"]["scripts"] = cap["trusted"]["checkerTree"]
rec["rendering"] = {"textSha256": sha(cap["rendering"]["text"]),
                    "capture": {"kind": "manual-capture", "id": CAPTURE_ID, "digest": sha(raw)}}
rec["witness"].update(blob=cap["witness"]["blob"], sha256=cap["witness"]["sha256"], statementBlob=ar.blob_id(lemma),
                      resultSha256=sha(wres))
rec["review"].update(bodySha256=sha(body), receiptSha256=sha(appr))
rec["reread"]["at"], rec["decided"] = fmt(at + timedelta(minutes=1)), fmt(at + timedelta(minutes=2))
program = next((row.split(":", 1)[1].strip() for row in src.splitlines() if row.strip().startswith("PROGRAM:")), "")
plain = next((row.split(":", 1)[1].strip() for row in src.splitlines() if row.strip().startswith("PLAIN:")), "")
actual = {"blob": ar.blob_id(lemma), "program": program, "plain": plain, "inputs": inputs}
evidence = {"capture.json": raw, "witness.json": wres, "approval.json": appr}
for p in sorted((out / "staged").iterdir()) + sorted((out / "steps").iterdir()):
    evidence[f"{p.parent.name}/{p.name}"] = p.read_bytes()
now = (at + timedelta(minutes=3)).replace(tzinfo=None)  # naive UTC, as the feed passes it


def assess(r=rec, e=evidence):
    return ar.assess(IDENT, r, ns["REG_MC"], actual=actual, ev=lambda n: e.get(n), git=FixtureGit(ROOT), now=now)


print(f"record problems (schema): {ar.record_problems(rec)}")
state, problems = assess()
print(f"assessor: {state} {problems}")
if STAND_IN:
    # The stand-in is not the trusted verifier, and the assessor says exactly that; the rest is checked by writing
    # the verifier's path as the trusted checker's (stand-in mode only; the real run binds the real command line).
    check("stand-in: the assessor refuses the stand-in verifier as not the trusted checker's (and nothing else)",
          state == "invalid" and len(problems) == 2 and all("trusted verifier" in x for x in problems), problems)
    for st_ in cap["steps"]:
        st_["argv"][2] = "{checker}/scripts/sandbox_verify.py"
    raw = json.dumps(cap, indent=1, sort_keys=True).encode()
    evidence["capture.json"] = raw
    rec["rendering"]["capture"]["digest"] = sha(raw)
    state, problems = assess()
    print(f"assessor (stand-in path written as the checker's): {state} {problems}")
check("the assessor finds the captured, bound record valid (synthetic policy, registry and reviewer)",
      state == "valid" and not ar.record_problems(rec), (state, problems))
view = ar.review_of(IDENT, rec, ns["REG_MC"], actual=actual, ev=evidence.get, git=FixtureGit(ROOT), now=now)
check("the display says the evidence was captured by hand on a pinned checker", view["reviewBasis"] == ar.BASIS_MANUAL,
      view.get("reviewBasis"))

# 5. Negative cases on the same capture.
e2 = dict(evidence, **{"steps/witness.stdout": evidence["steps/witness.stdout"] + b"tampered\n"})
st, pb = assess(e=e2)
check("negative: a tampered retained output is invalid", st == "invalid" and "recorded output" in " ".join(pb), (st, pb))
c2 = copy.deepcopy(cap)
c2["steps"][0]["argv"] = ["{python}", "-I", "{checker}/scripts/sandbox_verify.py", "--no-sandbox", "contribution", "lemma",
                          IDENT, f"{{stage}}/{IDENT}.lean"]
raw2 = json.dumps(c2).encode()
r2 = copy.deepcopy(rec)
r2["rendering"]["capture"]["digest"] = sha(raw2)
st, pb = assess(r2, dict(evidence, **{"capture.json": raw2}))
check("negative: a step run with another command (--no-sandbox) is invalid", st == "invalid" and "trusted verifier" in " ".join(pb),
      (st, pb))
link_head = child("120000", b"untrusted-link-target")
r = subprocess.run([sys.executable, "-I", str(ROOT / "scripts" / "maintainer_capture.py"), "plan", "--pr", str(PR), "--head",
                    link_head, "--base", base, "--ident", IDENT], cwd=str(ROOT), capture_output=True, text=True)
check("negative: a child adding the statement path as a symbolic link is refused by the runner",
      r.returncode == 1 and "symbolic link" in r.stdout, r.stdout)
r = subprocess.run(cmd[:-4] + ["--out", str(outer / "capture-tmp"), "--capture-id", "MC-L900901-2", "--work-root",
                               "/tmp/qpcp-capture-e2e"], cwd=str(ROOT), capture_output=True, text=True)
check("negative: a work root under /tmp is refused before anything runs",
      r.returncode == 1 and "/tmp" in r.stdout and not (outer / "capture-tmp").exists(), r.stdout)
check("the checkout is still clean (nothing from the proposal was checked out or written into it)",
      not git("status", "--porcelain", "--untracked-files=all") and git("rev-parse", "HEAD") == base)
print(f"end to end{' (stand-in verifier)' if STAND_IN else ''}: {'FAILED' if fails else 'passed'}: {fails} failure(s)")
sys.exit(1 if fails else 0)

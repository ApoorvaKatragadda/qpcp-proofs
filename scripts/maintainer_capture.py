#!/usr/bin/env python3
"""Manual capture of a maintainer-origin statement's evidence (agent-review pilot; prepared, not enabled).

    maintainer_capture.py capture --pr <n> --head <sha> --base <sha> --ident L<N> --witness <file>
                                  --operator <declared operator> --out <new folder> [--capture-id MC-L<N>-<k>]
    maintainer_capture.py plan    --pr <n> --head <sha> --base <sha> --ident L<N>   (checks only; runs nothing)

The `check` run prepares the statement preview only for an outside pull request. For a maintainer-origin
proposal this runner produces the same evidence by hand, on a pinned trusted checker, so that the record can bind
it as a `manual-capture` variant (scripts/agent_review.py; CAPTURE.md, "Maintainer-origin proposals"):

  1. Pinned trusted execution. It runs from a fresh, disposable clone whose checked-out commit IS the pull
     request's base (a main commit): that commit's scripts are the checker. The clone must be clean. The proposal
     head is fetched as objects only and never checked out; nothing from it runs (no script, workflow or
     dependency change).
  2. The one-file boundary. The head must differ from the base by exactly one added file,
     QPCP/Lemmas/<ident>.lean. Its bytes, and only those, are staged, together with the witness, which is a
     separate untrusted input outside the repository.
  3. Reuse of the existing verifier. `sandbox_verify.py contribution lemma` and `sandbox_verify.py witness` run
     in the clone, each in a new work folder, with an environment that carries no credential (only PATH, a
     fresh HOME and QPCP_WORK). The rendering is the verifier's own statement-preview, with its completeness
     metadata; it is never written by an agent.
  4. capture.json records the capture id, operator, time, the repository, pull request, head and base, the
     trusted revision and its scripts tree, the toolchain and Mathlib, the staged blobs, the witness digests,
     every command with its exit status and output digest, the rendering and its completeness, and the witness
     result's digest. Local execution metadata is kept apart from CI metadata: this file names no CI run.

Any failure, incomplete output or inconsistent binding is written down and the exit status is non-zero; the
assessor holds or rejects such a capture. Linux with bubblewrap is required, as for every sandboxed step.
This module calls no API, holds no credential, posts nothing and never merges.
"""

import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPOSITORY = "qpcpconjecture/qpcp-proofs"
CAPTURE_SCHEMA = "qpcp-agent-review-manual-capture/1"
CAPTURE_ID = re.compile(r"MC-L\d{1,9}-\d{1,4}")
SHA1 = re.compile(r"[0-9a-f]{40}")
CREDENTIAL_VARS = re.compile(r"(TOKEN|SECRET|PASSWORD|CREDENTIAL|_KEY|^GH_|^GITHUB_|SSH_AUTH_SOCK)", re.I)


class Refused(Exception):
    pass


def blob_id(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def sha256(data):
    return hashlib.sha256(data if isinstance(data, bytes) else data.encode("utf-8")).hexdigest()


def git(root, *args, binary=False):
    r = subprocess.run(["git", "-C", str(root), *args], capture_output=True)
    if r.returncode != 0:
        return None
    return r.stdout if binary else r.stdout.decode("utf-8", "replace").strip()


def clean_env(home, work):
    """The environment of a verification step: no credential, no inherited configuration."""
    return {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": str(home), "QPCP_WORK": str(work),
            "LANG": "C.UTF-8"}


def boundary(root, pr, head, base, ident):
    """Problems with the inputs, before anything runs: the pinned checkout, the one-file boundary, the ids."""
    out = []
    if not re.fullmatch(r"L\d{1,9}", ident or ""):
        out.append("the statement id must be L<N>")
    if not (isinstance(pr, int) and pr > 0):
        out.append("the pull request number must be positive")
    if not (SHA1.fullmatch(head or "") and SHA1.fullmatch(base or "")):
        return out + ["head and base must be full commit ids"]
    if git(root, "rev-parse", "HEAD") != base:
        out.append("the trusted checkout is not the pull request's base: check out exactly the base commit")
    if git(root, "status", "--porcelain", "--untracked-files=all"):
        out.append("the trusted checkout is not clean: use a fresh disposable clone")
    if git(root, "cat-file", "-e", f"{head}^{{commit}}") is None:
        return out + ["the head commit is not present: fetch the pull request head as objects first"]
    names = git(root, "diff", "--no-renames", "--name-status", base, head)
    want = f"A\tQPCP/Lemmas/{ident}.lean"
    if names != want:
        out.append(f"the head must differ from the base by exactly one added file, QPCP/Lemmas/{ident}.lean "
                   f"(found: {(names or 'nothing').splitlines()[:5]})")
    return out


def run_step(name, argv, cwd, home, work):
    r = subprocess.run(argv, cwd=str(cwd), env=clean_env(home, work), capture_output=True)
    return {"step": name, "argv": [Path(a).name if os.path.isabs(a) else a for a in argv], "exit": r.returncode,
            "stdoutSha256": sha256(r.stdout), "stderrSha256": sha256(r.stderr),
            "lastLine": r.stdout.decode("utf-8", "replace").strip().splitlines()[-1:] or [""]}, r


def capture(root, pr, head, base, ident, witness_path, operator, out, capture_id, now=None, _verifier=None,
            _require_sandbox=True):
    """Run the capture; return (exit status, capture dict). Writes `out`/capture.json and the retained files.
    `_verifier` and `_require_sandbox` exist for the tests only (a stand-in verifier with no Lean); the command line
    never sets them, so a real capture always runs the trusted checkout's own sandbox_verify.py under bubblewrap."""
    problems = boundary(root, pr, head, base, ident)
    if not (isinstance(operator, str) and operator.strip()):
        problems.append("the capturing operator must be named")
    if not CAPTURE_ID.fullmatch(capture_id or "") or not capture_id.startswith(f"MC-{ident}-"):
        problems.append("the capture id must be MC-<statement>-<k>")
    wp = Path(witness_path)
    if not (wp.is_file() and not wp.is_symlink()):
        problems.append("the witness must be a regular file")
    out = Path(out)
    if out.exists():
        problems.append("the output folder must not exist yet")
    if problems:
        raise Refused("; ".join(problems))
    if _require_sandbox and (platform.system() != "Linux" or shutil.which("bwrap") is None):
        raise Refused("Linux with bubblewrap is required: the sandboxed verifier is the only verifier used")
    lemma = git(root, "show", f"{head}:QPCP/Lemmas/{ident}.lean", binary=True)
    witness = wp.read_bytes()
    out.mkdir(parents=True)
    stage = Path(tempfile.mkdtemp(prefix="qpcp-capture-stage-"))
    home = Path(tempfile.mkdtemp(prefix="qpcp-capture-home-"))
    (stage / f"{ident}.lean").write_bytes(lemma)
    (stage / f"{ident}.witness.lean").write_bytes(witness)
    steps, results = [], {}
    py = [sys.executable, "-I", str(_verifier or Path(root) / "scripts" / "sandbox_verify.py")]
    w1 = Path(tempfile.mkdtemp(prefix="qpcp-capture-")) / "statement"
    s1, _ = run_step("statement", py + ["contribution", "lemma", ident, str(stage / f"{ident}.lean")], root, home, w1)
    steps.append(s1)
    w2 = Path(tempfile.mkdtemp(prefix="qpcp-capture-")) / "witness"
    s2, _ = run_step("witness", py + ["witness", ident, str(stage / f"{ident}.witness.lean"), str(stage / f"{ident}.lean")],
                     root, home, w2)
    steps.append(s2)
    text_file, meta_file, wres_file = w1 / "result" / "statement-preview.txt", w1 / "result" / "statement-preview.json", w2 / "result" / "witness.json"
    text = text_file.read_text(encoding="utf-8").rstrip("\n") if text_file.is_file() else None
    try:
        meta = json.loads(meta_file.read_text()) if meta_file.is_file() else {}
    except ValueError:
        meta = {}
    wres = wres_file.read_bytes() if wres_file.is_file() else None
    if wres is not None:
        (out / "witness.json").write_bytes(wres)
    for w, tag in ((w1, "statement"), (w2, "witness")):
        if (w / "logs").is_dir():
            shutil.copytree(w / "logs", out / f"logs-{tag}")
    when = now or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    manifest = git(root, "show", f"{base}:lake-manifest.json", binary=True) or b""
    try:
        mathlib = next(p["rev"] for p in json.loads(manifest)["packages"] if p.get("name") == "mathlib")
    except (ValueError, KeyError, StopIteration):
        mathlib = None
    cap = {
        "schema": CAPTURE_SCHEMA, "kind": "manual-capture", "id": capture_id, "operator": operator, "at": when,
        "repository": REPOSITORY, "pr": pr, "head": head, "base": base,
        "trusted": {"revision": base, "checkerTree": git(root, "rev-parse", f"{base}:scripts"),
                    "toolchain": (git(root, "show", f"{base}:lean-toolchain") or "").strip(), "mathlib": mathlib},
        "staged": [{"path": f"QPCP/Lemmas/{ident}.lean", "blob": blob_id(lemma), "sha256": sha256(lemma)}],
        "witness": {"blob": blob_id(witness), "sha256": sha256(witness)},
        "steps": steps,
        "rendering": {"ident": ident, "text": text, "complete": meta.get("complete") is True and text is not None
                      and meta.get("characters") == len(text), "characters": len(text) if text is not None else None,
                      "limit": meta.get("limit")},
        "witnessResultSha256": sha256(wres) if wres is not None else None,
        "ci": None,  # local execution only: the record names the pull request's own CI run separately
    }
    (out / "capture.json").write_text(json.dumps(cap, indent=1, sort_keys=True) + "\n")
    ok = all(s["exit"] == 0 for s in steps) and cap["rendering"]["complete"] and wres is not None
    return (0 if ok else 1), cap


def main(argv):
    args = argv[1:]
    if not args or args[0] not in ("capture", "plan"):
        print(__doc__)
        return 2
    opts, i = {}, 1
    while i < len(args):
        if args[i].startswith("--") and i + 1 < len(args):
            opts[args[i][2:]] = args[i + 1]
            i += 2
        else:
            print(__doc__)
            return 2
    try:
        pr = int(opts.get("pr", "0"))
    except ValueError:
        pr = 0
    if args[0] == "plan":
        p = boundary(ROOT, pr, opts.get("head"), opts.get("base"), opts.get("ident"))
        for x in p:
            print(f"PROBLEM: {x}")
        print("READY (nothing was run)" if not p else f"REFUSED: {len(p)} problem(s)")
        return 0 if not p else 1
    try:
        code, cap = capture(ROOT, pr, opts.get("head"), opts.get("base"), opts.get("ident"), opts.get("witness", ""),
                            opts.get("operator"), opts.get("out", ""), opts.get("capture-id"))
    except Refused as e:
        print(f"REFUSED: {e}")
        return 1
    print(("CAPTURED" if code == 0 else "CAPTURE FAILED (kept for the record; the assessor holds or rejects it)")
          + f": {cap['id']}")
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv))

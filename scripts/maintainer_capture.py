#!/usr/bin/env python3
"""Manual capture of a maintainer-origin statement's evidence (agent-review pilot; prepared, not enabled).

    maintainer_capture.py capture --pr <n> --head <sha> --base <sha> --ident L<N> --witness <file>
                                  --operator <declared operator> --out <new folder> --capture-id MC-L<N>-<k>
                                  [--work-root <folder>] [--elan-home <folder>]
    maintainer_capture.py plan    --pr <n> --head <sha> --base <sha> --ident L<N>   (checks only; runs nothing)

The work root (where each capture gets fresh folders of its own) is --work-root if given, else $RUNNER_TEMP/qpcp-capture
when $RUNNER_TEMP is set (CI), else $XDG_CACHE_HOME/qpcp-capture, else ~/.cache/qpcp-capture. It must be outside /tmp
(the sandbox replaces /tmp, so the verifier refuses work there), outside the trusted checkout, a real folder owned by
the operator and writable by no one else. The retained logs carry these paths: choose one without a personal name
before publishing a capture.

The pinned toolchain is found through elan's toolchain folder, not through the operator's PATH: the base commit's
lean-toolchain (for example leanprover/lean4:v4.36.0) names <elan home>/toolchains/leanprover--lean4---v4.36.0/bin,
which must hold lake and lean. The elan home is --elan-home if given, else $ELAN_HOME, else ~/.elan. Each verifier step
then gets PATH=<that bin>:/usr/bin:/bin and a fresh HOME of its own.

The `check` run prepares the statement preview only for an outside pull request. For a maintainer-origin
proposal this runner produces the same evidence by hand, on a pinned trusted checker, so that the record can bind
it as a `manual-capture` variant (scripts/agent_review.py; CAPTURE.md, "Maintainer-origin proposals"):

  1. Pinned trusted execution. It runs from a fresh, disposable clone whose checked-out commit IS the pull
     request's base (a main commit): that commit's scripts are the checker. The clone must be clean. The proposal
     head is fetched as objects only and never checked out; nothing from it runs (no script, workflow or
     dependency change).
  2. The one-file boundary. The head must differ from the base by exactly one added file,
     QPCP/Lemmas/<ident>.lean, which must be a regular-file blob (Git mode 100644: no symbolic link, executable,
     submodule or other mode) of at most MAX_BYTES bytes of UTF-8. Its bytes, and only those, are staged, together
     with the witness, which is a separate untrusted input outside the repository.
  3. Reuse of the existing verifier. `sandbox_verify.py contribution lemma` and `sandbox_verify.py witness` run
     in the clone, each in a new work folder under the validated work root, with an environment that carries no
     credential (only PATH, naming the pinned toolchain, a fresh HOME, QPCP_WORK and LANG). The rendering is the verifier's own statement-preview, with its completeness
     metadata; it is never written by an agent.
  4. capture.json records the capture id, operator, time, the repository, pull request, head and base, the
     trusted revision and its scripts tree, the toolchain and Mathlib, the staged blobs, the witness digests,
     every command (its arguments written against named roots, {python}, {checker} and {stage}, never a host path)
     with its integer exit status, verdict line and output digests, the rendering and its completeness, and the
     witness result's digest. The output folder retains the bytes behind every recorded digest: staged/ (the
     statement and the witness), steps/<step>.stdout and steps/<step>.stderr, and witness.json. Local execution
     metadata is kept apart from CI metadata: this file names no CI run.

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
import stat as _stat
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPOSITORY = "qpcpconjecture/qpcp-proofs"
CAPTURE_SCHEMA = "qpcp-agent-review-manual-capture/2"
CAPTURE_ID = re.compile(r"MC-L\d{1,9}-\d{1,4}")
SHA1 = re.compile(r"[0-9a-f]{40}")
CREDENTIAL_VARS = re.compile(r"(TOKEN|SECRET|PASSWORD|CREDENTIAL|_KEY|^GH_|^GITHUB_|SSH_AUTH_SOCK)", re.I)
MAX_BYTES = 200_000            # equal to check.MAX_BYTES (tested): the largest contribution file
REGULAR_MODE = "100644"        # the only Git mode a contributed file may have (as check.REGULAR_MODE)
SANDBOX_REPLACED = ("/tmp", "/private/tmp")   # the sandbox mounts a fresh /tmp; work there is refused
VERDICT = re.compile(r"^(ACCEPTED|REJECTED|FAULT)\b")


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


def clean_env(home, work, toolchain_bin):
    """The environment of a verification step: no credential, no inherited configuration. PATH is defined, not
    inherited: the pinned toolchain's own bin folder, then the system's."""
    return {"PATH": f"{toolchain_bin}:/usr/bin:/bin", "HOME": str(home), "QPCP_WORK": str(work), "LANG": "C.UTF-8"}


def under_tmp(path):
    p = str(path)
    return any(p == t or p.startswith(t + "/") for t in SANDBOX_REPLACED)


def default_work_root(environ=None):
    """The work root when none is given: $RUNNER_TEMP/qpcp-capture in CI, else the user's cache folder."""
    e = os.environ if environ is None else environ
    if e.get("RUNNER_TEMP"):
        return Path(e["RUNNER_TEMP"]) / "qpcp-capture"
    cache = e.get("XDG_CACHE_HOME") or str(Path(e.get("HOME") or Path.home()) / ".cache")
    return Path(cache) / "qpcp-capture"


def work_root_problems(root, trusted):
    """Problems with a work root: it must be an absolute, real folder outside /tmp and outside the trusted checkout,
    owned by this user and writable by no one else. (An empty list: usable.)"""
    p = Path(root)
    if not p.is_absolute():
        return ["the work root must be an absolute path"]
    if under_tmp(p) or under_tmp(p.resolve()):
        return ["the work root must not be under /tmp, which the sandbox replaces (the verifier refuses work there)"]
    try:
        st = os.lstat(p)
    except OSError:
        return ["the work root does not exist"]
    if _stat.S_ISLNK(st.st_mode) or not _stat.S_ISDIR(st.st_mode):
        return ["the work root must be a real folder, not a symbolic link or a file"]
    out = []
    if st.st_uid != os.getuid():
        out.append("the work root must be owned by the user running the capture")
    if st.st_mode & 0o022:
        out.append("the work root must not be writable by the group or by others")
    t = Path(trusted).resolve()
    if p.resolve() == t or t in p.resolve().parents:
        out.append("the work root must be outside the trusted checkout")
    return out


def prepare_work_root(root, trusted, given):
    """Validate the work root, creating the default one (mode 0700) when absent; raise Refused if unusable."""
    p = Path(root)
    if not given and p.is_absolute() and not under_tmp(p) and not os.path.lexists(p):
        p.mkdir(parents=True, mode=0o700)
    problems = work_root_problems(p, trusted)
    if problems:
        raise Refused("; ".join(problems))
    return p


def fresh_child(parent, prefix):
    """A new folder of this capture's own: created, owned by this user, mode 0700, and empty."""
    d = Path(tempfile.mkdtemp(prefix=prefix, dir=str(parent)))
    st = os.lstat(d)
    if st.st_uid != os.getuid() or (st.st_mode & 0o777) != 0o700 or any(d.iterdir()):
        raise Refused(f"the fresh work folder {d.name} is not this user's own, private and empty")
    return d


def toolchain_dir_name(toolchain):
    """elan's folder name for a toolchain: leanprover/lean4:v4.36.0 -> leanprover--lean4---v4.36.0."""
    return toolchain.replace("/", "--").replace(":", "---")


def toolchain_bin(toolchain, elan_home=None):
    """The pinned toolchain's bin folder, from elan's toolchain folder; raise Refused if it is not installed."""
    if not re.fullmatch(r"[A-Za-z0-9._-]+/[A-Za-z0-9._-]+:[A-Za-z0-9._-]+", toolchain or ""):
        raise Refused(f"the base's lean-toolchain is not a pinned toolchain name: {toolchain!r}")
    home = Path(elan_home or os.environ.get("ELAN_HOME") or Path.home() / ".elan")
    b = home / "toolchains" / toolchain_dir_name(toolchain) / "bin"
    for tool in ("lake", "lean"):
        if not (b / tool).is_file() or not os.access(b / tool, os.X_OK):
            raise Refused(f"the pinned toolchain {toolchain} is not installed under the elan home "
                          f"(no executable {tool} in toolchains/{toolchain_dir_name(toolchain)}/bin); "
                          "install it (for example: lake exe cache get in the trusted checkout) and retry")
    return b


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
    path = f"QPCP/Lemmas/{ident}.lean"
    raw = (git(root, "diff", "--no-renames", "--no-abbrev", "--raw", base, head) or "").splitlines()
    m = re.fullmatch(r":000000 (\d{6}) 0{40} ([0-9a-f]{40}) A\t(.+)", raw[0]) if len(raw) == 1 else None
    if not (m and m.group(3) == path):
        out.append(f"the head must differ from the base by exactly one added file, {path} "
                   f"(found: {[x.split(chr(9))[-1] for x in raw][:5] or 'nothing'})")
        return out
    mode, blob = m.group(1), m.group(2)
    if mode != REGULAR_MODE or git(root, "cat-file", "-t", blob) != "blob":
        what = {"120000": "a symbolic link", "100755": "an executable file", "160000": "a submodule"}.get(mode, f"Git mode {mode}")
        out.append(f"{path} is {what}; a contributed statement must be a regular file (Git mode {REGULAR_MODE})")
        return out
    size = git(root, "cat-file", "-s", blob)
    if not (size and size.isdigit() and int(size) <= MAX_BYTES):
        out.append(f"{path} is larger than {MAX_BYTES} bytes")
        return out
    try:
        (git(root, "cat-file", "blob", blob, binary=True) or b"").decode("utf-8")
    except UnicodeDecodeError:
        out.append(f"{path} is not valid UTF-8")
    return out


def staged_blob(root, head, ident):
    """The blob id of the one added statement file at the head (after boundary() has passed)."""
    return git(root, "rev-parse", f"{head}:QPCP/Lemmas/{ident}.lean")


def canonical_argv(argv, roots):
    """The arguments with each named root ({python}, {checker}, {stage}) written by name, never as a host path."""
    out = []
    for a in argv:
        for name, path in roots:
            if a == path or a.startswith(path + "/"):
                a = "{" + name + "}" + a[len(path):]
                break
        out.append(a)
    return out


def verdict_of(stdout):
    """The verifier's last verdict line (ACCEPTED, REJECTED or FAULT), or "" (bounded)."""
    lines = [x for x in stdout.decode("utf-8", "replace").splitlines() if VERDICT.match(x)]
    return lines[-1][:1000] if lines else ""


def run_step(name, argv, cwd, env, roots, out):
    """Run one verifier step; retain its full output under out/steps/ and record its digests."""
    r = subprocess.run(argv, cwd=str(cwd), env=env, capture_output=True)
    steps = out / "steps"
    steps.mkdir(exist_ok=True)
    (steps / f"{name}.stdout").write_bytes(r.stdout)
    (steps / f"{name}.stderr").write_bytes(r.stderr)
    return {"step": name, "argv": canonical_argv([str(a) for a in argv], roots), "exit": r.returncode,
            "verdict": verdict_of(r.stdout), "stdoutSha256": sha256(r.stdout), "stderrSha256": sha256(r.stderr)}


def capture(root, pr, head, base, ident, witness_path, operator, out, capture_id, now=None, work_root=None,
            elan_home=None, _verifier=None, _require_sandbox=True):
    """Run the capture; return (exit status, capture dict). Writes `out`/capture.json and the retained files.
    `_verifier` and `_require_sandbox` exist for the tests only (a stand-in verifier with no Lean); the command line
    never sets them, so a real capture always runs the trusted checkout's own sandbox_verify.py under bubblewrap."""
    problems = boundary(root, pr, head, base, ident)
    if not (isinstance(operator, str) and operator.strip() and len(operator) <= 200):
        problems.append("the capturing operator must be named (at most 200 characters)")
    if not CAPTURE_ID.fullmatch(capture_id or "") or not capture_id.startswith(f"MC-{ident}-"):
        problems.append("the capture id must be MC-<statement>-<k>")
    wp = Path(witness_path)
    if not (wp.is_file() and not wp.is_symlink()):
        problems.append("the witness must be a regular file")
    elif wp.stat().st_size > MAX_BYTES:
        problems.append(f"the witness is larger than {MAX_BYTES} bytes")
    out = Path(out)
    if out.exists():
        problems.append("the output folder must not exist yet")
    if work_root is not None:
        problems += work_root_problems(Path(work_root), root)
    if problems:
        raise Refused("; ".join(problems))
    if _require_sandbox and (platform.system() != "Linux" or shutil.which("bwrap") is None):
        raise Refused("Linux with bubblewrap is required: the sandboxed verifier is the only verifier used")
    toolchain = (git(root, "show", f"{base}:lean-toolchain") or "").strip()
    tbin = toolchain_bin(toolchain, elan_home)
    wroot = prepare_work_root(work_root or default_work_root(), root, given=work_root is not None)
    lemma = git(root, "cat-file", "blob", staged_blob(root, head, ident), binary=True)
    witness = wp.read_bytes()
    out.mkdir(parents=True)
    mine = fresh_child(wroot, f"{capture_id}-")
    stage, home = mine / "stage", mine / "home"
    stage.mkdir(mode=0o700)
    home.mkdir(mode=0o700)
    (stage / f"{ident}.lean").write_bytes(lemma)
    (stage / f"{ident}.witness.lean").write_bytes(witness)
    (out / "staged").mkdir()
    (out / "staged" / f"{ident}.lean").write_bytes(lemma)
    (out / "staged" / f"{ident}.witness.lean").write_bytes(witness)
    verifier = Path(_verifier or Path(root) / "scripts" / "sandbox_verify.py")
    roots = (("python", sys.executable), ("checker", str(Path(root))), ("stage", str(stage)))
    py = [sys.executable, "-I", str(verifier)]
    steps = []
    w1, w2 = mine / "statement", mine / "witness"
    steps.append(run_step("statement", py + ["contribution", "lemma", ident, str(stage / f"{ident}.lean")], root,
                          clean_env(home, w1, tbin), roots, out))
    steps.append(run_step("witness", py + ["witness", ident, str(stage / f"{ident}.witness.lean"), str(stage / f"{ident}.lean")],
                          root, clean_env(home, w2, tbin), roots, out))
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
                    "toolchain": toolchain, "mathlib": mathlib},
        "interpreter": platform.python_version(),
        "staged": [{"path": f"QPCP/Lemmas/{ident}.lean", "mode": REGULAR_MODE, "blob": blob_id(lemma), "sha256": sha256(lemma)}],
        "witness": {"blob": blob_id(witness), "sha256": sha256(witness)},
        "steps": steps,
        "rendering": {"ident": ident, "text": text, "complete": meta.get("complete") is True and text is not None
                      and meta.get("characters") == len(text), "characters": len(text) if text is not None else None,
                      "limit": meta.get("limit")},
        "witnessResultSha256": sha256(wres) if wres is not None else None,
        "ci": None,  # local execution only: the record names the pull request's own CI run separately
    }
    (out / "capture.json").write_text(json.dumps(cap, indent=1, sort_keys=True) + "\n")
    ok = (all(s["exit"] == 0 and s["verdict"].startswith("ACCEPTED") for s in steps) and cap["rendering"]["complete"]
          and wres is not None)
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
                            opts.get("operator"), opts.get("out", ""), opts.get("capture-id"),
                            work_root=opts.get("work-root"), elan_home=opts.get("elan-home"))
    except Refused as e:
        print(f"REFUSED: {e}")
        return 1
    print(("CAPTURED" if code == 0 else "CAPTURE FAILED (kept for the record; the assessor holds or rejects it)")
          + f": {cap['id']}")
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv))

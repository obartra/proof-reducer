"""Standalone Linux verifier for deletion-only Lean 4.36 projects."""
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import tempfile
import time

PIN = "leanprover/lean4:v4.36.0"
REVISION = "611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9"
AXIOMS = ["Classical.choice", "Quot.sound", "propext"]
BUILTINS = """Nat.add Nat.sub Nat.mul Nat.pow Nat.gcd Nat.div Nat.mod Nat.beq Nat.ble
Nat.land Nat.lor Nat.xor Nat.shiftLeft Nat.shiftRight String.ofList Char.ofNat List
eagerReduce Nat String String.mk Char optParam autoParam semiOutParam outParam
Quot Quot.mk Quot.lift Quot.ind""".split()


def require(ok, why):
    if not ok:
        raise ValueError(why)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def run(root, *cmd, output=None, capture=False):
    print("+", shlex.join(map(str, cmd)), flush=True)
    started = time.monotonic()
    p = subprocess.run(cmd, cwd=root, stdout=subprocess.PIPE if capture else output,
                       check=True, env=dict(os.environ, GIT_TERMINAL_PROMPT="0"))
    print(f"exit 0, {time.monotonic()-started:.2f}s", flush=True)
    if capture:
        return p.stdout.decode().strip()


def git(root, *args):
    return run(root, "git", *args, capture=True)


def valid_path(value):
    return value == "." or all(re.fullmatch(r"[\w-][\w.-]*", part) for part in value.split("/"))


def validate(spec):
    require(re.fullmatch(r"https://github\.com/[\w-]+/[\w.-]+", spec["repo"]), "invalid repository")
    require(re.fullmatch("[0-9a-f]{40}", spec["commit"]), "full commit required")
    require(valid_path(spec["subdir"]), "invalid project directory")
    require(spec["toolchain"] == PIN, "unsupported pin")
    groups = spec["targets"]
    require(isinstance(groups, dict) and groups, "empty target list")
    seen = set()
    for module, names in groups.items():
        require(isinstance(names, list) and names, "missing theorem names")
        for value in [module, *names]:
            require(re.fullmatch(r"[\w'!?]+(?:\.[\w'!?]+)*", value), "invalid Lean name")
        require(len(set(names)) == len(names) and not seen.intersection(names), "duplicate target")
        seen.update(names)
    require(spec["definition_names"] == [] and spec["permitted_axioms"] == AXIOMS, "configuration mismatch")


def integrity(bundle):
    hashes = json.loads((bundle / "sha256.json").read_text())
    files = {"project.json", "deletions.patch", "lean-toolchain", "lake-manifest.json", "verify.py", "verify.sh"}
    require(set(hashes) == files, "missing or unexpected hash")
    require({p.name for p in bundle.iterdir()} == files | {"sha256.json"}, "unexpected bundle inventory")
    for name in files | {"sha256.json"}:
        require((bundle / name).is_file() and not (bundle / name).is_symlink(), "unsafe file")
    patch = (bundle / "deletions.patch").read_bytes()
    require(not re.search(rb"(?m)^\+(?!\+\+ b/)", patch), "patch adds text")
    for name in sorted(files):
        require(sha(bundle / name) == hashes[name], "hash mismatch: " + name)
    spec = json.loads((bundle / "project.json").read_text())
    validate(spec)
    return spec


def pinned(root, spec, tree):
    require(git(root, "rev-parse", "HEAD") == spec["commit"], "unexpected source commit")
    require(git(root, "write-tree") == tree, "index differs from expected tree")
    git(root, "diff", "--quiet", "--no-ext-diff", "--")
    require(not git(root, "ls-files", "--others", "--exclude-standard"), "untracked project input")
    project = root / spec["subdir"]
    for name in ("lake-manifest.json", "lean-toolchain"):
        require(sha(project / name) == spec["pins"][name], "changed pin: " + name)


def apply(root, spec, patch):
    # --index requires both the worktree and Git blobs to match the patch.
    git(root, "apply", "--index", "--whitespace=nowarn", str(patch.resolve()))
    rows = git(root, "diff", "--cached", "--raw", "--no-renames", "--no-abbrev").splitlines()
    require(rows, "empty patch")
    prefix = "" if spec["subdir"] == "." else spec["subdir"] + "/"
    for row in rows:
        meta, name = row.split("\t")
        old_mode, new_mode, old, new, status = meta.split()
        require(old_mode == ":100644" and new_mode == "100644" and status == "M"
                and name.startswith(prefix) and name.endswith(".lean") and valid_path(name),
                "only edits to tracked Lean sources allowed")
        def lines(blob):
            return subprocess.check_output(["git", "cat-file", "blob", blob], cwd=root).splitlines(True)
        before, after = lines(old), lines(new)
        source = iter(before)
        require(len(after) < len(before) and all(line in source for line in after), "patch adds text")
    return git(root, "write-tree")


def fetch(work, spec):
    original, reduced = work / "original", work / "reduced"
    original.mkdir()
    git(original, "init", "-q")
    git(original, "remote", "add", "origin", spec["repo"])
    git(original, "remote", "set-url", "--push", "origin", "disabled://read-only")
    git(original, "fetch", "--depth=1", "--no-tags", "origin", spec["commit"])
    require(git(original, "rev-parse", "FETCH_HEAD") == spec["commit"], "wrong fetch")
    git(original, "checkout", "--detach", "FETCH_HEAD")
    git(original, "worktree", "add", "--detach", str(reduced), spec["commit"])
    return original, reduced


def dependencies(project):
    manifest = json.loads((project / "lake-manifest.json").read_text())
    require(manifest["packagesDir"] == ".lake/packages", "unsupported package layout")
    for pkg in manifest["packages"]:
        require(pkg["type"] == "git" and re.fullmatch("[0-9a-f]{40}", pkg["rev"])
                and re.fullmatch(r"[\w-]+", pkg["name"]), "unpinned dependency")
        path = project / ".lake/packages" / pkg["name"]
        require(git(path, "rev-parse", "HEAD") == pkg["rev"], "dependency revision mismatch")
        git(path, "diff", "--quiet", "HEAD", "--")


def build(root, spec, tree):
    project = root / spec["subdir"]
    pinned(root, spec, tree)
    require((project / "lean-toolchain").read_text().strip() == PIN and
            run(project, "lean", "--githash", capture=True) == REVISION, "wrong compiler")
    require(not (project / ".lake").exists(), "expected fresh build")
    packages = json.loads((project / "lake-manifest.json").read_text())["packages"]
    if any(p["name"] == "mathlib" for p in packages):
        run(project, "lake", "exe", "cache", "get")
    run(project, "lake", "build", *["+" + m for m in spec["targets"]])
    dependencies(project)
    pinned(root, spec, tree)


def export(project, module, names, dest):
    with dest.open("xb") as f:
        run(project, "lake", "env", "leanexport", module, "--", *names, *AXIOMS, *BUILTINS, output=f)
    require(dest.stat().st_size, "empty export")
    return sha(dest)


def compare(work, project, module, names, challenge, solution):
    config = work / "comparator.json"
    config.write_text(json.dumps(dict(challenge_module=module, solution_module=module,
                                      theorem_names=names, definition_names=[], permitted_axioms=AXIOMS)))
    cmd = ["lake", "comparator", "--config", str(config), "--challenge-from-export",
           str(challenge), "--solution-from-export", str(solution)]
    result = subprocess.run(cmd, cwd=project, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    print(shlex.join(cmd), "exit", result.returncode, result.stdout, flush=True)
    return result


def verify(bundle):
    spec = integrity(bundle)
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp).resolve()
        original, reduced = fetch(work, spec)
        tree = git(original, "rev-parse", spec["commit"] + "^{tree}")
        require(tree == spec["source_tree"], "challenge source tree mismatch")
        pinned(original, spec, tree)
        pinned(reduced, spec, tree)
        for name in spec["pins"]:
            require(name in ("lake-manifest.json", "lean-toolchain") and sha(bundle / name) == spec["pins"][name],
                    "pin mismatch")
        build(original, spec, tree)
        references = {}
        for i, (module, names) in enumerate(spec["targets"].items()):
            path = work / f"challenge-{i}.jsonl"
            pinned(original, spec, tree)
            digest = export(original / spec["subdir"], module, names, path)
            pinned(original, spec, tree)
            dependencies(original / spec["subdir"])
            references[module] = (path, digest)
            print("CHALLENGE", spec["commit"], tree, module, digest, flush=True)
        edited = apply(reduced, spec, bundle / "deletions.patch")
        require(edited == spec["output_tree"], "reduced tree mismatch")
        build(reduced, spec, edited)
        project = reduced / spec["subdir"]
        for i, (module, names) in enumerate(spec["targets"].items()):
            solution = work / f"solution-{i}.jsonl"
            output_hash = export(project, module, names, solution)
            run(project, "lake", "env", "leanchecker", "--from-export", str(solution))
            challenge, expected = references[module]
            pinned(original, spec, tree)
            pinned(reduced, spec, edited)
            dependencies(project)
            require(sha(challenge) == expected and sha(solution) == output_hash, "export changed")
            result = compare(work, project, module, names, challenge, solution)
            require(result.returncode == 0 and "Your solution is okay!" in result.stdout, "Comparator failed")
            print("ACCEPT", module, names, output_hash, flush=True)


if __name__ == "__main__":
    try:
        verify(Path(__file__).resolve().parent)
    except (OSError, ValueError, TypeError, KeyError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc))

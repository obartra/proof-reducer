"""Require the fixture changes to build and then fail for the stated reason."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from stage1.project_verify import (apply, compare, export, fetch, git, integrity,
                                   pinned, require, run, sha)

ROOT = Path(__file__).resolve().parent / "project-demo"
CASES = {
    "structure": ("Types", "Types", "value : Nat", "value : Int", "Example.Box.mk"),
    "inductive": ("Results", "Types", "| right", "| right\n  | middle", "Example.Mode"),
    # Lean 4.36 compiles the recursive equations into this worker.
    "recursive": ("Results", "Results", "| 0 => 0", "| 0 => 3", "Example.steps._f"),
    "instance": ("Results", "Types", "⟨⟨1⟩⟩", "⟨⟨2⟩⟩", "Example.boxDefault"),
    "statement": ("Types", "Types", "b = b := rfl", "True := True.intro",
                  "Challenge and solution theorem statement do not match: 'Example.box_refl'"),
    "axiom": ("Types", "Types", "theorem box_refl (b : Box) : b = b := rfl",
              "axiom extra (b : Box) : b = b\ntheorem box_refl (b : Box) : b = b := extra b",
              "Illegal axiom detected: 'Example.extra'"),
    "sorry": ("Types", "Types", "b = b := rfl", "b = b := by sorry",
              "Illegal axiom detected: 'sorryAx'"),
}


def exercise(work):
    spec = integrity(ROOT)
    original, reduced = fetch(work, spec)
    pinned(original, spec, spec["source_tree"])
    require(apply(reduced, spec, ROOT / "deletions.patch") == spec["output_tree"], "fixture patch")
    base = original / spec["subdir"]
    run(base, "lake", "build")
    references = {}
    for module, names in spec["targets"].items():
        ref = work / (module + ".jsonl")
        references[module] = (ref, export(base, module, names, ref))
    pinned(original, spec, spec["source_tree"])
    for case, (module, file, old, new, reason) in CASES.items():
        print("CASE", case, flush=True)
        dest = work / case
        shutil.copytree(reduced / spec["subdir"], dest)
        path = dest / (file + ".lean")
        text = path.read_text()
        require(text.count(old) == 1, "mutation does not apply")
        path.write_text(text.replace(old, new))
        run(dest, "lake", "build")
        names = spec["targets"][module]
        solution = work / (case + ".jsonl")
        export(dest, module, names, solution)
        ref, digest = references[module]
        require(sha(ref) == digest, "challenge changed")
        result = compare(work, dest, module, names, ref, solution)
        if result.returncode == 0:
            raise SystemExit("STOP: tampered case accepted: " + case)
        if reason.startswith("Example."):
            reason = f"Const does not match between challenge and target '{reason}'"
        require(result.returncode == 1 and reason in result.stdout, "unexpected rejection: " + case)
    # A dirty but buildable original must never supply a reference export.
    with (base / "Results.lean").open("a") as f:
        f.write("\n-- changed original\n")
    run(base, "lake", "build")
    try:
        pinned(original, spec, spec["source_tree"])
    except subprocess.CalledProcessError as error:
        require(error.returncode == 1 and list(error.cmd[1:3]) == ["diff", "--quiet"], "unexpected Git failure")
        print("REJECT dirty original: git diff --quiet exited 1")
    else:
        raise SystemExit("STOP: accepted modified challenge source")


def integrity_cases(work):
    for case, reason in (("file", "hash mismatch: project.json"), ("patch", "patch adds text"),
                         ("hash", "missing or unexpected hash"), ("altered", "hash mismatch: project.json"),
                         ("hole", "configuration mismatch")):
        dest = work / ("bundle-" + case)
        shutil.copytree(ROOT, dest)
        manifest = dest / "sha256.json"
        hashes = json.loads(manifest.read_text())
        if case == "file":
            with (dest / "project.json").open("a") as f:
                f.write("\n")
        elif case == "patch":
            with (dest / "deletions.patch").open("a") as f:
                f.write("+-- inserted\n")
        elif case == "hash":
            del hashes["project.json"]
        elif case == "altered":
            hashes["project.json"] = "0" * 64
        else:
            config = dest / "project.json"
            data = json.loads(config.read_text())
            data["definition_names"] = ["Example.steps"]
            config.write_text(json.dumps(data))
            hashes["project.json"] = sha(config)
        manifest.write_text(json.dumps(hashes))
        result = subprocess.run(["./verify.sh"], cwd=dest, capture_output=True, text=True)
        print(case, "./verify.sh", result.returncode, result.stderr, flush=True)
        if not result.returncode:
            raise SystemExit("STOP: tampered case accepted: " + case)
        require(result.returncode == 1 and reason in result.stderr, "unexpected verifier rejection")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        exercise(Path(tmp))
        integrity_cases(Path(tmp))
    print("PASS: seven Comparator rejections, dirty original and five integrity rejections")

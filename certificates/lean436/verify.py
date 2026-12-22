"""Standalone verifier. Start with a trusted copy of this script and the manifest."""
import difflib
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def patch(before, after):
    return "".join(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
                                        "a/Original.lean", "b/Original.lean"))


def check(root):
    entries = list(root.rglob("*"))
    require(not any(p.is_symlink() for p in entries), "symlink in certificate")
    changes = (root / "deletions.patch").read_text()
    require(not any(line.startswith("+") for line in changes.splitlines()[2:]),
            "patch adds text")
    files = {p.relative_to(root).as_posix() for p in entries if p.is_file()}
    hashes = json.loads((root / "sha256.json").read_text())
    require(set(hashes) == files - {"sha256.json"}, "missing or unexpected hash")
    for path in sorted(hashes):
        require(hashes[path] == digest(root / path), "hash mismatch: " + path)
    before = (root / "original/Original.lean").read_bytes().decode()
    after = (root / "reduced/Original.lean").read_bytes().decode()
    require(changes == patch(before, after) and changes, "patch differs from output")
    lines = iter(before.splitlines(True))
    for kept in after.splitlines(True):
        require(any(line == kept for line in lines), "output adds text")
    claim = json.loads((root / "claim.json").read_text())
    require(claim["output_sha256"] == digest(root / "reduced/Original.lean"), "output digest")
    require(claim["patch_sha256"] == digest(root / "deletions.patch"), "patch digest")
    require(claim["original_definitions"] == claim["reduced_definitions"], "definition mismatch")
    config = json.loads((root / "comparator.json").read_text())
    require(config == dict(challenge_module="Challenge", solution_module="Original",
                           theorem_names=[claim["target"]], definition_names=sorted(claim["original_definitions"]),
                           permitted_axioms=["Classical.choice", "Quot.sound", "propext"]), "configuration mismatch")
    return claim


def run(cwd, *args, output=None):
    print("+", *args, flush=True)
    subprocess.run(args, cwd=cwd, stdout=output, check=True)


def prepare(root, variant, dest):
    dest.mkdir()
    for name in ("lakefile.toml", "lake-manifest.json", "lean-toolchain", "comparator.json", "Challenge.lean"):
        shutil.copyfile(root / name, dest / name)
    shutil.copyfile(root / variant / "Original.lean", dest / "Original.lean")
    rev = subprocess.check_output(["lean", "--githash"], cwd=dest, text=True).strip()
    require(rev == "611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9", "wrong Lean 4.36 compiler")
    run(dest, "lake", "build", "+Original", "+Challenge")


def export(dest, module, names, file):
    with file.open("xb") as out:
        run(dest, "lake", "env", "leanexport", module, "--", *names, output=out)
    require(file.stat().st_size > 0, "empty export")


def compare(dest, challenge, solution):
    cmd = ["lake", "comparator", "--config", "comparator.json",
           "--challenge-from-export", str(challenge), "--solution-from-export", str(solution)]
    print("+", *cmd, flush=True)
    result = subprocess.run(cmd, cwd=dest, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    print(result.stdout, flush=True)
    return result


def verify(root):
    claim = check(root)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp).resolve()
        challenge = work / "challenge.jsonl"
        for variant in ("original", "reduced"):
            print(variant, flush=True)
            dest = work / variant
            prepare(root, variant, dest)
            if variant == "original":
                export(dest, "Challenge", claim["exports"], challenge)
            solution = work / (variant + ".jsonl")
            export(dest, "Original", claim["exports"], solution)
            run(dest, "lake", "env", "leanchecker", "--from-export", str(solution))
            result = compare(dest, challenge, solution)
            require(result.returncode == 0 and "Your solution is okay!" in result.stdout,
                    variant + " Comparator did not accept")


if __name__ == "__main__":
    try:
        verify(Path(__file__).resolve().parent)
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc))

"""Create seven independent modifications and require a specific verdict for each."""
import argparse
import json
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile

from stage1.verify_bundle import check, compare, export, patch, prepare, require, run

ROOT = Path(__file__).resolve().parent / "lean436"
COMPARATOR = {
    "statement": "Challenge and solution theorem statement do not match: 'Demo.t'",
    "definition": "Const does not match between challenge and target 'Demo.base'",
    "axiom": "Illegal axiom detected: 'Demo.extra'",
    "sorry": "Illegal axiom detected: 'sorryAx'",
}
INTEGRITY = {
    "file": "hash mismatch: reduced/Original.lean",
    "patch": "patch adds text",
    "hash": "missing or unexpected hash",
}


def generate(out):
    out.mkdir()
    for case in [*COMPARATOR, *INTEGRITY]:
        folder = out / case
        shutil.copytree(ROOT, folder)
        proof = folder / "reduced/Original.lean"
        text = proof.read_text()
        if case == "statement":
            proof.write_text(text.replace("Demo.val = Demo.val := rfl", "True := True.intro"))
        elif case == "definition":
            proof.write_text(text.replace("Nat := 1", "Nat := 3"))
        elif case == "axiom":
            proof.write_text(text.replace("theorem Demo.t", "axiom Demo.extra : Demo.val = Demo.val\ntheorem Demo.t")
                            .replace(":= rfl", ":= Demo.extra"))
        elif case == "sorry":
            proof.write_text(text.replace(":= rfl", ":= by sorry"))
        elif case == "file":
            proof.write_text(text + "-- changed after certification\n")
        elif case == "patch":
            before = (folder / "original/Original.lean").read_text()
            (folder / "deletions.patch").write_text(patch(before, text + "def Demo.added := 4\n"))
        elif case == "hash":
            path = folder / "sha256.json"
            hashes = json.loads(path.read_text())
            del hashes["Challenge.lean"]
            path.write_text(json.dumps(hashes, indent=2) + "\n")
        if case in COMPARATOR:
            require(proof.read_text() != text, "mutation did not apply")


def verdict(case, result, code, message):
    print(f"{case} | {shlex.join(result.args)} | exit {result.returncode}", flush=True)
    print(result.stdout, flush=True)
    if code and result.returncode == 0:
        raise SystemExit(f"STOP: tampered case accepted: {case}")
    require(result.returncode == code and message in result.stdout,
            f"wrong verdict or reason for {case}")


def exercise(local):
    claim = check(ROOT)
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp).resolve()
        generate(work / "cases")
        challenge = work / "challenge.jsonl"
        for case in ["original", "reduced", *COMPARATOR, *INTEGRITY]:
            print("CASE", case, flush=True)
            folder = ROOT if case in ("original", "reduced") else work / "cases" / case
            dest = work / case
            prepare(folder, "original" if case == "original" else "reduced", dest)
            if case == "patch":
                shutil.copyfile(ROOT / "original/Original.lean", dest / "Original.lean")
                run(dest, "git", "apply", str(folder / "deletions.patch"))
                require("Demo.added" in (dest / "Original.lean").read_text(), "patch not applied")
                run(dest, "lake", "build", "+Original")
            if case in INTEGRITY:
                result = subprocess.run(["./verify.sh"], cwd=folder, text=True,
                                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
                verdict(case, result, 1, INTEGRITY[case])
                continue
            if case == "original":
                export(dest, "Challenge", claim["exports"], challenge)
            solution = work / (case + ".jsonl")
            export(dest, "Original", claim["exports"], solution)
            if case not in COMPARATOR:
                run(dest, "lake", "env", "leanchecker", "--from-export", str(solution))
            if not local:
                verdict(case, compare(dest, challenge, solution), int(case in COMPARATOR),
                        COMPARATOR.get(case, "Your solution is okay!"))
    print("Local build and integrity checks only" if local else "PASS: two acceptances and seven rejections")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--generate", type=Path)
    mode.add_argument("--local", action="store_true")
    args = parser.parse_args()
    if args.generate:
        generate(args.generate)
    else:
        exercise(args.local)

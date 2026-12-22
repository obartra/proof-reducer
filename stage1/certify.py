"""Package one checked Lean 4.36 Original module and its statement dependencies."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from .adapter import AXIOMS, export_targets
from .dependency_audit import read_snapshot
from .statement import emit
from .verify_bundle import check, digest, patch, require

HERE = Path(__file__).resolve().parent


def save(path, obj):
    path.write_text(json.dumps(obj, sort_keys=True, indent=2) + "\n")


def generate(run, out, revision, source, repo):
    gate = json.loads((run / "gate.json").read_text())
    require(gate["passed"] and gate["tier"] == "kernel" and not gate["fallback"], "requires a kernel-gated candidate")
    inventory = gate["inventory_audit"]
    require(inventory["passed"] and inventory["exact_compiled_inventory"], "inventory")
    require(gate["exact_statement_diff"] == "pass" and gate["dependency_identity"]["passed"], "identity")
    target, = gate["statements"]
    statement = gate["statements"][target]
    require(statement["module"] == "Original" and set(statement["axioms"]) <= AXIOMS, "target")
    original, reduced = run / "work", run / "result"
    for folder in (original, reduced):
        require([p.name for p in folder.glob("*.lean")] == ["Original.lean"], "single module only")
        require((folder / "lean-toolchain").read_text().strip() == "leanprover/lean4:v4.36.0", "pin")
    require(not json.loads((original / "lake-manifest.json").read_text())["packages"], "external packages")
    require(len(revision) == 40 and all(c in "0123456789abcdef" for c in revision), "full input commit required")
    for filename in ("Original.lean", "lakefile.toml", "lean-toolchain"):
        stored = subprocess.check_output(["git", "show", f"{revision}:{source}/{filename}"])
        require(stored == (original / filename).read_bytes(), "source differs from pinned input")
    require(repo.startswith("https://github.com/") and "@" not in repo, "public GitHub URL required")
    evidence = run / "evidence"

    def receipt(row):
        require(row["exit_code"] == 0 and digest(evidence / row["log"]) == row["log_sha256"], "invalid receipt")
        return row["log_sha256"]

    replay, = gate["kernel_replay"]
    require(replay["module"] == "Original" and gate["build"], "missing build or replay")
    logs = {"build": [receipt(r) for r in gate["build"]], "axioms_and_statement": receipt(gate["axiom_audit"]),
            "kernel_replay": receipt(replay["replay"]), "export": receipt(replay["export_receipt"])}
    definitions = {}
    for side in ("baseline", "candidate"):
        item = gate["dependency_identity"][side]
        logs[side + "_identity"] = receipt(item["receipt"])
        path = evidence / item["output"]
        require(digest(path) == item["output_sha256"], "changed identity audit")
        rows = read_snapshot(path)["declarations"].values()
        definitions[side] = {r["name"]: r["identity_sha256"] for r in rows if r["kind"] == "definition"}
    require(definitions["baseline"] == definitions["candidate"], "changed definition")
    require(not out.exists() and not out.is_symlink(), "choose a new output")
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        root = Path(tmp)
        issued = root / "bundle"
        issued.mkdir()
        emit(original, "Original", target, root / "statement")
        info = json.loads((root / "statement/statement.json").read_text())
        require(info["native_statement"] == statement["type"] and info["definitions"] == definitions["baseline"],
                "challenge disagrees with gate")
        shutil.copyfile(root / "statement/Challenge.lean", issued / "Challenge.lean")
        for folder, label in ((original, "original"), (reduced, "reduced")):
            (issued / label).mkdir()
            shutil.copyfile(folder / "Original.lean", issued / label / "Original.lean")
        for filename in ("lean-toolchain", "lake-manifest.json", "lakefile.toml"):
            require((original / filename).read_bytes() == (reduced / filename).read_bytes(), "changed project configuration")
            shutil.copyfile(original / filename, issued / filename)
        with (issued / "lakefile.toml").open("a") as f:
            f.write('\n[[lean_lib]]\nname = "Challenge"\n')
        names = sorted(definitions["baseline"])
        save(issued / "comparator.json", dict(challenge_module="Challenge", solution_module="Original",
             theorem_names=[target], definition_names=names, permitted_axioms=sorted(AXIOMS)))
        (issued / "deletions.patch").write_text(patch((original / "Original.lean").read_text(),
                                                    (reduced / "Original.lean").read_text()))
        shutil.copyfile(HERE / "verify_bundle.py", issued / "verify.py")
        for filename in ("verify.sh", "VERIFY.md"):
            shutil.copy(HERE.parent / "certificates" / filename, issued / filename)
        save(issued / "claim.json", dict(repo=repo, commit=revision, source=source, profile="extract",
             tool_revision=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
             target=target, target_type=statement["type"], axioms=statement["axioms"],
             removed=[".".join(key) for key in inventory["actually_removed_keys"]],
             original_definitions=definitions["baseline"], reduced_definitions=definitions["candidate"],
             output_sha256=digest(issued / "reduced/Original.lean"), patch_sha256=digest(issued / "deletions.patch"),
             exports=export_targets([target], names), policy=gate["gate_policy"], log_sha256=logs,
             gate={"build": "pass", "stock_replay": "pass", "axiom_audit": "pass",
                   "statement": "pass", "inventory": "pass", "definition_identity": "pass"},
             comparator="requires independent verification"))
        save(issued / "sha256.json", {p.relative_to(issued).as_posix(): digest(p)
                                      for p in issued.rglob("*") if p.is_file()})
        check(issued)
        issued.rename(out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--source", default="certificates/fixture")
    parser.add_argument("--repo", default="https://github.com/obartra/proof-reducer")
    generate(**{("revision" if k == "commit" else k): v for k, v in vars(parser.parse_args()).items()})

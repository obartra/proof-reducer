"""Experimental challenge emission for ordinary data definitions."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

from .dependency_audit import ALLOWED_AXIOMS, read_snapshot

HERE = Path(__file__).resolve().parent


def name(value):
    if not re.fullmatch(r"[^\W\d][\w'!?]*(?:\.[^\W\d][\w'!?]*)*", value):
        raise ValueError(f"unsupported Lean identifier {value!r}")
    return value


def signature(label, row):
    levels = row["levels"]
    suffix = ".{" + ", ".join(map(name, levels)) + "}" if levels else ""
    return name(label) + suffix + " : " + row["type"]


def render(row):
    lines = ["import " + name(m) for m in sorted(row["imports"])]
    for definition in row["definitions"]:
        lines.append("def " + signature(definition["name"], definition) + " := " + definition["body"])
    lines.append("theorem " + signature(row["target"], row) + " := by sorry")
    return "\n\n".join(lines) + "\n"


def audit_target(rows, target, owner, *, generated):
    if len(rows) != 1 or rows[0]["name"] != target or rows[0]["module"] != owner:
        raise ValueError("unexpected target inventory or owner")
    row = rows[0]
    axioms = set(row["axioms"])
    # Only the isolated Challenge has a placeholder proof.
    if generated:
        if "sorryAx" not in axioms:
            raise ValueError("missing challenge placeholder")
        axioms.remove("sorryAx")
    if axioms - ALLOWED_AXIOMS:
        raise ValueError("unexpected target axioms")
    return row["type"]


def emit(project, module, target, out, *, lake=True):
    project = project.resolve()
    if out.exists() or out.is_symlink():
        raise FileExistsError(out)
    pin = (project / "lean-toolchain").read_text().strip()
    roots = sorted(".".join(p.relative_to(project).with_suffix("").parts)
                   for p in project.rglob("*.lean")
                   if not any(part.startswith(".") for part in p.relative_to(project).parts))
    if name(module) not in roots:
        raise ValueError("module must be a project source module")
    command = ["lake", "env", "lean"] if lake else ["lean"]
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        scratch = Path(tmp).resolve()
        def run(*args, generated=False):
            env = os.environ.copy()
            if generated:
                env["LEAN_PATH"] = str(scratch) + os.pathsep + env.get("LEAN_PATH", "")
            subprocess.run([*command, *args], cwd=project, env=env, check=True)

        def inspect(label, root_modules, owner, generated=False):
            def invoke(helper, mode, request):
                src = scratch / (label + helper + ".json")
                dest = src.with_suffix(".out")
                src.write_text(json.dumps(request))
                run("--run", HERE / (helper + ".lean"), *mode, src, dest, generated=generated)
                return dest
            data = json.loads(invoke("Statement", ["statement"], dict(
                module=owner, target=name(target), roots=root_modules)).read_text())
            evidence = json.loads(invoke("Native", ["analyze"], dict(
                modules=[owner], targets=[target], walk=False)).read_text())
            data["audit_type"] = audit_target(evidence["targets"], target, owner, generated=generated)
            keys = [item["name"] for item in data["definitions"]]
            snap = read_snapshot(invoke("DependencyAudit", [], dict(
                modules=[owner], targets=keys, root_modules=root_modules))) if keys else None
            fingerprints = {r["name"]: r["identity_sha256"] for r in snap["declarations"].values()
                            if r["name"] in keys} if snap else {}
            if set(keys) != set(fingerprints):
                raise ValueError("incomplete definition identity inventory")
            return data, fingerprints

        original, before = inspect("original", roots, module)
        challenge = scratch / "Challenge.lean"
        challenge.write_text(render(original))
        run("-R", scratch, "-o", scratch / "Challenge.olean", challenge)
        generated, after = inspect("output", ["Challenge"], "Challenge", True)
        if original["audit_type"] != generated["audit_type"]:
            raise ValueError("native target statement changed")
        if (original["type"], original["levels"]) != (generated["type"], generated["levels"]):
            raise ValueError("target statement changed")
        if before != after:
            raise ValueError("definition identity or statement closure changed")
        out.mkdir()
        (out / "Challenge.lean").write_bytes(challenge.read_bytes())
        (out / "statement.json").write_text(json.dumps(dict(
            lean_toolchain=pin, target=target, type=original["type"], definitions=before,
            native_statement=original["audit_type"], comparator="pending"), indent=2) + "\n")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("project", type=Path)
    p.add_argument("--module", required=True)
    p.add_argument("--target", required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    emit(args.project, args.module, args.target, args.out)


if __name__ == "__main__":
    main()

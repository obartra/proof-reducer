"""Create a project certificate from a Git commit and a deletion patch."""
import argparse
import json
from pathlib import Path
import shutil
import tempfile

from .project_verify import AXIOMS, PIN, apply, git, require, sha, validate


def save(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")


def issue(checkout, repo, commit, subdir, target, patch, out):
    groups = {}
    for pair in target:
        module, name = pair.split(":", 1)
        groups.setdefault(module, []).append(name)
    spec = dict(repo=repo, commit=commit, subdir=subdir, targets=groups, toolchain=PIN,
                permitted_axioms=AXIOMS, definition_names=[])
    validate(spec)
    require(not out.exists() and not out.is_symlink(), "choose a new output folder")
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        work = Path(tmp).resolve()
        root = work / "source"
        bundle = work / "certificate"
        bundle.mkdir()
        shutil.copyfile(patch, bundle / "deletions.patch")
        git(checkout, "worktree", "add", "--detach", str(root), commit)
        try:
            spec["source_tree"] = git(root, "rev-parse", "HEAD^{tree}")
            require(git(root, "rev-parse", "HEAD") == commit, "commit mismatch")
            spec["pins"] = {}
            for name in ("lean-toolchain", "lake-manifest.json"):
                src = root / subdir / name
                require(src.is_file() and not src.is_symlink(), "missing project pin")
                shutil.copyfile(src, bundle / name)
                spec["pins"][name] = sha(src)
            require((bundle / "lean-toolchain").read_text().strip() == PIN, "unsupported toolchain")
            spec["output_tree"] = apply(root, spec, bundle / "deletions.patch")
        finally:
            git(checkout, "worktree", "remove", "--force", str(root))
        save(bundle / "project.json", spec)
        shutil.copyfile(Path(__file__).with_name("project_verify.py"), bundle / "verify.py")
        (bundle / "verify.sh").write_text(
            '#!/usr/bin/env bash\nset -euo pipefail\ncd -- "$(dirname -- "$0")"\n'
            "trap 'echo FAIL >&2' ERR\npython3 -I -B verify.py\necho PASS\n")
        (bundle / "verify.sh").chmod(0o755)
        save(bundle / "sha256.json", {p.name: sha(p) for p in bundle.iterdir()})
        bundle.rename(out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkout", type=Path, required=True)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--subdir", default=".")
    parser.add_argument("--target", action="append", required=True, metavar="MODULE:THEOREM")
    parser.add_argument("--patch", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    issue(**vars(parser.parse_args()))

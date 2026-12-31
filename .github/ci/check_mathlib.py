"""Let Lean check every proof in a Mathlib release, and record a hash of each compiled file.

On Lean 4.34 and earlier, `trim --quick` compares a project's Mathlib files with
these records instead of checking them again. The workflow check-mathlib.yml runs
this in public. stage1/checked_mathlib/README.md says how to repeat it.
"""

import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from stage1.adapter import DEPENDENCIES, adapter_for  # noqa: E402
from stage1.checked_modules import POLICY, body_digest, fingerprint, inspect  # noqa: E402
from stage1.runtime import Runner  # noqa: E402

MATHLIB = "https://github.com/leanprover-community/mathlib4"
# Mathlib itself doesn't import all of these, but projects can.
IMPORTS = ("Aesop", "Batteries", "Lean", "Mathlib", "Plausible", "ProofWidgets", "Qq", "Std")


def main(version, folder, output):
    folder, output = Path(folder).resolve(), Path(output).resolve()
    project, evidence = folder / "project", folder / "evidence"
    project.mkdir(parents=True)
    evidence.mkdir()
    output.mkdir(parents=True, exist_ok=True)
    pin = f"leanprover/lean4:v{version}"
    (project / "lean-toolchain").write_text(pin + "\n")
    (project / "lakefile.toml").write_text(
        f'name = "Check"\ndefaultTargets = ["Check"]\n\n[[require]]\nname = "mathlib"\ngit = "{MATHLIB}"\nrev = "v{version}"\n\n'
        '[[lean_lib]]\nname = "Check"\n')
    (project / "Check.lean").write_text("import Mathlib\ntheorem check : True := .intro\n")
    # Mathlib's update hook downloads its compiled files.
    subprocess.run(["lake", "--keep-toolchain", "update"], cwd=project, check=True)
    subprocess.run(["lake", "build", *(f"+{name}" for name in IMPORTS if name not in ("Lean", "Std"))], cwd=project, check=True)

    # Lean maps the compiled files into memory, and the system can drop those pages again.
    os.environ["PROOF_REDUCER_RSS_KIB"] = str(64 * 2**20)
    adapter = adapter_for(project, Runner(evidence, 340 * 60), None, ["check"], "kernel")
    adapter.preflight(project)
    combined = adapter.combine_roots(project, IMPORTS, {"": (set(IMPORTS), None, None)}, DEPENDENCIES)
    if not combined:
        raise SystemExit("Lean can't import these modules together")
    files, shared, different = inspect(adapter, project, DEPENDENCIES, combined["path"])
    files.pop(DEPENDENCIES)
    digests = fingerprint(files)
    print(f"Checking {len(digests):,} modules", flush=True)
    started = perf_counter()
    row = adapter.fresh_replay(project, DEPENDENCIES, combined["closure"], combined)
    print(f"{row['marker']}: passed in {perf_counter() - started:,.0f} s, "
          f"{row['replay']['peak_rss_bytes'] / 2**30:.1f} GiB", flush=True)
    # That checks one copy of a theorem that several modules prove. Check the
    # modules with another proof on their own, so the record covers every copy.
    apart = sorted({module for _, others in different for module in others})
    if apart:
        started = perf_counter()
        adapter.separate_replays(project, apart, 1)
        print(f"{len(apart):,} modules with a different proof of a shared theorem: passed in {perf_counter() - started:,.0f} s", flush=True)
    if fingerprint(files) != digests:
        raise SystemExit("A compiled file changed during the check")
    manifest = json.loads((project / "lake-manifest.json").read_text())
    record = dict(policy=POLICY, compiler=f"{adapter.pin} {adapter.commit}", modules=digests, shared=[],
                  replay={k: row["replay"][k] for k in ("exit_code", "wall_seconds", "peak_rss_bytes")}, marker=row["marker"],
                  checked_apart=apart, shared_groups=len(shared),
                  packages={p["name"]: p["rev"] for p in manifest["packages"]},
                  source=dict(mathlib=f"v{version}", run=os.environ.get("CHECK_RUN_URL", "")))
    record["sha256"] = body_digest(record)
    path = output / f"mathlib-v{version}.json.gz"
    # Without a time in the header, the same record always gives the same file.
    path.write_bytes(gzip.compress(json.dumps(record, sort_keys=True, separators=(",", ":")).encode(), mtime=0))
    print(f"Wrote {path.name}, record {record['sha256']}")


if __name__ == "__main__":
    main(*sys.argv[1:])

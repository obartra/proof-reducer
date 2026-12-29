"""Let Lean check its core library once, so that tests on Lean 4.34 and earlier can share the result.

The record comes from the same code that `trim` uses. stage1/shared_replay.py says how tests use it.
"""

import os
from pathlib import Path
import sys
import tempfile
from time import perf_counter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from stage1.adapter import RECORDED, adapter_for, replays_fresh  # noqa: E402
from stage1.runtime import Runner  # noqa: E402

# The small test projects import one of these.
IMPORTS = ("Init", "Lean")


def main(version, records):
    pin = f"leanprover/lean4:v{version}"
    if not replays_fresh(pin):
        print("This version checks exported proofs, so there is nothing to share")
        return
    os.environ["STAGE1_DISPOSABLE_FIXTURE"] = "1"
    for name in IMPORTS:
        started = perf_counter()
        with tempfile.TemporaryDirectory() as folder:
            project, evidence = Path(folder, "project"), Path(folder, "evidence")
            project.mkdir()
            evidence.mkdir()
            (project / "lean-toolchain").write_text(pin + "\n")
            (project / "lakefile.toml").write_text('name = "Core"\ndefaultTargets = ["Core"]\n[[lean_lib]]\nname = "Core"\n')
            source = project / "Core.lean"
            source.write_text(f"import {name}\ntheorem core : True := .intro\n")
            runner = Runner(evidence, 1500)
            runner.run("update", ["lake", "update"], project)
            adapter = adapter_for(project, runner, None, ["core"], "kernel")
            adapter.checked_folder, adapter.kernel_batch = Path(records), True
            versions = adapter.preflight(project)
            gate = adapter.gate(project, {"Core": source}, {"core": "Core"}, versions)
            row = gate["kernel_replay"][-1]
            found = row["protocol"] == RECORDED
        print(f"{name}: {'already checked' if found else 'checked now'}, {row['combines']} modules, {perf_counter() - started:.0f} s")


if __name__ == "__main__":
    main(*sys.argv[1:])

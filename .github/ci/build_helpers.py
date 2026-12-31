"""Compile the Lean helpers that the cache doesn't have yet, so that tests don't each compile them."""

from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import re
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from stage1.adapter import adapter_for  # noqa: E402
from stage1.native_helpers import build, interpreted  # noqa: E402
from stage1.runtime import Runner  # noqa: E402


def main(version):
    os.environ["STAGE1_DISPOSABLE_FIXTURE"] = "1"
    helpers = [p for p in sorted((ROOT / "stage1").glob("*.lean")) if re.search(r"^(unsafe )?def main", p.read_text(), re.M)]
    with tempfile.TemporaryDirectory() as folder:
        project, evidence = Path(folder, "project"), Path(folder, "evidence")
        project.mkdir()
        evidence.mkdir()
        (project / "lean-toolchain").write_text(f"leanprover/lean4:v{version}\n")
        (project / "lakefile.toml").write_text('name = "Helpers"\n')
        # Every Lake command writes this file if it's missing, and four start at the same time.
        (project / "lake-manifest.json").write_text('{"version": "1.1.0", "packagesDir": ".lake/packages", "packages": [], "name": "Helpers", "lakeDir": ".lake"}\n')
        adapter = adapter_for(project, Runner(evidence, 600), None, [], "kernel")

        def compile_one(helper):
            return build(adapter, project, helper) != interpreted(helper)

        with ThreadPoolExecutor(4) as pool:
            reader = pool.submit(adapter.compile_stream_reader, project)
            compiled = list(pool.map(compile_one, helpers))
        if reader.exception():
            for log in sorted(evidence.glob("*-compile-stream-*.log")):
                print(f"{log.name}:\n{log.read_text(errors='replace')[-4000:]}", file=sys.stderr)
            raise reader.exception()
    for helper, ready in zip(helpers, compiled):
        print(f"{helper.name}: {'ready' if ready else 'will be interpreted'}")


if __name__ == "__main__":
    main(sys.argv[1])

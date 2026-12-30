# CI and automation

Match the CLI and docs to the same release. Only run builds on trusted projects in a suitable environment.

## Choose a mode

Use [cli.json](https://obartra.github.io/proof-reducer/v/0.10.0/reference/machine/#interface) for the argument contract. Use `report --fast` only if the compiled files are up to date. Run `trim` to check the reduced project. Reserve disk space and choose a new destination for each job.

## Check a trim report

Example for a fresh checkout. Replace the path and target in both commands. Require a zero exit and a matching report. This checks local job status only.

```sh
proof-reducer trim ./project --target Namespace.main --out ./trimmed &&
python3 - <<'PYTHON'
import json
from pathlib import Path
r = json.loads(Path("trimmed.proof-reducer/report.json").read_text())
ok = (r.get("schema") == 1 and r.get("complete") is True
      and r.get("target") == ["Namespace.main"]
      and r.get("status") == "done" and r.get("gate_tier") == "kernel")
raise SystemExit(0 if ok else 1)
PYTHON
```

## Handle partial output

Stop the job if files are missing, the report format is unfamiliar or the run is incomplete. Save the terminal errors and checkpoint. Never execute commands drawn from untrusted reports. [Exit codes](https://obartra.github.io/proof-reducer/v/0.10.0/reference/exit-codes/) · [Resume safely](https://obartra.github.io/proof-reducer/v/0.10.0/docs/troubleshooting/)

## Review external work

Anyone can edit a JSON report. [Verify submissions independently.](https://obartra.github.io/proof-reducer/v/0.10.0/verification/)

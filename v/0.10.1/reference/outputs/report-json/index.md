# report.json

Schema 1 · Use the report for the command you ran. The examples below show selected fields from synthetic runs.

## Example reports

[trim schema](https://obartra.github.io/proof-reducer/v/0.10.1/schemas/trim.json)

```json
{
  "schema": 1,
  "complete": true,
  "status": "done",
  "target": [
    "Namespace.main"
  ],
  "gate_tier": "kernel"
}
```

[report schema](https://obartra.github.io/proof-reducer/v/0.10.1/schemas/report.json)

```json
{
  "schema": 1,
  "complete": true,
  "status": "done",
  "target": [
    "Namespace.main"
  ],
  "gate_tier": null,
  "mode": "report",
  "baseline_gate_tier": "kernel",
  "proposal_gate_tier": null,
  "removable_commands": 0,
  "removable_declarations": []
}
```

[fast schema](https://obartra.github.io/proof-reducer/v/0.10.1/schemas/fast.json)

```json
{
  "schema": 1,
  "complete": true,
  "status": "done",
  "target": [
    "Namespace.main"
  ],
  "gate_tier": null,
  "mode": "report --fast",
  "baseline_gate_tier": null,
  "proposal_gate_tier": null,
  "removable_commands": 0,
  "removable_declarations": []
}
```

[stopped schema](https://obartra.github.io/proof-reducer/v/0.10.1/schemas/stopped.json)

```json
{
  "schema": 1,
  "complete": false,
  "status": "stopped",
  "target": [
    "Namespace.main"
  ],
  "gate_tier": null,
  "error": "Example run interrupted"
}
```

## schema

integer

Format revision. Reject unknown revisions before consuming fields.

## complete

boolean

Completion of the requested mode. A completed report still contains proposals.

## status

string

Last recorded phase. A finished run records done. A handled pipeline failure records stopped.

## error_kind

string

Optional failure category. One of input, resource, verification or bug.

## error_code

string

Optional stable failure identifier for scripts.

## error_hint

string

Optional advice for the next attempt.

## error_log

string

Optional log path relative to the run records folder.

## error_prompt

string

Optional prompt for a coding agent. Pass it on together with the error.

## error

string or null

Failure detail if available. If the run stops before setup finishes, there may be no report.

## target

array

Requested declaration names. Match these to the intended input.

## toolchain

string or null

Exact Lean version, when known.

## gate_tier

string or null

Which checks the result passed. A successful trim records kernel. A report leaves this null because it never checks a reduced project.

## gate_policy

string or null

Version of the rules for comparing the result with the original, when recorded.

## baseline_gate_tier

string or null

Checks on the starting project only. Null on fast reports.

## proposal_gate_tier

null

Proposed deletions remain unchecked even if the original project passed.

## mode

string

Report variant. A trim report need not carry this field.

## removable_commands

integer

Count of proposed source commands.

## declaration_count

integer

Names associated with proposed commands. A command may introduce several names.

## removable_declarations

array

Candidate rows with file, module, line_start, line_end, names, kind, reason and status.

## passes

array

Per-pass measurements and checks. A successful pass alone does not certify the final output.

## wall_seconds

number

Elapsed seconds since this run started.

## peak_rss_bytes

number or null

Peak resident memory, in bytes.

## peak_memory_footprint_bytes

number or null

Footprint measurement when available on macOS.

## memory_footprint_metric

string

Platform-specific measurement used for committed memory.

## baseline_mode

string

How the initial project was prepared or why it was skipped.

## resume_command

string

Suggested invocation. Inspect it as data and reconstruct arguments from trusted inputs.

## provenance_map_path

string

Local provenance record. Paths can contain private information.

## storage

object

Volume budget, shared cache and scratch cleanup information.

## patches

object

Applied patch summary when patch output exists.

## import_trimming

object

Import counts in retained files when import trimming ran.

## only

string or null

The selected command restriction, if any.

## category_counts

object

Proposed commands grouped by source category.

## removal_categories

object

Category summary from the merged candidate, when emitted.

## input_edited

boolean

Report mode leaves the source checkout unchanged.

## metadata_freshness

string

Compiled-input freshness limitation for merged reports.

## no_project_build_or_gate

boolean

True for a fast report.

## limitation

string

Interpretation limits recorded alongside the candidate list.

# Stage 2 S1 measurement evidence

[Report](../../history/STAGE2-MEASURE.md). JSON gzip files are UTF-8; the duplicate
normalized statement file is JSONL gzip. IDs index the per-project command
inventory and duplicate cluster IDs index the duplicate ledger.

For each project:

- `summary.json`: counts, savings budgets, type-normalization exclusions,
  wrapper classes, disjoint overlaps, resource-independent sampling results.
- `commands.json.gz`: source declaration names, modules, UTF-8 command ranges,
  metrics, registration flags and reference counts.
- `duplicates.json.gz`: every cluster, member proof size, users, host candidates,
  selected independent keeper, shortest-proof dependency and savings budgets.
- `duplicate-normalized-statements.jsonl.gz`: canonical types for every member.
- `wrappers.json.gz`: target, form, type class, recorded uses and source budget.
- `single-use.json.gz`: helper, unique source user, use-site module, declaration
  line, body/statement position, header budget and transitive rebuild fan-out.
- `overlap.json.gz`: all category memberships and alternative per-command budgets.
- `alpha-raw.json.gz`, `alpha-checks.json.gz`: independent raw expression inputs,
  seeded cluster sample, individual decisions and negative controls.
- `artifact-bindings.json.gz`: SHA-256 bindings for each measured source, `.ilean`,
  `.olean` part, external target artifact, and frozen import database.

Shared `audit.json` records unchanged retained files, resources, exact current
paths and tool-source hashes. `receipts.json.gz` contains bounded job receipts,
including failed standalone helper compilation and superseded analysis passes.
`raw-output-manifest.json.gz` binds local raw output/request files by hash and
size. Those large files remain at `~/stage2-runs/measure-1205`; they are not Git
payloads. `vendor-provenance.json` binds the normalizer and independent checker.

No project was built or transformed. Type-size exclusions and conservative
syntax coverage mean the measurements are not an exhaustive semantic census.
Savings are the distinct budgets defined in the report, not accepted removals.

Run `python3.13 -m stage2.check_evidence` from the repository root to verify the
published counts, duplicate canonical hashes and independent alpha decisions
without opening either project or rebuilding anything.

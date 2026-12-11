# PR F reruns after space recovery

The retained published results are unchanged. Nonvanishing and readable GRH
made compilation attempts; every completed edited build failed the finite
inventory check before a new kernel gate. No source command was shown logically
necessary by a kernel failure. These are compiled-inventory stability findings.

The runtime source is `fa402cd284029236ca09b6098e08d59358a4fdac`; its Stage 1
tree is `3a4d468112bac483c8c5f5cd73035987690cac21`, identical to the tested
accounting head. No pruning-code change, project baseline build, cone rebuild,
merge or additional CI run occurred during this continuation. Cost: $0.

## Verified closure results

Lines exclude blank lines and comments. Tokens use the repository LeanLean
counter. Records include repeated generated copies in root-module environments.

| Project | New commands removed | Lines removed | Tokens removed | Records removed | Files before → after | Lines before → after | Tokens before → after | Records before → after |
|---|---:|---:|---:|---:|---|---|---|---|
| Nonvanishing |0|0|0|0|2924 → 2924|399029 → 399029|5187470 → 5187470|49092 → 49092|
| Readable GRH |0|0|0|0|803 → 803|298537 → 298537|4492258 → 4492258|64528 → 64528|

`nonvanishing-current` still points to PR E's
`relax-e-1203/nonvanishing-refined-recovery/result`; `grh-current` still points
to `reference-1202/grh-final-prune/result`. Independent collectors reconstructed
every published source byte from the immutable baseline and cumulative edit
plan, rechecked inventory bindings and source snapshots, and confirmed both
unchanged results. No alias was promoted on build-only evidence.

## Attempts and restoration

Nonvanishing's live A cohort had 3089 commands. Its first source-closed batch
selected 1088 commands, edited 359 modules and affected at most 2487. The
prospective write budget was 13688192414 bytes. Compilation passed without
compiler errors. Inventory failed. The 596-command bisect was refused before
compilation: 35869831168 free bytes versus 39688192414 required. The bisect
retained the parent batch's conservative write estimate; it did not recompute
its smaller subset footprint. All proposed cuts were withdrawn; individual
necessity was not established.

GRH's cohort had 177 commands; disk planning selected 91 commands across 42
edited / at most 220 affected modules, with 3244790879 prospective write bytes.
The 91-, 43-, 14-, 8- and 4-command candidates each compiled and failed inventory.
The final 3-command split reached its shortened rebuild-phase time limit while
preserving final-gate time. Six build slots were used. No new inventory or kernel
success was claimed, and all 177 proposals remain unaccepted.

A second Nonvanishing attempt used only the already-compiled 1088-command
cohort. Observed failed inventory modules retained 811 commands directly and
196 source dependencies, leaving 81. Disk planning selected 62 across 27 edited /
at most 2146 affected modules, with 11912427087 prospective write bytes.
Compilation passed; inventory rejected three events across three modules.
The 35-command bisect was refused before compilation: 29675851776 free bytes
versus 37912427087 required. No new result was published.

One preceding metadata-only start failed because the operator proposal file
omitted `schema: 1`. It copied and built nothing, took 54.419 seconds, and is
preserved alongside the corrected versioned input. No pruning code or guard
was changed to fix this input error.

## Inventory findings

The allowance covers generated families owned by deleted source commands.
These observed failures concern retained owners. A compiled key being outside
the target cone does not imply its creation, placement or generated name is
independent of an unused source proof.

| Candidate | Modules with unexplained changes | Missing copies | Extra copies | Owner changes | Unique keys | Events whose source owner is in the cone | Events whose key is itself in the cone |
|---|---:|---:|---:|---:|---:|---:|---:|
| Nonvanishing 1088 |327|325|211|30|341|515|110|
| GRH 91 |15|12|4|3|12|17|9|
| GRH 43 |9|7|3|2|7|10|5|
| GRH 14 |7|5|2|2|5|7|3|
| GRH 8 |4|3|0|2|3|3|0|
| GRH 4 |4|3|0|2|3|3|0|
| Nonvanishing 62 |3|2|1|0|2|0|0|

Owner changes did not change declaration kind.
Nonvanishing's first 566 events split by source owner into 515 retained in-cone,
38 retained eligible, 2 retained syntax/attribute/scoped/initialize and 11 not
uniquely mapped. None belonged to a deleted source owner. GRH's first 19 split
into 17 retained in-cone, 1 retained eligible and 1 retained syntax/attribute/
scoped/initialize. The later Nonvanishing events all belong to retained eligible
source commands.

Examples, with the full module prefix `OAI.NumberTheory.DirichletL` omitted:

- `originalSecondTuple.congr_simp` appears in `Descent.ActualSecondEnergy`;
  its retained source owner is in the cone.
- `indexedIdealMark.congr_simp` changes canonical owner from
  `Inversion.CanonicalShortAttachment` to `Descent.CanonicalLongSource`.
- The unchanged source command `secondChildSum_marked_canonical` loses
  `_simp_1_1` and gains `_simp_1_2`, consistent with generated-helper renumbering.
  No compiler trace establishes the individual triggering deletion.
- GRH moves `New.dagger.eq_1` from `New.Derivatives.FormalGroup.Resolution`
  into surviving vacuum modules. Later splits isolate the remaining failures
  to families including `New.Monomials.congr_simp`.
- The 62-command Nonvanishing recovery loses
  `InverseWholePriorityRetainedSource.activeParents.eq_1` from
  `Descent.WholePriorityCollapse`. It also loses
  `ProbePhysical.lowCanonicalPrimeFamily.congr_simp` from
  `Detector.LowPrimeFamily` and adds that key to `Detector.LowInverseEnergy`.
  Definition command 7002 was retained; caller commands 7003–7007 were selected.
  This latter risk was recorded before observing the inventory result.

The frozen expression cone did not omit the 110/9 baseline keys already in it.
It does not represent every source elaboration event that determines a helper's
existence or module ownership. Batch failures do not identify every individually
necessary command. No helper of a retained definition was silently exempted.
Stock kernel replay, axiom audit and exact rendered statement/owner comparison
remain unchanged and mandatory; these edited candidates stopped at inventory.

## Resources and cleanup

One compiler job at a time; no hosted compiler job overlapped these runs. RSS is
sampled over each owned process tree. GB free-space values are decimal bytes;
RSS GiB uses powers of two. The 15 GB hard floor, 11 GB shutdown reserve and
27 GB supervisor stop remained enabled. There is no allocated-size cap.

| Run directory | Attempt slots | Started / completed builds | Wall seconds | Peak RSS GiB | Free before bytes | Minimum free bytes | Free after bytes |
|---|---:|---:|---:|---:|---:|---:|---:|
| nonvanishing-expected-A-resume1 | 2 | 1 / 1 | 4503.903 | 20.416 | 40862019584 | 33472704512 | 35782946816 |
| grh-expected-A-resume1 | 6 | 6 / 5 | 6461.041 | 34.654 | 35759525888 | 32883179520 | 38610354176 |
| nonvanishing-expected-A-recovery2 | 2 | 1 / 1 | 2736.979 | 20.609 | 38600937472 | 28358909952 | 29656309760 |

Only tool-generated root build scratch from stopped unpublished candidates was
erased. Every setup file, trace, Mathlib/helper/dependency cache, source snapshot, log, receipt, provenance
and evidence child remains. Exact erasure manifests are archived with host free
space before and after each operation. For example, Nonvanishing's first failed
trial erased 14874 generated files and observed 34695651328 → 35885101056 free
bytes. Other work remained active, so an observed delta is not exclusive disk
attribution. Baselines and current results were never cleanup targets.

## Remaining admission and reproduction

After both Nonvanishing failure groups are retained and source closure is
recomputed, 74 commands remain from the compiled cohort. A minimum nonempty
source-consumer-closed option is command 3075: 83 affected modules and
553744157 prospective write bytes. Its planned build/gate requirement is
27090615069 free bytes, but the verified workspace clone independently requires
free greater than 29560505344 bytes. This copy check currently blocks even
that smaller candidate. Its specification is prepared; it has not been run.

GRH retains 33 commands through observed inventory/source-dependency groups,
leaving 58 in that bounded cohort. Its minimum measured positive source-closed
option is command 19057: 8 affected modules, 158713414 write bytes, and
32458713414 required free bytes including its 6.3 GB export/metadata margin.
No further GRH candidate was copied. New admission must be checked before any
copy, rebuild or export; no floor or reserve was lowered.

The wider Nonvanishing recovery before the second failure had 2044 commands and
required 42608327327 free bytes for a full batch. Counts in the bounded recovery
are not claims that untried commands are necessary. The original block deadline
is 2026-12-04 17:55:53 UTC, with 20 minutes reserved for final reporting.

Use the archived exact `spec.json` argv and source snapshot at `fa402cd`, the
retained built workspaces and frozen cones. Project pins remain readable GRH
`72fead102f663d5c7a407964a13dc0cf9d977207` / Lean 4.35.0 and openai/math
`3344da59991ed94f9ba711217b29c1d760badfa6` / Lean 4.34.1. No baseline build is
part of these reruns. New scoped proposal files bind the original reference
SHA-256 and exact command IDs. The manifest is computed before each candidate
build; only a complete unchanged gate permits publication.

## CI and evidence

The pruning code is unchanged by these reruns. Hosted kernel/full/stream run
[47314764466](https://github.com/obartra/proof-reducer-dev/actions/runs/47314764466)
and accounting run
[47317639672](https://github.com/obartra/proof-reducer-dev/actions/runs/47317639672)
passed: kernel and stream fixtures on both Lean pins, the applicable full-tier
fixtures, and all 91 current pure tests. Total 914 runner seconds / 18 rounded
minutes against the 30-minute block cap; no additional CI minutes in this
continuation. No merge.

Independent validations:
[Nonvanishing first](../evidence/expected-generated-2026-12-04/nonvanishing/nonvanishing-expected-A-resume1/independent-result-validation.json),
[Nonvanishing recovery](../evidence/expected-generated-2026-12-04/nonvanishing/nonvanishing-expected-A-recovery2/independent-result-validation.json),
[GRH](../evidence/expected-generated-2026-12-04/grh/grh-expected-A-resume1/independent-result-validation.json).
Each run includes compressed pre-build allowances, actual parsed inventories,
rejected differences, failure analyses and cleanup manifests. Read-only scripts,
corrected input bindings and resource forecasts are under
[rerun control](../evidence/expected-generated-2026-12-04/rerun-control/manifest.json).
The retained-definition helper boundary is separate from the implemented
source-owner rule; no broader rule was inferred or enabled.

[Source attestation, complete cleanup deltas and prepared minimum candidate](../evidence/expected-generated-2026-12-04/rerun-control-addendum/manifest.json).

Final host free: 29210824704 bytes. Nonvanishing clone admission is short 349680641 bytes; the smallest GRH recovery is short 3247888711 bytes. No additional candidate was started. [Final admission receipt](../evidence/expected-generated-2026-12-04/rerun-control-addendum/final-admission.json).

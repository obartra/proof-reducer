# Lean 4.34.1 handoff for openai/math

Stage 1 selects the adapter from the project's `lean-toolchain`. Lean 4.34.1
uses release commit `5045d0056413266e57c625dcd7c365b10e377c52`. The shared native
helper and stock module-data reader are executed by that compiler. Stock
`lake env leanchecker <module>` replays each built local module against its
pinned imports. The 4.35.0 adapter instead replays the target exports with
`leanchecker --from-export`. Both tiers still require the build, axiom audit,
and exact rendered target types. For a scoped build, the opt-in
`--fresh-kernel-replay` uses stock `leanchecker --fresh MODULE` to replay the
solution and imported constants into an empty kernel environment. Native
baseline-only verification of the scoped fixture passed in 40.15 s,
including 26.72 s for this replay.

Standalone Comparator v4.34.0 is commit
`d03acab154d269c06e60e4de7e4cc85deebff94b`. Standalone lean4export v4.34.0 is
`076e8e57707e813375e8f9da8bf989799ace9680`. Both upstream tags declare Lean
4.34.0. Their source built with the official 4.34.1 compiler on macOS ARM 64
after changing the toolchain files and binding the exporter to the pinned
local source. No source patches were necessary. That establishes build
compatibility. Full execution remains a Linux CI test with pinned Landrun
and systemd's AF_UNIX restriction. The fixture keeps its trusted challenge in
a separate module.

## Nonvanishing preflight

- Pin the upstream source commit, Lean 4.34.1 and Mathlib
  `d13f23b723b8a846827a245b89c10fc7d3f11612`. Populate and measure that exact
  cache under the internal working tree once. A new baseline can share sealed
  dependencies with its candidates. Use `--isolate-packages` for a retained
  baseline that must remain untouched; its candidates receive APFS dependency
  clones instead. The pinned Comparator README
  runs `lake update` before `lake exe cache get`. The update lets the
  project apply its Lean 4.34.1 dependency patches. Use `--lake-update`
  with `--expect-package mathlib=d13f23b723b8a846827a245b89c10fc7d3f11612`
  to run the setup inside the copied workspace and confirm the resolved pin.
- Resolve `lean/OAI/NumberTheory/DirichletL/Nonvanishing.lean` through Lake.
  Build and enumerate its import closure, with **7,044** modules as the
  planning count. Pass `--scope-module OAI.NumberTheory.DirichletL.Nonvanishing`
  and `--targets lean/ComparatorChallenges/QuasiRiemannHypothesis.json`.
  The scope receipt records observed imports and editable local modules
  separately. The module pass removes root-package source modules outside the
  target import closure, including the standalone challenge, from candidates.
  The trusted baseline stays intact. Use `--closure-copy` to omit those modules
  before copying source, while retaining warm build state including setup JSON.
  The kernel tier builds the solution closure and uses the
  challenge configuration to identify the one requested theorem.
- Measure internal allocation for the downloaded cache, the baseline build,
  changed candidate artifacts, the streaming database, and retained gate
  exports and logs. Measure volume-free-space changes separately from directory
  allocations, which count shared APFS extents repeatedly. The default floor
  is 8 GB; the December 1 block raises it to 15 GB throughout and has no
  allocated-size cap. APFS clones reduce the initial physical copy cost.
  Budget for rewritten blocks during the candidate
  build. The GRH/fixture projections do not validate this larger Mathlib pin.
- Obtain serial wall/RSS timings for cache preflight and a representative
  approved pilot with small, median and large modules. Estimate baseline and
  candidate builds from Lake timings, project the module-data index by
  measured artifact bytes per second, and budget kernel replay and repeated
  candidate gates separately. Use the high end of the pilot for the launch
  estimate. Enforce the 36 GiB aggregate RSS ceiling and the disk floor.

This handoff used the pinned upstream challenge configuration to verify the
target name. The integration run records its own download, build and gate
receipts.

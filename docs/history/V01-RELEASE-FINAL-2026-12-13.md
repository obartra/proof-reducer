# v0.1 final release

| Required result | Outcome |
|---|---|
| DeepMind | **Kernel passed**, 0% closure declaration saving;17,705 lines / 205,365 tokens / 5,650 records unchanged |
| Final suite | Pending merges and final three-pin matrix |
| Public URL / export commit | Pending |
| Secret/email/personal-path/binary scan | Pending |
| Public CI | Pending; private Actions disabled |

## Missing-artifact cause and fix

The failed output root was correctly named and requested by both bare and
explicit Lake builds. Its retained synthetic trace pointed to cached outputs,
while `ProofReducerTrimmed.olean` was absent from the normal search path. Lake's
artifact-cache hit had not restored the unimported root's build-directory files.
`LAKE_RESTORE_ARTIFACTS=true` now requires materialization, and a new pre-gate
receipt hashes every emitted module's `.olean` and `.ilean`, refusing any missing
artifact before indexing or kernel gates. The check and its hashes are bound to
the final gate and resume checkpoint. No kernel or statement check was changed.
Source references: the matching SDK's Lake/Build/Module.lean fetchFromCache? and
Lake/Config/PackageConfig.lean restoreAllArtifacts configuration.

The end-to-end regression checks every emitted module artifact. A second
fixture reuses a warm artifact cache at a fresh emission boundary, with artifact
caching explicitly enabled; its trace must confirm an actual cache hit. All
fixture receipts are retained. The initial 435 native check passed 20 tests/145.365 s. The strengthened warm-cache
regression confirmed an actual synthetic cache hit and passed in 75.758 s.

## DeepMind unattended result

`trim --resume` reused all verified stages and retried only emission, under
caffeinate and the original 12-hour cumulative budget. It finished exit 0 in
148.283 s. Final 67-module closure: 17,705 lines / 205,365 tokens / 5,650 records.
There are 68 emitted modules, including the import-only default root. All 68 artifact
checks pass; the existing generated-family policy records 12 owner changes.
Bare and explicit builds, stock kernel replay, axiom audit and exact target
statement diff pass. No source/unknown inventory relaxation or corpus proof
edit occurred. Cumulative command elapsed 19,778.656 s includes waiting between
attempts. Two operator fix/resume interventions are recorded across final-block
follow-ups. The original zero-removal sweep and reference-A results are unchanged.

## Ordered merge and final-suite plan

PR 6 was already merged. The new authorization supersedes the historical
intermediate-check stop: merge 7–22 in order with merge commits and no checks
between them. The latest artifact fix and final README are on 22. Require the
final main tree to match 22's head exactly, then run all pure checks and Stage 1
kernel/integration/stream/v0.1 native fixtures on 4.33.0-rc2,4.34.1,4.35.0.
Stage 2 native controls additionally run on their supported 4.34.1/4.35.0 pins;
Stage 2 is excluded from trim. Stop release if this final suite fails.

The README separates extraction from closure pruning: openai/math 26.9%, zeta23
10.69%, DeepMind 0%, Batteries 9.19%, GRH approximately 0.5%. The verified-minimum goal
is qualified by supported pins and conservative, non-global-minimal pruning.
New AI-code savings did not systematically exceed the human control. Large
additional proof reductions need rewriting, which v0.1 excludes. RH 8.35% is a
source-constant upper bound, not elaboration-safe accepted deletion; A005 remains
rebuilt-kernel with full baseline replay pending.

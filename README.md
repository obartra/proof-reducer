# proof-reducer v0.1.1

`proof-reducer trim` extracts a verified subset of a Lean 4 project that selected
target theorems depend on. It removes unrelated modules and unused source
commands, emits a separate project, and checks its build, stock kernel replay,
axioms and exact target statements.

The goal is the verified minimum needed by a target theorem. v0.1 is conservative:
it does not prove global minimality and supports the compiler pins listed below,
rather than every Lean 4 release. It never edits the input.

| Project | Closure extraction | Tokens saved inside closure | Gate tier |
|---|---|---:|---|
| openai/math Nonvanishing | 189,309→2,924 files | 26.9% (5,842,590→4,268,818) | accepted kernel |
| Anthropic zeta23 | 323→190 files | 10.69% (677,650→605,192) | kernel |
| Google DeepMind symbolic security | 7,479→67 files | 0% (205,365→205,365) | kernel |
| Batteries human control | 270→1 file | 9.19% (7,719→7,010) | kernel |
| Readable GRH | 803 closure files | approximately 0.5% (4,512,645→4,492,258) | accepted kernel |
| Original RH archive | 8.35% module-token dead-code upper bound | A005: 71 modules / 4,534 lines / 74,838 tokens removed | measurement; A005 rebuilt-kernel, full baseline replay pending |

Savings on the newly tested AI-written code matched the human-written control
in scale: zeta23 saved 10.69%, Batteries 9.19%. The earlier openai/math result was
26.9%; these measurements do not establish an AI-specific saving rate. Large
additional reductions in dependency-heavy proofs need proof rewriting, which
v0.1 does not do. The RH 8.35% is a source-constant module measurement, not accepted
removal: namespace/elaboration dependencies can reduce it. A005 is separately
labelled rebuilt-kernel, not accepted kernel assurance.

DeepMind completed the kernel gate after fixing output-artifact restoration and
recording generated-helper owner changes. It accepted no closure declaration
removals. [Release findings](docs/V01-RELEASE-FINAL-2026-12-13.md).

[Measured results, pins and limits](docs/V01-TRIM-VALIDATION-2026-12-13.md).

Python 3.11+, Git, curl and a tar implementation with zstd support are required.

```sh
python3 -m pip install .
proof-reducer trim /path/to/project --target MyNamespace.main_theorem --out /path/to/trimmed
cd /path/to/trimmed
lake build
```

From a checkout, use `./proof-reducer` instead (set `PROOF_REDUCER_PYTHON` if
`python3` is older than 3.11). Projects and their Lake dependency hooks are
trusted executable build inputs.

A worked example uses the human-written Batteries library:

```sh
proof-reducer trim https://github.com/leanprover-community/batteries.git@66e469188fe07963e5cf666c7d4433f45b8131c5 \
  --target 'List.headD_eq_head?' --out /work/batteries-trimmed
```

Repeat `--target` for multiple theorems. For a monorepo, add `--subdir zeta23`.
Git inputs require a pinned hexadecimal commit. The command reads
`lean-toolchain`, downloads the matching official release with SHA-256
verification if necessary, resolves pinned dependencies, fetches the Mathlib
cache when present, and builds the target modules and their import closure.
A failed cache download falls back automatically to a source build.

Supported pins: Lean 4.33.0-rc2, 4.33.0, 4.33.1, 4.34.1, 4.35.0, 4.36.0 and 4.37.0-rc1 (release candidate). Other versions fail
before baseline copying or building. Compiler identity is checked against the
pinned upstream commit. `--toolchain-dir` selects an already installed matching
release; it never changes the project's toolchain.

The pipeline runs the existing module closure pass, declaration sweep,
reference class A and generated-family audit. It does not fold proofs. Failed
proposals are bisected/restored by the existing passes. Source inventory must
match the edit plan exactly; recognized generated changes are recorded.
Every emitted result must build and pass stock kernel replay, axiom audit and
exact target statement comparison. The printed tier is **kernel**; v0.1 makes
no Comparator/full-tier claim. The output receives an import-only default
library, with a recorded Lake configuration edit, and bare `lake build` is
checked before its final gate.

`--out` is a buildable project. Its `report.md` and `report.json` contain per-pass
counts for closure and whole-package scopes, time, peak RSS, restores, gate
paths and the provenance map path. Durable checkpoints, logs, baselines and
provenance live in the sibling `<out>.proof-reducer` directory. Keep both.

```sh
# After an interruption, repeat the same input/targets/output and add:
proof-reducer trim /path/to/project --target MyNamespace.main_theorem \
  --out /path/to/trimmed --resume
```

Resume checks the source and completed-pass hashes; an incomplete pass is
retried without overwriting its receipts. A baseline build resumes its Lake
workspace. Override defaults with `--jobs N`, `--memory-gib N` (maximum 36),
`--max-seconds N` (default 12 hours), or `--build-growth-bytes N` for an admitted
incremental-write estimate. An operation cannot start without free space for its
estimated growth plus the hard floor and shutdown reserve. macOS external
outputs require ownership enabled and are bound to their volume UUID; removal
of that volume fails closed. Floors are 15 GB internally and 60 GB externally.

Local fixture commands and measured corpus results are in
[the v0.1 validation report](docs/V01-TRIM-VALIDATION-2026-12-13.md).
Existing research controls and detailed pass documentation remain in
[stage1/README.md](stage1/README.md).

## Stage 1

| Project / step | Files | Closure lines | LeanLean tokens | Compiled records |
|---|---:|---:|---:|---:|
| Nonvanishing / before module pass | 2924 | 441096 | 5842590 | 52554 |
| Nonvanishing / module pass | 2924 | 441096 | 5842590 | 52554 |
| Nonvanishing / declaration pilot | 2924 | 441085 | 5842447 | 52552 |
| Nonvanishing / bucket probes | 2924 | 441040 | 5841852 | 52534 |
| Nonvanishing / sweep (PR B) | 2924 | 439860 | 5822589 | 52496 |
| Nonvanishing / reference A (PR C) | 2924 | 437063 | 5771999 | 52344 |
| Nonvanishing / continuation A (PR D) | 2924 | 402864 | 5248718 | 49412 |
| Nonvanishing / generated-family relaxation (PR E) | 2924 | 399029 | 5187470 | 49092 |
| Nonvanishing / expected generated inventory (PR F) | 2924 | 399029 | 5187470 | 49092 |
| Nonvanishing / generated audit (PR G) | 2924 | 338757 | 4268818 | 44402 |
| GRH / before module pass | 803 | 299902 | 4512645 | 64741 |
| GRH / module pass | 803 | 299902 | 4512645 | 64741 |
| GRH / bucket probes | 803 | 299846 | 4511762 | 64737 |
| GRH / sweep (PR B) | 803 | 299720 | 4509749 | 64723 |
| GRH / reference A (PR C) | 803 | 298537 | 4492258 | 64528 |
| GRH / PR D–F | 803 | 298537 | 4492258 | 64528 |
| GRH / PR G, skipped | 803 | 298537 | 4492258 | 64528 |

[Stage 1 results and reproduction pins](docs/STAGE1-RESULTS.md).

## Stage 2

| Cumulative published S2 | Commands | Lines removed | LeanLean tokens removed | Net compiled records removed |
| --- | ---: | ---: | ---: | ---: |
| Nonvanishing folds | 241 | 293 | 17647 | 240 |
| Nonvanishing wrappers | 6 | 12 | 144 | 8 |
| GRH folds | 88 | 34 | 6840 | 118 |
| GRH wrappers | 0 | 0 | 0 | 0 |

[Stage 2 measurements, pilots and limits](docs/STAGE2-MEASURE.md).

## Verification policy

The openai/math Nonvanishing and readable GRH results are at the accepted kernel tier. RH archive results are at the rebuilt-kernel tier: every rebuilt module is built and kernel-replayed, axioms are audited and target statements are compared exactly. Unchanged modules come from the pinned upstream build; full baseline replay is pending. This is not accepted kernel assurance for the archive.

Baseline replay at export time: 8171/146440 proof-owner modules, observed 2026-12-10T14:36:27.777617+00:00.

## RH archive

| Tier | Modules removed | Net lines removed | Tokens removed | Status at 23:28 UTC |
|---|---:|---:|---:|---|
| accepted kernel, RH archive |0|0|0|unchanged baseline replay pending|
| rebuilt-kernel, A005 |71|4534|74838|all mandatory gates passed; includes prior A002|
| rejected, namespace-aware B |7341|461825|7399192|later source window aborted; no result|

[Archive report](docs/STAGE1-RH-ARCHIVE-2026-12-12.md). Accepted, rebuilt-kernel and projected savings are separate tiers; pending baseline replay is not accepted kernel assurance.

## Use and verification

See [Stage 1](stage1/README.md), [Stage 2](stage2/README.md), and the [archive gate specification](docs/STAGE1-ARCHIVE-GATE.md). Compiler and input revisions are pinned in the reports. Use bounded standard Ubuntu runners only in the public release repository; keep private hosting disabled.

This fresh-history source distribution excludes project archives, compiled baselines, caches and raw credentials. Evidence locations use portable placeholders. Sanitized evidence is a rendering: original hashes remain historical provenance, and EXPORT-MANIFEST.json maps original bytes to exported bytes. Re-run gates against the pinned inputs for independent validation.

Apache License 2.0; see [LICENSE](LICENSE) and [NOTICE](NOTICE).

### Maintainer review and patches

```sh
proof-reducer report ./project --target Namespace.main --out ./review
proof-reducer trim ./project --target Namespace.main --out ./trimmed \
  --keep ./keep.txt --emit-patches ./patches
```

`report` writes `report.md` and `report.json` with declaration names, source files,
line ranges, kinds and reference-based reasons. It builds a private baseline and
never edits the input. These are candidates, not a claim that every proposed
removal will elaborate: source reference data can omit namespace opens and other
elaboration dependencies. The patched-project kernel gate decides acceptance.

A keep file contains one fully qualified declaration name per line; blank lines
and `#` comments are allowed. Kept declarations and their compiled dependencies
are added to the protected cone, including definitions in otherwise unused modules.
Unknown names fail rather than silently losing protection.

Patch mode requires a clean committed Git input. It retains the original Lake
configuration and module layout while running the declaration passes; module
extraction is disabled so the patches remain suitable for the original repository.
It writes one patch per directory, `series`, and Markdown/JSON summaries. Every
patch is checked against the input commit independently. The complete series is
applied to a private copy and must pass build, stock kernel replay, axiom audit,
exact target statement diff and the source-exact/generated-audit inventory policy.
Only that complete series is verified; arbitrary subsets are not gate claims.
Both commands support `--resume`, compiler selection and the same resource limits
as `trim`. Report mode also accepts `--keep`.

The patch destination must not exist. It becomes a relative link to the sealed
patch series only after its gate passes, so an interrupted export can resume
without overwriting partial output.


Compiler pins share the `CompilerSpec` registry in `stage1/adapter.py`.
A new pin needs its official compiler commit and SDK SHA-256, a compatible
native-helper/stock-replay protocol and compiled-metadata codec, and a separate CI job certifying the
kernel, streamed-cone and unattended command fixtures. A compiler ABI change
belongs in a protocol implementation rather than corpus-specific code.
The 4.36.0 and 4.37.0-rc1 pins currently claim the kernel tier only.

The shared `.ilean` reader accepts wire formats 5 and 6, preserving reference
identities and locations. Unknown formats fail closed; no reference is dropped
to make a new pin pass. Newer-pin support here is for the Stage 1 CLI.

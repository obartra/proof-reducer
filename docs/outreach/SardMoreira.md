# SardMoreira local review

Input: [urkud/SardMoreira](https://github.com/urkud/SardMoreira/tree/2786449df1be8e744079aec91b2fdc7e9715264b), current main resolved on 2026-12-10.
Compiler: Lean 4.36.0. Mathlib: `883bd4ca0e5833c055051316e60e5ee67590ea61`.
Target: `dimH_image_le_sardMoreiraBound_of_finrank_le` in `SardMoreira/MainTheorem.lean`.
The input has 23 Lean files, 3,823 nonblank non-comment lines and 43,385 LeanLean tokens; these are whole-repository source counts, not an accepted closure reduction.

The README was read. No AGENTS.md exists at this commit. The project is being moved into Mathlib: ready material belongs in `ToMathlib`, small lemmas are welcome, and larger features should be discussed with the maintainer. Our reports and patches remain local; no upstream message, issue or PR was sent. Maintainers should review proposed deletion of APIs intended for upstreaming and protect them with `--keep` as needed.

The December 2025 “Theorem-level dependency graph” discussion and its 211-name attachment are reachable. The original script measures transitive compiled constants, with project-module filtering; it does not implement our surviving-source-reference and retention checks. The attachment is preserved with SHA-256 `557a41d592b68dc72dd479395035cb372936e6e521c5e606fd7958d61a21c88d`. Counts against today's report will be separated from names that moved or disappeared since the discussion.

[Archived discussion](https://github.com/leanprover-community/archive/blob/4a4a212bfcfdc1bd0bc5c675224bb8476fc6a5b7/zulip_json/239415-metaprogramming-/-tactics/Theorem-level.20dependency.20graph.json), [211-name attachment](https://leanprover.zulipchat.com/user_uploads/3121/WbXw40UCuQKWphvskVN16Iw8/unused.txt).

```sh
proof-reducer report https://github.com/urkud/SardMoreira.git@2786449df1be8e744079aec91b2fdc7e9715264b \
  --target dimH_image_le_sardMoreiraBound_of_finrank_le --out /work/sard-report
proof-reducer trim https://github.com/urkud/SardMoreira.git@2786449df1be8e744079aec91b2fdc7e9715264b \
  --target dimH_image_le_sardMoreiraBound_of_finrank_le --out /work/sard-trimmed \
  --emit-patches /work/sard-patches
```

Compiler certification passed on all five CI pins, including the two current-main pins. Run outcomes below distinguish diagnostic candidates from gated patches.

## Measured run

| Mode | Status | Command candidates | Final tier | Seconds |
|---|---|---:|---|---:|
| report | complete | 68 | baseline kernel; proposals unverified | 2965.233 |
| initial trim | unchanged source; no rebuild trials | 0 accepted | kernel, including empty patch set | 2659.610 |
| default-budget trim | complete | 68 accepted | kernel, including complete patched input | 5634.422 |

The historical list and current report share 44 names; 167 historical names are absent from this report and 24 current names are new to that list. This is a cross-commit diagnostic comparison, not a deletion-build claim.

Of the historical 211 names, 112 still appear in current root-package compiled records and 99 do not. 68 remain present but are outside this candidate list. A missing root record may have moved to Mathlib; this does not establish that it disappeared globally. The candidate source spans total 576 lines and 7237 tokens, an upper bound before rebuild/restore. Independent mapping validation agreed on 182/200 primary sampled records and 167/200 additional outside-cone checks. Its safety criterion passed: no proposed comparable local-source deletion mismatched the independent inventory; retained, unmapped and imported-helper-coordinate differences remain explicit. This is not complete agreement. [Name sets and comparison](SardMoreira.211-comparison.json).

## Short-budget trim and corrective run

The first trim completed the kernel gates on unchanged source: 0 accepted commands and 0 patches. It performed **0 deletion rebuilds**. There were 75 sweep withdrawals and 68 reference-A withdrawals on time admission, not compiler/proof failure. The selected budget was below the tool's fixed rebuild-plus-gate reserve. This does not refute the 68 diagnostic candidates. The command took 2659.610 seconds with 9229860864 bytes peak RSS. [Receipts and finding](SardMoreira.short-budget.json).

The corrective run used the normal 43,200-second budget, with the same source commit, target, compiler, transforms and mandatory gates. It completed without an intervention during the command. The earlier result and every receipt remain; choosing a corrective budget is a disclosed operator intervention.

## Final gated patches (R010)

| Step | Source commands accepted | Source lines | LeanLean tokens | Compiled records | Rebuilds |
|---|---:|---:|---:|---:|---:|
| Baseline, original root package | — | 3,823 | 43,385 | 655 | — |
| Sweep | 29 | 3,664 | 41,166 | 626 | 48 |
| Reference A / generated audit | 39 more | 3,247 | 36,148 | 573 | 2 |

The accepted source reduction is 68 commands / 576 lines / 7,237 tokens (16.68%) / 82 net compiled records. All 23 original source modules remain; 14 source files change in two patches, one for `SardMoreira` and one for `SardMoreira/ToMathlib`. Both independently apply to the pinned input, and the complete series passes build, stock kernel replay, axiom audit, exact target-statement diff and source-exact/generated-audit inventory. Final emitted-project gates also pass. Its extra import-only root is excluded from source savings. These are original-package patch-mode counts, not a module-extraction percentage.

The completed command took 5634.422 seconds and peaked at 9,508,634,624 bytes RSS. The report records 46 phase withdrawal entries; these are not a count of ultimately necessary commands. The sweep reached its 48-rebuild cap after accepting 29 of 75 proposals; reference A subsequently accepted 39 of the remaining 46, leaving seven retained. No source proof or statement was hand-edited.

Accepted source names overlap 44 of the historical 211. The final accepted set has 0 diagnostic names not accepted and 0 accepted names outside the diagnostic list. Generated-record changes use a different unit and are not silently added to that name comparison. [Accepted names](SardMoreira.accepted.json), [final report](SardMoreira.trim.json), [patch gate summary](SardMoreira.patches.json). Evidence and the patch series are attached to result R010 at the v0.2.0 release; nothing was posted upstream.

Operator actions for this corpus: one immutable-runtime coordinator handoff after the original report (no source edit or report restart), and one retry after the caller selected an insufficient budget. The corrective command itself was unattended.

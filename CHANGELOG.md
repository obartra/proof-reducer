# Changelog

## Unreleased

- `trim --quick` takes much less time for its last check on Lean 4.35 and later. It compares the statements itself, and has nanoda check every proof. nanoda is an independent checker that ships with Lean. If it doesn't accept the result, Lean's own checker decides. The default run hasn't changed.
- On Lean 4.34 and earlier, `trim --quick` no longer checks Mathlib again, which could take 15 minutes. It compares your Mathlib files with a [published list](stage1/checked_mathlib/README.md) instead. A public run checked every proof in those Mathlib releases. The report says how many files match, and which packages it only trusted. Add `--recheck-dependencies` to check them on your computer.
- `trim --quick` is also faster if you keep a definition. It used to take longer than the default run on some small projects.
- `trim` asks for less free disk space before it runs Comparator. It could stop after a long run, even though there was enough.
- `trim --quick` failed with "candidate compiled inventory has unexpected modules" if a Comparator file lists definitions as well as theorems.
- On Lean 4.35 and later, the comparison of the result with the original could wait for Lean's own check of the result. They run at the same time again if there is enough memory. This broke in 0.10.0.
- `trim` needs far fewer builds to remove lemmas that a proof can use without naming them, such as `@[simp]` lemmas proved by `rfl`. If a build fails without them, `trim` asks Lean which ones the failing proofs used and puts back only those. On a project with 32,000 lines, two builds do what used to take eight.
- `trim` now asks Lean the same question about every removal, and compares full names. On a project with 160,000 lines, 4 builds do what used to take 30.
- The default run removes more. If its check misses a hidden helper that Lean made, `trim` asks Lean which proof made it and puts back only that one. It used to put back everything that it had removed from that file.
- The full check accepts that a hidden helper of a definition disappears or moves, if Lean confirms that only proofs refer to it. An example is `List.lookup.eq_def`, which Lean stores when a proof unfolds `List.lookup`. `trim` used to keep such proofs only to keep their helpers. On two large test projects, the default run and `--quick` now give the same source files. See [Gate policy](docs/GATE.md).
- `trim` works if a target needs a definition with `unreachable!`, `panic!` or `assert!`. Lean stores the line number of these in the definition, so it changed whenever `trim` removed something above it, and the check rejected the result. `trim` now leaves blank lines there.
- With a Comparator file, `trim` starts from the module that the file names. If another module declared the same names, it used to load both and stop.
- `trim` failed with "unknown constant" if it removed a module `A.B`, kept `A`, and something `A.B` used was gone. Lean's checker also reads leftover compiled files below `A`, so `trim` now deletes them first.
- `trim --quick` no longer needs Comparator if only the hidden number of a variable that nobody named has changed.
- `trim --emit-patches` works on a project whose plain `lake build` already fails. It builds every module by name instead and says so in the patch summary ([#76](https://github.com/obartra/proof-reducer/issues/76)).
- The last line of `trim` no longer counts the file that it adds to the result. It could say "Nothing to remove" after removing one line.
- If results come from two files that declare the same name, the error says which files and which name. It used to say that the project had failed Lean's checks.

## 0.10.1

- `proof-reducer trim` needs no options in a project with one Comparator file. It keeps every result that the file lists, and writes to a new `-trimmed` folder next to the project. `report` works the same way. If there are several Comparator files, choose one with the new option `--comparator`.
- Without `--out`, `trim` uses that same folder. It used to need the option.
- If there is nothing to remove, `trim` says so. It used to count the small file that it adds, as in "2 files → 3".
- New option `proof-reducer --version`.
- The README and the website show how to install with one `uv` command, and how [lean-strip's options](https://obartra.github.io/proof-reducer/docs/from-lean-strip/) match up.

## 0.10.0

Thanks to Carlo Perassi (@carlok) for adding Lean 4.37.0 and 4.37.1 ([#98](https://github.com/obartra/proof-reducer/pull/98)), fixing two commands ([#97](https://github.com/obartra/proof-reducer/pull/97)) and finding nine tests that CI never ran ([#100](https://github.com/obartra/proof-reducer/pull/100)).

**Faster**

- `trim` runs every check it did before in much less time. It uses the Mathlib files that your project already has, reads your compiled files once, compiles its Lean helpers, and no longer compares the original with itself. With memory to spare, it also plans and builds the result while Lean checks the original.
- On Lean 4.34 and earlier:
  - `trim` checks dependencies such as Mathlib once, not once for the original and again for the result. It saves a hash of every compiled dependency file, and later runs with the same files skip that check. It still checks all of your project's own modules every time. Use `--recheck-dependencies` to check everything again. See [Stock replay scope](docs/GATE.md#stock-replay-scope-by-lean-version).
  - `trim` checks a project's own files in several processes at once. On a project with 12 files, that took 89 seconds instead of 241 on a Mac, and used a fifth of the memory.
  - A project with many files can get one check of everything. Lean then loads Mathlib once, not again for each file.
- The final comparison no longer checks proofs that Lean's own checker already checks in the same run. On a project with large computed proofs, that step took 4 seconds instead of 465. It still checks any other proof itself.
- A project with a `comparator.json` file gets one check of all its results together, not one for each file.
- On Lean 4.35 and later, Lean starts checking the result while it still checks the original, if there is enough memory.
- `trim` asks Lake for a project's settings once, not before every step. With Mathlib, each time takes about a second, and a small project has about 20 steps.
- When a build breaks, `trim` needs fewer builds to find what to put back. It learns from every file that failed, not from one group at a time.
- New option `trim --quick`. Lean's Comparator checks only the result: the same statements, no new axioms, and proofs that the kernel accepts. The original's own proofs aren't checked, and neither is the list of removed helpers. The report says so.

**Removes more**

- `trim` deletes a file when nothing is left in it. Each file that imported it gets the imports that it passed on. `--trim-imports`, `--only internal` and patches keep such files.
- `trim` tries to remove unused lemmas that Lean can use without naming them in a proof, such as `@[simp]` lemmas proved by `rfl`. If the build breaks, it puts back the ones that it needs. It stops trying after five minutes, or a tenth of the time that the original took, whichever is longer.
- `trim` removes `#print` and `#check` lines, which only show a message. A theorem no longer stays because such a line mentions it.

**Easier to use**

- Supports Lean 4.35.0-rc4, 4.36.0-rc1, 4.36.0-rc2, 4.37.0-rc2, 4.37.0 and 4.37.1.
- Long runs show their progress on stderr. Use `--quiet` to hide it. A successful `trim` ends with the number of files and lines before and after.
- Errors say what went wrong and what to do next. They show Lean's first error, suggest the theorem name you may have meant, and give the command to try again. Most end with a short prompt, so you can paste the whole message into a coding agent.
- `trim` can use dependencies from a `.lake/packages` folder that is a link. A copy of a result still finds the run's dependencies.

**Fixed**

- Removing lines could change a universe name that Lean made up, such as the one in `Foo.noConfusion`, and `trim` then rejected a correct result. Such names end in a counter, and are now compared by position. Names that people wrote must still match.
- Removing a definition by cases could move its hidden helper to another definition, and `trim` then rejected a correct result. The Batteries example in the README failed this way in 0.9.0.
- `trim` no longer stops when removing code also removes a hidden helper that it can't explain. It puts back the code behind that helper and tries again. The check is as strict as before.
- On macOS, `trim` stopped if part of an earlier run was deleted. It can reuse that run's build to save time. If any of it is missing or changed, `trim` now builds from scratch.
- `trim` could fail when Git is set to use SSH for GitHub addresses. Lake then changed a Git setting every time it started, and two checks at the same time could fail on Git's lock.
- `trim` failed on a new Lake project with no Git commits yet, and on projects that contain a number with more than 4,300 digits.
- The experimental `stage1.statement` and `stage1.certify` commands stopped with a Lean error in every version since 0.7.0.

## 0.9.0

- `trim` removes much more unused code:
  - Lemmas and instances with attributes such as `@[simp]` go when the type or definition they are about goes. They used to keep it alive.
  - Other unused lemmas and instances with attributes go too, if a proof that used one would name it. Lemmas proved by `rfl` and coercions leave no trace, so they stay with the code they are about.
  - Types with a `deriving` clause can be removed.
  - A variable called `n` no longer keeps every declaration whose name ends in `.n`. A short name only counts where its namespace is open.
  - `variable` lines and separate `attribute [...] name` lines go when only removed code needs them. They used to keep the types and lemmas they mention.
  - Empty `namespace ... end` and `section ... end` pairs go too, with the `open`, `universe`, `set_option`, `include` and `omit` lines that nothing uses any more.
  - Declarations after `omit ... in`, `include ... in` or `variable ... in` can go too, with or without attributes.
  - A variable name just before `:=`, as in `have h : 0 < y := ...`, no longer keeps an unused field with that name.
  - Helpers that Lean stores under a private name are linked to their declaration, so they no longer hold it back.
- Fixed a false rejection when removing one proof made another create its own equation lemma for a function that Lean generated, such as `Foo.ctorIdx.eq_1`.
- Fixed files with Windows line endings. `trim` kept some unused declarations there, because Lean's positions skip one byte a line.
- Supports Lean 4.32.0, 4.33.0-rc1, 4.34.0-rc1, 4.34.0, 4.35.0-rc2 and 4.35.0-rc3.
- `trim` now uses the whole machine by default: every core that has 4 GiB of memory, and 80% of physical memory. Use `--jobs` and `--memory-gib` to limit it. The defaults used to stop at four jobs and 36 GiB.
- `trim` is faster and needs less memory. It no longer checks the original project against itself twice, runs an extra proof check that only helped with planning, or checks shared proofs again when one target's file imports another's. It reads only your project's compiled files to plan, not every dependency.
- With several targets, the final proof check runs once for all of them if Lean can import them together. It used to check their shared dependencies again for each file that defines a target. On a project like zeta23, that meant replaying almost the same 10,000 modules several times.
- Keeps the solution module that a Comparator file names when all its results are targets, even if that module only has imports. The project's own Comparator check still works on the result.
- Fixed a false rejection when a Comparator challenge repeats a definition that `trim` removes from the solution. The check treated the challenge's own copy as removed too.
- `--target` accepts a Comparator file, such as `--target entries/A/comparator.json`, and keeps every result it lists. Comparator files in subfolders are now found, so a file that states the same results again no longer stops the analysis.
- `--target` accepts definitions, structures and other types, not only theorems. The final checks compare the whole definition.
- Needs far less free disk space to start. It used to need more than 26 GB on a Mac, or 71 GB on an external drive. It now leaves 5 GiB free, plus 5 GB on a Mac and what the next step needs. Use `--min-free-gib` to leave more.
- `--memory-gib` no longer has a 36 GiB maximum.
- A stopped run can resume with different `--jobs` and `--memory-gib` values. This helps if it ran out of memory.
- Fixed a slow final proof check. It used one worker on Linux, and on a Mac in use, whatever `--jobs` said, and never more than five. It now uses as many workers as `--jobs` and the memory budget allow. To keep one worker while you use a Mac, set `PROOF_REDUCER_IDLE_AWARE=1`.

## 0.8.1

- Fixed a false rejection after removing a proof that unfolds a definition from a dependency such as Mathlib. Lean stores equation lemmas for that definition, such as `Polynomial.cauchyBound.eq_1`, in the module that used it, and they disappear with the proof. The inventory check now accepts this under the same conditions as `congr_simp` helpers: a pinned dependency must define the parent, and Lean must confirm the lemma in the original project.
- Fixed a false rejection in the final audit after removing a proof that unfolds a definition by cases. Lean stores a private matcher splitter, such as `word.match_1.splitter`, in the module that unfolded it. It can now disappear, or move to another module, if Lean confirms that only proofs refer to it.
- The final audit now reports every rejected helper change together. It used to stop at the first one.

## 0.8.0

- New `proof-reducer split` command. It cuts the files that a proof imports before the first build, so a proof that is too large to build may fit on an ordinary computer. It writes a Git patch for you to build and check. See [Splitting before the first build](docs/SPLIT.md).
- `--baseline-seconds` can now exceed six hours. The original project's build and checks share this limit, and a large project could need more. A run that stopped at the limit can resume with a higher `--baseline-seconds` and `--max-seconds`. It keeps the modules it already compiled.
- Fixed a false rejection after deleting files. Lean can compile the same helper theorem into several modules, and it names the first one it loads as the owner. Deleting a file can change that order while every copy stays the same. The new owner can be a dependency such as Mathlib. The inventory check now accepts this when every surviving copy agrees on the new owner. Each copy is still compared on its own with the original.

## 0.7.1

- New `--lake-update` option for `report` and `trim`. Some projects patch their dependencies in a hook that runs only with `lake update`. With a committed `lake-manifest.json` the tool never ran that hook, so the baseline failed to build with missing imports. The option runs the setup in the private copy first ([#70](https://github.com/obartra/proof-reducer/issues/70)).
- Locked revisions and project files must stay the same after the setup. The gate requires identical dependency changes in the baseline, the reduced project and the fully patched input.
- Earlier versions could not return a wrong result here. The run stopped before any removal.

## 0.7.0

### Correction to the target statement check

- Earlier versions compared target statements as printed text. Lean's printer replaces deeply nested terms with `⋯`, so two different statements could print alike. In a small project built to trigger this, a target changed from `∃ n, n = 82` to `∃ n, n = 81` and the gate passed. It needs project syntax whose expansion depends on a removed declaration, together with a very deep statement ([#66](https://github.com/obartra/proof-reducer/pull/66)).
- The gate now compares each target's complete compiled type, universe parameters and kind.
- The published kernel tier results were checked again from their saved evidence, and no target statement changed. The v0.2.0 archives hold printed statements without compiled types. In those, every `⋯` stands for a proof whose proposition is visible in the statement.
- **Upgrade if you rely on v0.6.0 or earlier to check statements.** The gate policy changed, so start a new run instead of resuming an old one.

### Verification

- On Lean 4.33 and 4.34 the gate now runs `leanchecker --fresh` in addition to the ordinary replay. It covers every target module and its transitive imports. Each fresh replay also rechecks Lean's core library, so it takes at least about a minute and far longer on large projects. Receipts record the time and memory used ([#56](https://github.com/obartra/proof-reducer/pull/56), [#55](https://github.com/obartra/proof-reducer/pull/55)).
- The gate accepts a changed number in a generated proof name such as `_proof_3` when the replayed kernel certifies both proofs and their types match ([#66](https://github.com/obartra/proof-reducer/pull/66)).
- Trims now handle congruence theorems that Lean generates for declarations in a dependency. Each affected copy is checked in its own module ([#37](https://github.com/obartra/proof-reducer/pull/37), [#53](https://github.com/obartra/proof-reducer/pull/53), [#58](https://github.com/obartra/proof-reducer/pull/58), [#63](https://github.com/obartra/proof-reducer/pull/63)).

### Trimming

- After a failed candidate build, `trim` uses Lean's errors to choose which removals to restore. It then tries to recover the restored items when they matter, and keeps time for the final checks ([#48](https://github.com/obartra/proof-reducer/pull/48)).
- Projects can have several Comparator configurations, and targets can lie outside them ([#52](https://github.com/obartra/proof-reducer/pull/52)).
- Kernel tier supports Lean 4.34.0-rc2 ([#42](https://github.com/obartra/proof-reducer/pull/42)).
- An optional cached build with an unsafe link is now skipped instead of stopping a repeat run ([#43](https://github.com/obartra/proof-reducer/pull/43)).

### Results

- [zeta23](docs/ZETA23.md) keeps 50 targets, including the independent Lemma R tightness result and the weaker forms of B to E. The extract saves 116,262 of 1,101,088 closure tokens (10.56%).
- [MarkoffModP](docs/MARKOFFMODP.md) keeps 14 targets. The extract saves 209,862 of 1,030,553 closure tokens (20.36%). The reduced project and the applied patches both pass, which resolves [#36](https://github.com/obartra/proof-reducer/issues/36).
- The six-target NFWeakPartition `cleanup` removes 10,874 declarations and saves 1,004,244 closure tokens. Only `main` needs a keep entry.
- [AxiomMath](docs/AXIOMMATH.md) saves 240 of 80,421 closure tokens (0.30%) across four targets. The original project has little unused code.

## 0.6.0

### Selection and changed defaults

- **Patch output now defaults to `cleanup`.** Use `--emit-patches DIR --profile extract` to keep the broader selection. Reports and reduced projects default to `extract`. Import trimming still requires `--trim-imports`.
- Cleanup considers unused declarations in numbered families with at least 20 members after replacing digits. It leaves documented items, numbered statement names and very short names for review. Use `--include` with a declaration or module to opt in. A project can commit `.proof-reducer-keep` to preserve choices across runs.
- Cleanup also keeps numbered names containing a statement word inside a longer name, such as `Theorem5Statement` or `lemma_2_1_claim_3` ([#44](https://github.com/obartra/proof-reducer/pull/44)).
- Reports group generated-looking and other candidates, quote documentation matches and warn about theorems with no recorded callers. Such theorems may be independent results. Include every result you need as a target. Build hints also recognize partially qualified names.
- An empty cleanup writes a report without building a candidate or emitting patches. With `--trim-imports`, it still checks imports. Patch cleanup removes adjacent blank space while preserving unrelated spacing.
- Use `--timings` to record measurements. A bare `--profile` remains a timing alias. Use a profile name to select removals.

### Verification and reliability

- Selection treats complete mutual blocks as a group and protects partially used blocks. After a failed removal probe, trim rebuilds the chosen sources before final checks.
- The [gate guide](docs/GATE.md) now distinguishes stock replay on Lean 4.33 and 4.34, which checks selected root modules with imports as context, from target-export replay on 4.35 and later supported pins, which includes reachable dependencies.
- Native fixture jobs run separately by Lean pin. The command supervisor wakes when a subprocess exits. Stage 2 reads its toolchain directory from `PROOF_REDUCER_TOOLCHAINS`.

### Experimental features

- On Lean 4.36, `stage1.statement` and `stage1.certify` support a standalone challenge and certificate for a single module without project dependencies. The verifier checks integrity and leaves no definition holes open in Comparator.
- `stage1.project_certify` checks a deletions-only patch against a pinned original using matching target exports. The [examples and Linux checks](certificates/README.md) cover multiple files and targets, tampering and a Mathlib example. The PolylogIntegrals demonstration is an extract for one of sixteen identities.
- The `report --fast` options `--aggressive` and `--analysis-batch-commit` remain experimental. Neither enables trimming.

### Documentation and results

- The quickstart and versioned reference include a Lean example, searchable commands, machine-readable CLI metadata and schemas. The site adds direct navigation, reading outlines, keyboard search controls and Linux browser tests. Public technical reports distinguish proposals from verified reductions.
- Benchmark tables now identify targets and lead with the six-target NFWeakPartition `cleanup` result. The published zeta23 `extract` figure covers the original **17 targets**. A 34-target run is pending.

### Known limits

- [#36](https://github.com/obartra/proof-reducer/issues/36) MarkoffModP stops at the generated declaration inventory check for dependency-owned helpers.
- [#38](https://github.com/obartra/proof-reducer/issues/38) Patch mode can load conflicting challenge declarations when the target list extends beyond a Comparator configuration.
- [#40](https://github.com/obartra/proof-reducer/issues/40) Lean 4.34.0-rc2 is unsupported. Lean 4.34.1 is a different pin.
- [#41](https://github.com/obartra/proof-reducer/issues/41) On macOS, a repeat run can stop with 'a retained Lake build link escapes the copied build directory'. Use a new `--cache-dir`.

## 0.5.1

[Optional import trimming](https://github.com/obartra/proof-reducer/releases/tag/v0.5.1) adds `--trim-imports` after declaration selection.

## 0.5.0 (2026-12-17)

Support parser-checked contextual declarations. See the [three corpus results](https://github.com/obartra/proof-reducer/releases/tag/v0.5.0).

## 0.4.1 (2026-12-17)

Fast reports use root-package analysis. Trim avoids duplicate failed builds and shares dependency loading within each definition audit. See the [release notes](https://github.com/obartra/proof-reducer/releases/tag/v0.4.1).

## 0.4.0 (2026-12-16)

Added opt-in root-package analysis for `report --fast --root-analysis`. It reads existing compiled inputs. The default planner and verification requirements stayed unchanged. Fresh kernel checks reproduced the accepted edits on Batteries, SardMoreira and zeta23, including the complete SardMoreira patch series.

See the [release notes](https://github.com/obartra/proof-reducer/releases/tag/v0.4.0) for timing conditions and limits.

## 0.3.1 — 2026-12-15

Parser-certified compiler attributes no longer blanket-protect unused definitions. Batteries accepts 46 commands; SardMoreira 69 and zeta23 502 pass the same implementation, including Sard patches. Scoped miss-set recall is 28/28 Batteries names and 0/47 Zeta names; protections and context-dependent failures are explicit. Cold timing remains incomplete.

See [release notes](https://github.com/obartra/proof-reducer/releases/tag/v0.3.1).

## 0.3.0 — 2026-12-15

- Make merged trimming the default, retaining `--slow`; keep `report --fast` analysis-only.
- Protect root target-dependent data and computational helpers by exact identity; use kernel-certified proof irrelevance for propositions. Pinned dependency bodies remain outside the hash boundary, with stock replay and complete axiom checks mandatory.
- Keep independent challenge and solution audit environments separate and supply frozen trusted challenge sources to every standalone comparison.
- Bound measured replay concurrency by the explicit worker request and idle cap without raising memory limits.
- Accept Batteries 13 and SardMoreira 69 command removals, including both Sard patches. Mark Zeta23 resource-incomplete, and recall/cold measurements partial.
- Add source-command categories, report-only internal filtering and public API proposals. Leave SQLite batching off by default; no end-to-end benefit was established.

See [release notes](https://github.com/obartra/proof-reducer/releases/tag/v0.3.0) for scopes, limits and validation.

## Earlier unreleased work included in 0.3.0

- Share compiler-isolated download and native-reader caches and COW-clone exact
  verified baselines while rerunning all baseline gates.
- Enforce resumable volume-growth and cumulative six-hour baseline limits.
- Preserve finished scratch by default; record an exact cleanup proposal.
- Expand disk accounting and provide the SardMoreira maintainer summary.

## 0.2.0 — 2026-12-11

- Add read-only `report`, gated per-directory `--emit-patches`, and `--keep` protection.
- Support Lean 4.36.0 and 4.37.0-rc1 through the shared compiler interface and `.ilean` wire-format reader; certify each in a separate kernel CI job.
- Avoid repeated whole-root imports for a full-package baseline; preserve every build and proof gate.
- Propagate the CLI's supported Python interpreter to project cache hooks.
- Measure leaner and `#show_unused` on zeta23 and Batteries, and record current-main outreach, including failed runs.
- Add permanent result IDs, release evidence bundles, citation and contributor guidance. Separate user documentation from historical work records.

## 0.1.1

- Repair number/word spacing in documentation.
- Split public CI into pure checks, compiler-specific kernel jobs and full tier, with toolchain and Mathlib caching.

## 0.1.0

- Package the existing Stage 1 passes as unattended, checkpointed `trim` with kernel gates and per-pass reports.
- Publish Nonvanishing, GRH, zeta23, DeepMind and Batteries measurements; retain the RH archive's weaker rebuilt-kernel distinction.

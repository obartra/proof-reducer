# Method

If you’re reviewing a proposed deletion, this guide explains how the tool chose it and why it may have kept other code that looks unused. For the checks on the finished project, see the [verification policy](GATE.md).

The unit of reduction is a source command, not an arbitrary compiled constant. A declaration can generate equation lemmas, match helpers and copied compiler families; deleting just one compiled name does not necessarily correspond to a valid source edit.

The command copies a pinned input, resolves Lake dependencies, tries available caches and builds a baseline. It streams compiled module data to compute the target's proof-owner cone. The normal module pass retains the target's import closure and removes root-package modules outside it. Dependency packages are excluded from reported source counts. Emission adds an import-only default library; that synthetic file is reported separately from source savings.

Within the closure, compiled records are mapped to source commands using `.ilean` declaration ranges and source inventories. The sweep proposes eligible out-of-cone commands with all their generated constants outside the protected cone. Syntax, initialization and unmapped commands always stay. A lemma or an instance with attributes can go when a proof that used it would name it, or when the definition it's about goes. Source references from surviving commands are added transitively to reach a fixpoint. References from other deletable commands do not alone make a command necessary. Mapped generated-family references do not protect an otherwise eligible authored command; their changes are recorded separately.

`trim` then tries unused lemmas that Lean can use without naming them, such as `@[simp]` lemmas proved by `rfl`. Only a build can show that nothing needs them, so it tries to remove them all at once. If that build fails, `trim` asks Lean which of the removals the failing proofs used, and puts back only those. If Lean can't say, it searches with more builds. That search stops after five minutes, or a tenth of the time that the original took, whichever is longer. A file with nothing left in it goes too, and the files that imported it get the imports that it passed on.

`unreachable!`, `panic!` and `assert!` store their line number in the compiled definition, for the error message. If `trim` keeps such a definition and removes something above it, it leaves blank lines there. The definition stays on its line, so it compiles to the same thing.

A proposed deletion is accepted only after build and mandatory proof gates. If Lean can’t say what a failed batch needs, `trim` splits the batch and restores the culprits. A failed source build is not a kernel unsoundness finding, and a time-admission withdrawal is not proof of necessity. The source plan remains exact for authored anchors and unknown records. Mapped non-source generated appearances, disappearances and ownership changes are audit events.

Review mode retains the full root-package module layout. `report` stops with a diagnostic list; `trim --emit-patches` applies the existing declaration passes, exports per-directory diffs against the input commit, then reapplies the complete series in a private copy and gates it. A keep file seeds additional protected declarations and dependencies. The input is never edited. See [gate policy](GATE.md) for the assurance boundary.

Source-constant reference data is incomplete for elaboration: namespace-only `open` commands, notation and tactic behavior may depend on imports without recorded constant uses. Reference closure is an upper bound on eligibility, not a substitute for rebuilding. A target-statement check does not promise that all non-target API clients still compile.

Lines exclude blank lines and comments. LeanLean tokens use the repository counter consistently before and after a pass. Compiled records may include repeated copies of a constant in module environments; their count differs from source commands. Whole-package extraction and within-closure declaration savings have separate denominators. See the [results](https://obartra.github.io/proof-reducer/benchmarks/).

## Bounded disk use

`--cache-dir` selects a stable shared cache root. Its subdirectories bind the
exact compiler pin, compiler commit, OS and architecture. Mathlib/Lake downloads
are content addressed; native readers also include their source hash. Mutable
project and dependency build workspaces stay isolated. On APFS, an exact
verified baseline can seed the next workspace by copy-on-write clone; its
identity, gate and compiled root-artifact hashes are checked first. The new
workspace still runs the complete baseline build and every kernel gate. No
writable build tree is shared between runs. Existing caches are not erased or
moved automatically. Use the same cache root for successive runs and outputs.

`--max-run-bytes` defaults to 100,000,000,000 bytes. The limit measures the maximum
observed decline in real filesystem free space from the original starting sample,
including shared-cache writes, APFS metadata and other writers on that volume.
It does not sum cloned folder sizes and is not an exclusive ownership estimate.
Other writers may therefore make a run stop early. Admissions reserve the next
step's estimated writes and the shutdown reserve; the live supervisor stops
before the limit. The starting sample and high-water mark survive `--resume`.
The run also stops before it leaves less than `--min-free-gib` free, 5 GiB by default. On macOS it keeps 5 GB more in reserve, because the system may grow its swap files.
`report.json` records the cap, samples, accounting rule and cache locations.

The baseline phase has its own cumulative limit, six hours unless you change it
with `--baseline-seconds`, within the overall command budget. An
interruption does not reset the baseline clock.

Finished scratch is preserved by default. Each terminal run writes
`finished-scratch.json`, listing unpublished candidate build payload and every
protected result link. `--erase-finished-scratch` explicitly opts into deleting
that unreferenced build payload after the command finishes. It retains source,
setup state, traces, dependency caches, logs, receipts, provenance and evidence;
a surviving setup reference blocks cleanup. Free space is sampled before and
after an authorized cleanup, so shared APFS blocks are not reported as a gain.

On macOS, `--memory-gib` now bounds both owned resident memory and the process
tree's physical footprint (`ri_phys_footprint`), including paged memory. A
checker can have low RSS while macOS pages its heap to internal swap; either
limit stops the owned job. External TMPDIR/cache placement does not redirect
that swap. Both peaks are reported, and the internal free-space guard still applies.

## The merged candidate

This has been the default since 0.3.0. The first version of the method remains
available with `--slow`. `trim` computes one greatest removable fixpoint from the
target cone, every root-package compiled term, and surviving source-command
references. Syntax, initialization, unmapped consumers and in-cone source owners
remain anchors. Definition-name selectors and parser-attested local binders are
distinguished from uses; unknown macro/elaboration spellings remain protected.
One parser context validates candidate command spans without elaborating them.

Before a source candidate is built, a separate helper loads the pinned compiled
constants, excludes the proposed removals, and replays the remaining root-package
declarations with Lean's stock `Environment.replay` operation against an
external-only import seed. It rejects source anchors or planned removals already
present in that seed. Imported generated theorem copies are recorded and must
satisfy the stock replay operation's exact duplicate-theorem condition. This is
additional planning evidence, not the final candidate gate.
Unsafe/partial handling matches the stock replay operation and is recorded.

The source build combines module extraction and declaration edits with output
configuration. On a source-build failure, restoration splits by modules and
strongly connected reference clusters; every trial is dependency closed. An
inventory rejection is handled in the same way. Lean's name for a hidden helper,
or the compiled code that uses it, usually shows which removal to undo. No
inventory/gate rejection is reinterpreted as a successful source trial. The
final generated-inventory plan is frozen before its successful build. Source
anchors and unknown records remain exact; generated changes are recorded.
The emitted artifacts, complete stock replay, axiom audit and exact target
statement comparison remain mandatory.

For Lean 4.32 to 4.34, the merged path invokes the stock checker once with all
required module prefixes. The checker deduplicates overlapping prefixes;
its successful verbose receipt must name every required module. This removes
redundant replays without omitting any module from the final gate. The `--slow`
path retains separate invocations. Small-project analysis uses an imported cone
and reads only local compiled records for other surviving-command dependencies;
larger projects stream the cone (`--stream-threshold`, default 64 root modules).

`report --fast` uses the compiled/source analysis without a baseline build,
dependency-cache fetch, source deletion or candidate gate.
It requires local compiled data, reports candidates rather than accepted
removals, and does not authenticate whether those artifacts are fresh. Precision
must be measured against gated results, including the original path's bounded
withdrawals rather than treating every withdrawal as necessary.

The merged parser restores imported scoped notation named in the immutable
source prefix, without elaborating commands or expanding macros. A parse
failure remains a conservative retention, not proof that a declaration is
needed. Local helpers omitted from declaration ranges need an exact compiled
owner and authenticated definition-reference selector inside the enclosing
command; they become explicit source anchors and planned keys.

Numbered `_abel` helpers use the same generated-family audit as numbered
`_simp` helpers. Mathlib's [Abel tactic at the measured pin](https://github.com/leanprover-community/mathlib4/blob/51e6992efd06126df61a496bebf8f49482a4e129/Mathlib/Tactic/Abel.lean#L446)
creates these with `mkAuxTheorem`; a unique mapped source parent is required.
Authored anchors take precedence, and unrecognized records remain exact.

Definitions by cases can share a hidden `_sparseCasesOn` helper, which Lean
names after the first one in the file. Removing that definition moves the helper
to the next one that uses it. The same audit covers these helpers. A target's
statement and the definitions it uses must still match exactly.

Patch verification can reuse a native inventory only when source, every
root/dependency compiled artifact, the native helper and the successful gate
binding match cryptographic hashes. Changed or unbound contexts use the native
reader. This caches analysis only: patch application, source build, inventory
comparison, stock replay, axiom audit and exact statements still run.

## LeanLean token metric and scopes

`stage1.leanlean_tokens.count_lean_tokens_in_source` applies the repository's
small Lean Refactor lexer. It removes nested block comments, line comments,
docstrings and whole import-command lines before counting. The remaining
source includes statements, proof bodies, definitions, attributes and other
commands. Runs of letters/digits and `._'` form tokens; punctuation is split
and the counter's fixed operator table rejoins operators. Empty whitespace
fields do not count. This is a source-size metric, not an LLM tokenizer or
the number of elaborated constants. The same counter hash must be used for
before/after numbers.

Closure scope counts only root-package modules in the targets' import
closure; dependency-package source is excluded. Whole-package scope counts
every root-package source module. Patch mode preserves that layout and
reports both scopes. Synthetic output-library files are identified
separately. A whole-package reduction must not be divided by closure tokens.

## Policy-bound resume

Current run identities bind the gate-policy revision. `--resume` preserves
the original wall and storage budgets and refuses a different policy, including
a completed legacy receipt without that revision. Resume it with its frozen
runtime, or use a fresh output and the explicit authenticated baseline option.
An old kernel receipt is never silently upgraded to a newer body/helper audit.

Time already spent counts after a resume. If a run stopped at a time limit, repeat
its command with `--resume` and a higher `--baseline-seconds` or `--max-seconds`.
LeanLean tokens exclude import commands; the separately reported nonblank,
non-comment source-line metric includes import lines.

## Source-command categories and internal-only scope

Category counts use authenticated mapped source commands, not constant names or
all parser commands in the file. `internal` currently requires an explicit
`private` modifier on an ordinary command. A public declaration's generated
private helpers do not make that public source command internal. Non-private
lemmas and definitions are separate categories; these labels are not a promise
about exported API stability. Examples, diagnostics and unknown syntax are
labelled when mapped; missing mappings are not counted as zero occurrences.
Unknown wrappers and attributes are retained by the internal filter.

`--only internal` restricts the existing eligible set; it does not make a
protected declaration eligible. Whole-module removals are disabled. After the
category restriction, dependency closure runs again so that a kept public caller
retains its private callee. The exact source hash, command extents, category
policy and resume arguments are bound before editing. The same full final build,
source/unknown inventory, stock replay, axiom and statement gates remain required.
Generated co-removals are audited separately from source-command category counts.

Diff hygiene that would remove comments,
blocks, `open` or `variable` commands remains deferred; guessed extents and
unverified elaboration dependencies are not exempted from the gate.

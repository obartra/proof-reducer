# Gate policy

The canonical tier name is **kernel**. Historical “accepted kernel” used the
same checks and is an alias, not a stronger tier. Published historical
receipts retain their original labels. Gate-policy revisions are recorded
separately: the new dependency-body invariant is not retroactively claimed
for old results.

A successful `trim` or fully patched input must build, replay in the stock kernel, pass the allowed-axiom audit and retain exactly the baseline's elaborated target statements. The command reports kernel tier. Build alone, a static report or an intermediate candidate does not meet this gate.

The baseline binds source commit and source hashes, compiler identity, dependency pins, target names and statement types. The adapter checks the official compiler commit. Source inventories require the planned authored-command changes exactly; unknown compiled records must also match exactly. Compiler-generated non-source families are mapped to source owners, and every appearance, disappearance or owner change is recorded in provenance. A source declaration named like a generated helper is not exempt.

With `--lake-update`, the baseline also binds local dependency changes. The tool
runs `lake update` in its private copy, so the project's update hook can patch
its dependencies. No locked package may change its source or revision, and no
project file may change. Each Git dependency must stay at its locked commit. A hash covers its
differences from that commit, including new files that Git does not ignore. The
baseline, the reduced project and the fully patched input must all match that
hash. The gate records it with the names of the changed packages. The patched
dependency code is trusted in the same way as any other dependency source.

Before merged builds, the planner records unmapped baseline theorem copies named
`parent.congr_simp`, `parent.eq_def`, `parent.eq_unfold` or `parent.eq_N` only
when a unique pinned Git dependency supplies the parent. The equation lemmas can
also be private to the module that holds them. Their prefix must name that module.
The dependency's Lean source must match the manifest revision, or the changes
recorded by `--lake-update`. Its .ilean
selection must spell the parent, including an exact fully qualified match for
`_root_.` names. The source, .ilean and .olean hashes bind both copies.
A recorded occurrence may disappear. If its removal changes the canonical
owner, every surviving module must have held an authenticated copy in the
baseline. So must the old module, unless the whole file is a planned cut.

Unfolding a definition by cases makes Lean store a splitter for its matcher,
under the private prefix of the module that unfolded it. The splitter is a
definition, so proof irrelevance doesn't cover it. Removing a proof can remove
a splitter while its definition stays, or move it to the next module that needs
one. The gate accepts this only when Lean confirms that nothing but the bodies
of theorems refers to the splitter. It checks every downstream module, in the
original project for a removed splitter and in the result for a new one. A
target's proof may then lose a splitter that it used indirectly.

A dependency module can hold its own copy of the same theorem. Importing several
modules together can then report the dependency as owner, before or after the
cut. The reported owner also depends on import order, so a small set of modules
can name a different owner from the whole package. The dependency stays outside
the root package. For every such event, the audit imports the local module in
isolation, where Lean must identify the module's own copy as a theorem
whose type is a proposition. It records these checks separately.

Lean replays each surviving module in isolation before and after
trimming. Both copies must be kernel-checked propositions with identical type and
proof body. A new occurrence cannot qualify.
Authored helpers, unknown names, extra occurrences, other owner changes and
changes of kind get no exception. Each successful build is checked before refinement.
Inventory time counts toward the optional refinement budget. If that check
rejects a refinement or exceeds its local deadline, the report records why.
The tool rebuilds the last passing selection and runs the full gate on it.
A required inventory failure stops the run.
The final gate still requires kernel proof evidence and lists every accepted
dependency helper with its original module and the parent's module.

The target axiom audit allows `propext`, `Classical.choice` and `Quot.sound`, and rejects `sorryAx` or any other unapproved axiom. The final exact statement comparison is against the trusted baseline's elaborated types, not a textual approximation. It hashes each target's complete compiled type and universe parameters. Printed statements in the receipts are for reading only: Lean shortens deep terms when it prints them. `.olean`/`.ilean` artifacts for every emitted registered module, including the synthetic default root, must exist before gating. The emitted bare `lake build` must pass.

Patch mode adds checks that each patch applies independently to the original input commit, that the complete series reproduces the gated source manifest exactly, and that the fully patched original project passes the same mandatory gates. It preserves the input Lake configuration. Subsets of the series have no gate claim. Report mode gates its baseline only; listed removals are proposals.

Full tier additionally uses the independent Comparator with a configured trusted challenge and compatible pin. Public fixtures exercise full tier on 4.35.0 and 4.34.1. The CLI and corpus table do not claim full tier merely because those fixtures pass.

## Stock replay scope by Lean version

The table lists the supported Lean pins. Lean 4.34.0-rc2 requires v0.7.0 or later and covers the kernel tier only. The [compiler adapter](../stage1/adapter.py) selects one from the exact toolchain pin.

| Lean pin | What the stock checker replays |
| --- | --- |
| 4.33.0-rc2, 4.33.0, 4.33.1, 4.34.0-rc2, 4.34.1 | The ordinary root checks plus stock `--fresh` replay of target modules and their transitive imports. |
| 4.35.0, 4.36.0, 4.37.0-rc1 | The declarations in each target export, including reachable dependencies and the required primitives. Unrelated declarations from the same modules can be absent. |

On 4.33 and 4.34 the original, reduced and applied-patch gates each require a zero exit and a matching verbose replay marker for each replay root. Lean reads the compiled import closure of each target module separately. If another target module imports it directly or transitively, the importing module’s replay covers both. Unrelated roots run separately. The gate checks the union of the recorded closures against all target owners. The `fresh_replay_cost` field in `gate.json` gives total wall seconds, maximum sampled RSS and maximum measured footprint where available. A resource stop leaves verification incomplete. Baselines without the required receipts need a new run. Earlier releases retain their original scope. The target axiom walk still follows references across package boundaries. The root definition check has its own scope below.

To repeat the fresh check manually or add it to an export-based run, run the following in the built project for **each distinct module defining a target**. Replace `MyProject.Main` with its actual name.

```sh
lake env leanchecker -v --fresh MyProject.Main
```

Check for `replaying MyProject.Main with --fresh` and exit status zero. Lean starts with an empty kernel environment and replays the module and its transitive imports together. Stock Lean skips unsafe and partial declarations. A successful export or root-module check alone cannot serve as a receipt for this command.

## Root-package target dependency identities (revision 7)

`kernel-plus-root-data-identity-proof-irrelevance-fresh-v8` supplements stock replay, exact
source/unknown inventory, the axiom audit and exact target statement comparison.
The definition-identity check hashes the root package's own declarations reached
from the targets, together with their compiler-generated helpers. The root
module set comes from the resolved project configuration and authenticated source
paths. Compiled module ownership determines membership; name prefixes do not
establish this trust boundary.

Pinned dependency declarations—including Mathlib, core and Batteries when it is
a dependency—are outside our edit domain. Their declaration types and bodies are
**not serialized into this identity hash**. References to their names/universes
inside a root expression remain part of that root expression's identity. The replay scope for pinned dependencies depends on the compiler version. The full target type/proof dependency walk
continues through dependencies for the allowed-axiom audit. Exact elaborated
target statements are still compared to the baseline. Neither the stock replay
nor those other checks has been weakened or replaced.

The root identity covers type/value expressions, inductive and constructor
metadata, recursor rules and instances. Binder names and nonsemantic expression
metadata are ignored; constant names, levels, types and values remain exact,
with one exception for the numbers of generated proofs.

Lean stores a proof found inside a definition as a separate theorem named
`<declaration>._proof_N`. The number depends on the order in which Lean creates
those theorems, so removing unrelated code can change it. When a definition's
exact identity or a target's exact statement differs, the check compares it again
with each reference to such a proof replaced by the proof's universe parameters,
type and universe arguments. This applies only to theorems that the replayed kernel certified as
propositions. Two proofs of the same proposition are definitionally equal, so
the meaning is unchanged. A different type, value or any other
constant name still fails. The receipt lists these declarations under
`renumbered_generated_proofs`.

Every baseline protected non-proposition root constant must remain, even when
the candidate proof no longer reaches it. Missing compiled values, unavailable helper metadata
and unclassified inventory records fail closed. Requests, outputs and resume
identities bind the policy and root module scope; older receipts are not upgraded.

the maintainer decided the proof-irrelevance refinement on 14 December: exact type/body identity is required for root-package target dependencies and kept helpers whose types are not propositions, including data definitions, data instances, structures, inductives and computational helpers. For each declaration examined by the root identity check, local replay followed by `Kernel.check` and `Kernel.whnf` establishes whether its actual type is a proposition; theorem/name/extension flags do not suffice. A kernel-certified proposition may change type, proof body or canonical owner, or disappear, because proofs carry no computational data; every present side must be certified, so a proposition cannot turn into data under this allowance. The version-specific replay and complete target axiom audit remain mandatory. Target statements must remain exactly identical. Changed data declarations still fail, including data instances and helpers. Identical helpers need no auxiliary metadata. This policy and its validation receipts are new; historical failures and earlier-policy passes are preserved without upgrade.

A helper may disappear with its accepted removed source command only when the
source range/hash, compiled owner and canonical module agree and no kept compiled
declaration refers to it, including outside the target cone. Lean's private-name
API resolves actual compiled private names. When the exact compiled inventory proves a helper absent, candidate metadata
collection omits that known-absent key. The baseline kernel proposition certificate
remains mandatory for a kept helper disappearance. Protected non-proposition target dependencies are still explicitly required
and reject if missing; no unknown missing key is ignored.

The accepted plan must remove the authenticated source owner. Generated helpers
need not themselves appear as authored source-edit keys: both helper and owner
must be absent from the actual compiled inventory, with the same compiled
owner and no-kept-reference certificate. Source anchors and unknown records
stay exact. Every root module in the loaded import closure participates in the helper
replay, even if it is outside the explicitly requested identity-import subset.
The dependency seed excludes that complete root closure, so a root module cannot
be pre-imported as a dependency and then replayed again. Duplicate definitions
still fail stock replay; there is no duplicate-suppression exception.
Exported/server/private parts are loaded as in stock `leanchecker`,
and local declarations are replayed before proposition certification. Unsafe or
partial declarations cannot gain proposition authority from skipped replay.

For module-based stock replay, one-worker pilot modules measure committed
footprint before the complete replay. Admission uses the largest current replay
measurement, adds a 25% margin, and sizes the worker pool so its projected
footprint stays below 24 GiB. Each sample includes the owned driver tree; the
earlier build/index high-water mark is recorded as telemetry rather than treated
as the footprint of a replay worker after that memory has been released. The
active-use or idle cap is sampled again immediately before admission. The child
checker receives an explicit thread limit, bounded by the CLI worker request as
well as the fresh idle cap and measured projection. Candidate and patched-input
gates receive the same maximum.
The module replay must cover every required root module. Sampling cannot
predict every later module, so the existing 30 GiB requested RSS and committed
footprint guards and 36 GiB hard limit remain in force. This adds no kernel
result cache and raises no resource limit.

For compatibility, duplicate compiled constants are compared field by field.
There is no derived `BEq` dependency for `ConstantInfo`, any of its eight payload
records, or recursor rules. Name, level and expression equality and primitive
fields are available on every supported pin. All payload fields were checked
against the five SDK definitions; native fixtures mutate each field independently.
All five native compiler pins and all seven public CI jobs pass on the release code.
Batteries and SardMoreira have current revision-6 corpus gates; Zeta23 is resource-incomplete
and has no current corpus acceptance. See the [release validation record](evidence/unattended-takeover-v030-readiness.json).

Historical revision 4 failed to compile on Lean 4.34 because record equality was
unavailable ([first failure](evidence/unattended-A6-policy-v4-native-434-compatibility-failure.json),
[second failure](evidence/unattended-A6-policy-v4-native-434-blocked-final.json)).
This was classified as an infrastructure failure, which permits general
corrections and retries within the phase budget. Those old failures
remain recorded; their attempt count does not prohibit the new validation. Prior
component passes and prior-policy corpus outcomes retain their original scope.

## Archive exception: rebuilt-kernel

For the RH archive, the required unchanged-module coverage is the proof-owner cone (146,440 modules) plus anything a candidate rebuilds. Removed modules need no replay receipt. Every rebuilt module must have a fresh stock replay receipt. Axiom audit, exact target statement diff, compiled/source inventory and source edit checks remain mandatory. Unchanged modules use pinned upstream artifacts, with baseline replay pending. This tier is labelled **rebuilt-kernel**, not kernel. It upgrades only when receipts cover all required unchanged modules with zero mismatches. The full rule is retained in [the historical archive gate](history/STAGE1-ARCHIVE-GATE.md).

Replay was paused at 8,171/146,440 proof-owner modules, observed 2026-12-10T14:36:27.777617+00:00. No paused progress is silently counted as verification. The published Nonvanishing and readable GRH reductions are at kernel tier; they do not use this archive exception.

## Execution limits

Production copy, build and export admissions enforce 15 GB internal / 60 GB external floors, plus an 11 GB shutdown reserve and estimated writes. External jobs verify volume identity, ownership and fail closed on disconnect. Aggregate RSS is limited to 36 GiB, with earlier watchdog thresholds. Failure and restore receipts remain durable; only finished scratch may be cleaned under its applicable authorization. Hosted public fixtures use bounded disposable runners with a separately explicit 8 GB test floor.

Fixtures cover unplanned source edits, mapped generated ownership changes, missing output artifacts, keep protection, report/patch behavior, failed/resumed output and artifact tampering. No fixture justifies waiving a failed corpus gate. [Reproduction and result IDs](RESULTS.md).


Independent modules can legitimately declare the same public names, as a trusted
challenge and its solution do. The audit proposes separate import contexts from
authenticated compiled module records instead of co-importing those modules. Each
context is still imported and replayed by Lean. Every requested helper and event
must be covered; removed-owner certificates must collectively cover all required
downstream reference modules. Targets are checked only in their actual solution
owner contexts, with the complete target axiom walk. Data and helper comparisons
remain exact within each context; a collision never authorizes a changed value.
Nine component methods, including the isolated-context and data-change
controls, pass on all five pins. Final entrypoint and public CI validation pass.
Zeta23 remains resource-incomplete; these fixture passes do not certify its corpus.

## Comparator challenges in patch mode

The merged kernel trim reads `comparator.json` and `comparator-*.json` to
identify statement modules, even when some targets fall outside those files.
It builds and indexes each challenge separately. Only the solution side can
supply target proofs. Patches preserve the challenge sources. Lean decides
whether names clash. Project output accepts unrelated modules that reuse a name.
Patch mode indexes every ordinary module together and still refuses them.
This isolation does not grant a Comparator verdict.

# Stage 1 PR C — reference-aware pruning, December 3 2026

Status: bounded project pruning complete; both new results passed the unchanged kernel gate. Consolidation follows the independent result audits and explicit report of steps 1–4.

Branch `codex/stage1-reference-pruning` is stacked on PR #7 at `5864bb4`.
Initial implementation `32957b6`, recovery `59a022c`, generated-family correction `5fbabc7`, and resource recovery `7016bd8`
reuse both retained built closure baselines and frozen cones. No project baseline build, merge, paid resource, system swap change or
other user's job termination is authorized or performed. One local proof job
runs at a time. The block began December 2 at 23:22 CET and ends by December 3
at 07:22 CET; local project execution reserves the final 30 minutes for reporting, CI and the subsequently requested
consolidation audit. Each actual job is bound to a frozen source commit and independently limited inside the block deadline.

## Reference classification without project elaboration

The original PR B eligible populations remain **415 GRH / 6,571 Nonvanishing**
physical commands. Lines use the existing nonblank, comment-stripped Lean source counter; declarations count compiled root records including generated/repeated records. Previously accepted cuts are classified too, but only live
commands are proposed now. All original source/range mappings and `.ilean`
hashes are revalidated against the compiled retained input. The original cached
inventory sample is reused, not silently replaced by a new elaboration.

| Project / class | Original commands | Live commands | Lines, original / live | LeanLean tokens, original / live |
|---|---:|---:|---:|---:|
| GRH A | 136 | 125 | 1,309 / 1,183 | 19,504 / 17,491 |
| GRH B | 27 | 27 | 62 / 62 | 990 / 990 |
| GRH C | 252 | 252 | 1,932 / 1,932 | 28,369 / 28,369 |
| Nonvanishing A | 2,372 | 2,339 | 39,994 / 39,143 | 625,006 / 611,096 |
| Nonvanishing B | 142 | 142 | 1,419 / 1,419 | 19,496 / 19,496 |
| Nonvanishing C | 4,057 | 4,052 | 73,045 / 72,716 | 1,119,002 / 1,113,649 |

A is the greatest removable fixpoint: source references only from other A
commands do not anchor a declaration. B has only safely editable tactic hints in
surviving commands. C includes term positions, declaration statements, other
references, ambiguous lexical spellings, unknown hint grammars and observed
generated-environment barriers. Compiled record counts across original A/B/C are GRH 209/27/411 and Nonvanishing 3,241/227/6,448. The graph preserves every eligible compiled key; class counts are physical source commands and are not accepted cuts.

The graph reads version-5 `.ilean` references with LSP UTF-16 positions converted
to original UTF-8 byte ranges. A lexical safety backstop respects compiled import
visibility and known constant bindings; unresolved local-variable homonyms can
still conservatively retain a command. The five previously accepted Nonvanishing
commands now counted C illustrate that conservatism, not invalid prior proofs.
Full producer/consumer edges, reference kind, source location and ten examples
per class are in the compressed graphs and readable per-project evidence:
[GRH](../evidence/reference-2026-12-03/grh/revised-classification/CLASSIFICATION.md),
[Nonvanishing](../evidence/reference-2026-12-03/nonvanishing/classification-v9/CLASSIFICATION.md).

A separate pinned Lean parser imports existing compiled modules and parses
source commands; it never invokes their elaborators or macro expansion. It
parsed 306/362 GRH and 10,345/13,535 Nonvanishing relevant consumer commands.
Unsupported standalone scopes/local syntax remain C. Parsed AST value/signature
roles prevent modifying a tactic in a statement or a local function merely
spelled `simp`. Graph construction took 125.126 s / 156.848 s, respectively.
Missing `.ilean` metadata and resolved references outside mapped consumers: zero. Some consumer grammars cannot be parsed without their surrounding scopes, so their positions remain explicitly other and cannot authorize hint edits. Resolved other edges include 72/6,219 such parse-uncertain positions (GRH/Nonvanishing). The [position table and examples](../evidence/reference-2026-12-03/REFERENCE-POSITIONS.md) distinguish these from terms and safe hints. A separate read-only audit independently recomputes
anchor reachability, checks every B survivor edge, rehashes all `.ilean` files
and checks 200 seeded reference locations per project against immutable source.
All checks pass; the location sample is not an independent name-resolution oracle. Parser source and request/output hashes are
bound in each `syntax-evidence.json`; canonical pre-pruning accounting uses GRH `v8` and Nonvanishing `v9`. Nonvanishing `v9` adds the new inventory-failure guards; initial `v7`/`v8` proposals and all diagnostic evidence remain preserved separately.

### Comparison with PR B failures

| Project / class | Prior accepted | Prior failed diagnostic batch/module | Prior bound withdrawal |
|---|---:|---:|---:|
| GRH A | 11 | 0 | 125 |
| GRH B | 0 | 0 | 27 |
| GRH C | 0 | 9 | 243 |
| Nonvanishing A | 33 | 15 | 2,324 |
| Nonvanishing B | 0 | 1 | 141 |
| Nonvanishing C | 5 | 36 | 4,016 |

Historical failure categories are not individual necessity proofs. The revised graph places every prior failed GRH batch member in C; its live A population has only bound withdrawals in the old ledger. Some Nonvanishing module failures remain possible A cuts because no individual cause was isolated. The exact historical crosswalk is preserved alongside each revised graph.

The initial GRH all-A proposal compiled successfully but failed exact inventory in 25 modules: equation helpers, `congr_simp`, private match splitters or numbered simplification helpers disappeared or changed ownership. This is a classification gap: final proof dependencies do not encode all elaborator-generated realization effects. The correction adds conditional source-creator dependencies for frozen generated families and conservatively retains unresolved inventory-failure module groups. A possible creator is retained when its owning source command survives; it can disappear when the entire owner family disappears too. These are safety guards, not individual necessity proofs. Every prior failure/control/diff is SHA-bound.

A second search correction closes restored A commands over their source dependencies before the next trial. Restoring a caller alone while leaving its dependency deleted caused avoidable compiler failures in the diagnostic recovery. Nonclosed proposals now produce explicit rejection evidence without another rebuild. Exact compiled-inventory and canonical-ownership checks remain unchanged.

## Source transform and acceptance

A first tries every live A command together, then bisects only upon failure.
The A search has an independent default 60% run budget, reserving the rest for B;
the measured project specs override it and separately cap B where needed.
B tries importing-leaf module groups (default 64; the measured runs use 4), then bisects failed
groups and commands. A B trial atomically deletes each declaration and the hint
entries referring to it. Only recognized tactic lists or `aesop (add ...)`
clauses may change. Statement and non-hint term bytes are preserved. Whole
compound entries are removed; untouched entry bytes remain exact. Empty
optional lists become bare tactics, while `only` and required lists retain `[]`.
Unknown/nested overlapping hint syntax is retained.

Every accepted combined selection passes the existing rebuild, exact compiled
inventory and canonical ownership, target statement/axiom audit and complete
fresh stock kernel gate. Unexpected auxiliary generation is rejected, not
normalized away. Every B trial has a full gate; passing states are preserved in
immutable warm copies before later trials can change their working candidate.
If a checkpoint copy cannot fit, the live passing workspace is preserved and
further mutation stops. Build-only A isolation checkpoints are not published.

### Readable GRH: completed and independently validated

| Closure state | Files | Lines | Compiled declaration records | LeanLean tokens |
|---|---:|---:|---:|---:|
| Verified PR B input | 803 | 299,720 | 64,723 | 4,509,749 |
| After A | 803 | 298,537 | 64,528 | 4,492,258 |
| After B | 803 | 298,537 | 64,528 | 4,492,258 |

The corrected all-A trial removed **125 commands / 195 records / 1,183 lines / 17,491 tokens** with one rebuild and the unchanged full kernel gate. No corrected A command was restored. The candidate was copied to an immutable source-verified checkpoint before B could mutate its private working path. Independent validation reconstructed every source byte from the retained original-coordinate plan, checked actual counters and exact inventory, rehashed the fresh proof export, and compared target types and modules with the retained trusted baseline. The local `grh-current` alias now points to this result; its PR B predecessor remains intact.

B accepted zero commands and zero stripped hints. Four single-command proof failures (`New.Data.volume_targetLattice`, `New.copyEmbedding_apply`, `New.Selmer.relationMatrix_apply`, `New.Selmer.characterModule_add_apply`) are recorded with their source errors in [hint restores](../evidence/reference-2026-12-03/grh/HINT-RESTORES.md). The other live B commands were withdrawn at the rebuild/gate reserve, not proved necessary. Nine corrected trial slots all started a project rebuild: one passing A, seven B proof failures, and one B build stopped after about two seconds by its independent time budget. The controller ended normally with exit 0; the armed 04:09 UTC handoff guard did not send a signal.

Corrected wall time was **5,437.794 s (90.630 min)**; peak owned RSS (maximum of tool and outer samples) **26,837,319,680 B (24.994 GiB)**; minimum host free **37,956,370,432 B**; free after **37,956,399,104 B**. Including the two diagnostic attempts, GRH used 25 trial slots / 24 actual project rebuild starts and 13,504.385 active seconds (225.073 min). Gate/checkpoint copies and 200-target Lake batches are separately recorded; they are not extra candidate rebuilds.

The 4,486,866,616-byte fresh export has SHA-256 `edaeb059ad451ae6cf453e1d2ff599ece4eba1a85d6e46417774c2e90b68f536`. Capture wrote 1,048,576 changed-block bytes against the cloned seed, then verified every fresh stdout byte and ran the same stock checker. Equal length or shared storage was never used as a validity claim.

### Nonvanishing: completed within space/time bounds

The all-A build was refused before a compiler child started: 37,863,014,400 B free did not cover the 40,000,000,000 B requirement (15 GB floor + 11 GB shutdown reserve + 14 GB prospective build growth). Affected modules have 11,681,410,878 logical bytes of setup state that may rewrite, plus compiled output; this is a prospective write allowance, not an allocated-size cap. The prior verified result remains the fallback. The separately budgeted B phase completed at 40 trial slots with zero accepted commands or hints; its full original source/counters remain unchanged. The first run ended normally in 1,047.669 s with runtime source hashes unchanged. Its failure evidence distinguishes actual proof failures from the A admission refusal. Seven canonical B commands have non-hint callers among A if A is retained; those conditional source references cannot be stripped as hints.

Before consolidation, `7016bd8` adds an explicit smaller-A recovery from this recorded refusal. It requires the same original identity, frozen graph, complete non-interrupted checkpoint and unchanged declaration/hint plan. An importing-leaf prefix is closed over dependencies of source callers left in place. Prospective rewrites sum existing affected root artifacts and edited source bytes with 25% margin, 64 KiB per affected module and 64 MiB fixed metadata; missing `.olean` or setup basis refuses the prefix. This is not an allocated-size cap. A fresh private built clone receives the same complete gate, and every unselected command is marked a resource withdrawal, not necessary.

The read-only forecast selects 625 A commands / 272 directly edited modules, with 971 root modules in the import-fanout upper bound. Existing artifact/source logical bytes 4,663,158,102 give 5,959,691,947 prospective bytes under the 6 GB allowance. The 625-command recovery compiled but failed exact inventory in 14 modules. Its module-group/source closure retained 31 commands (884 measured lines / 15,842 tokens), and the 594-command retry stopped at its independent rebuild reserve before verification. No candidate from it was published. A recorded owned checkpoint stop avoided repeating unchanged-input B trials; all baseline, setup, cache, receipt and evidence protections remained active. The canonical `v9` graph now assigns these 31 known counterexamples to C, preserving the exact failure/diff hashes. That graph passes a fresh independent anchor/location audit.

The final smaller `v9` attempt removed **150 commands / 152 records / 2,797 measured lines / 50,590 tokens**, with one rebuild, exact inventory and the complete fresh kernel replay. It edits 64 modules with a 285-root import-fanout upper bound; 1,995,955,461 prospective bytes fit the 2 GB allowance. The full `v9` A proposal was first refused under the same actual space guard; its complete unchanged-input refusal authorizes the smaller prefix. Retained baseline setup files remain intact.

| Closure state | Files | Measured lines | Compiled declaration records | LeanLean tokens |
|---|---:|---:|---:|---:|
| Verified PR B input | 2,924 | 439,860 | 52,496 | 5,822,589 |
| After final A | 2,924 | 437,063 | 52,344 | 5,771,999 |
| After B attempts | 2,924 | 437,063 | 52,344 | 5,771,999 |

No B hint removal was accepted. The initial unchanged-input B search preceded the final resource fallback; the final 150-command result has no subsequent B pass. Rebuilding and replaying another complete post-A B candidate cannot fit before the reserved heavy-work cutoff. This remains a bounded/time-withdrawn search, not proof that every B hint is necessary. Native fixtures on both pins positively test one redundant accepted hint and restoration of an essential hint.

Final smaller-run wall time **1,294.649 s (21.577 min)**; peak owned RSS **21,315,321,856 B (19.851 GiB)**; minimum host free **31,603,654,656 B**. All NN pruning attempts total 4,652.309 active seconds (77.538 min), 45 trial slots and 43 started project rebuilds. Classification is separately recorded; no baseline was rebuilt. The canonical classification retains 31 counterexamples (42 compiled records) from the 625-command attempt as C. The 2,189 other live A commands were withdrawn for resources/time; no individual necessity is claimed. The first 625-command build was valid but its generated inventory was not, and the 594-command retry never reached a complete gate. No candidate from either was published. B now checks all actual surviving callers, so retaining part of A also retains a B declaration with any surviving non-hint reference. Resource withdrawal never proves necessity.

## Hard free-space admission

The production floor is 15,000,000,000 bytes. Admission before each copy,
build/compile and export requires the floor **plus 11 GB Mac shutdown reserve
plus estimated step growth**. APFS copies budget metadata, normal copies budget
logical bytes, and a failed clone cannot fall back under the cheap clone budget.
Measured retained proof size plus 25% supplies the GRH export allowance. Active
supervision checks the host volume and owned aggregate RSS; the outer controller
stops at 27 GB and records its sender/reason. The owned RSS limit is 36 GiB.
Unrelated jobs remain outside this process's control, so host-volume changes are
observations rather than exact attribution to Stage 1.

The regression reproduces the exact old 9,255,538,688-byte low: no subsequent
copy, build or export child can start, and the low sample stays in the receipt.
With the observed post-stop decline reserved, a build is already refused at the
old 19,108,560,896-byte pre-breach sample. This is a simulated regression, not a
new observed breach. The disposable Linux CI fixture explicitly uses a separate
8 GB test profile; that setting cannot lower the Mac production floor.

## Reproduction and evidence

See [the reference commands](../../stage1/README.md#reference-aware-pruning-opt-in-stacked-on-the-full-sweep).
The exact retained inputs, budgets and final deadline-clamped arguments are in
`spec.json` / `job.json` evidence. For Nonvanishing both classification and pruning
add `--scope-module OAI.NumberTheory.DirichletL.Nonvanishing
--fresh-kernel-replay`. Source reconstruction combines the immutable baseline,
original-coordinate declaration cuts and `reference-hints-v1` hint plan.
`hint-provenance.json` records file, original line, before/after, removed entries,
parser authorization and source hash. No external baseline or cache is erased.

### Controlled partial-build recovery

The first GRH attempt stopped after 3,690.875 s without a new kernel gate.
Its 2 GB write estimate plus an 11 GB host-delta allowance was consumed at
44,978,925,568 bytes free. That was an unnecessary allocation cap, not a floor
breach. The wrapper's post-stop group signal reported PermissionError; a process
audit confirmed no owned compiler jobs remained. The initial SIGTERM follows the
recorded owned resource-stop path, rather than an unexplained sender. This does
not identify the old task-48 sender investigated in PR B.

The full all-A source manifest was checked, the unverified partial build was held
aside while the stopped owner completed, then restored at the **same private
path**. No workspace payload, log, receipt, setup file or evidence was erased.
The old cleanup receipt refers only to an empty placeholder; its allocated-size
sample predates the move and must not be interpreted as erased bytes.

Recovery `59a022c` removes the extra host-volume-delta cap while preserving the
15 GB hard floor, 11 GB early-stop reserve, per-step admission and RSS guard.
Measured build allowances apply per Lake batch. A complete stopped run's private
cache can be reused only with the exact original identity/reference/source plan;
a baseline or published workspace is rejected. No cached proof certificate is
trusted. Diagnostic recovery used three compiler workers; corrected project trials use four under the unchanged aggregate 36 GiB RSS limit.
A passing A source is preserved immutably before B reuses the private build path,
avoiding another round of path-dependent setup-file writes.

The diagnostic recovery made 15 trial attempts: 3 A and 12 B. Its initial 300-command A build passed compilation but failed inventory; restoring only the implicated module group then produced missing `stdChar` source references, motivating dependency-closed restoration. B failures were ordinary proof failures after hint stripping (`simp` made no progress or unsolved goals in OneSystem, BoundAttained, LongForms, StickelbergerLine, Mirror and PoincareMap); they are distinct from the A classification bug. No recovery candidate was accepted or promoted. The recorded controlled stop ended the diagnostic job before the corrected frozen run.

GRH's new export files use exclusive APFS clones as initial backing. Every byte
of **fresh** exporter stdout is read and hashed; differing blocks are written,
length is exact, and the output must hash to that fresh stream before the existing
stock checker runs. No prior evidence is replaced or erased. Child signals remain
signals and stop further trials. Unit tests cover identical/different/shorter/
longer output, child failure/signal, altered seeds and existing-output protection.
Both pinned native fixtures exercise atomic hint restoration and immutable phase
checkpoints; the 4.35 fixture also verifies a fresh export with zero changed blocks.

Raw local control/evidence is `${HOME}/stage1-runs/reference-1202`.

## Consolidation, last

Steps 1–4 were explicitly reported before consolidation began. The [complete inventory and approval list](STAGE1-CONSOLIDATION-2026-12-03.md) covers 29 workspace payloads and all discovered record/cache containers. Only 2,397 root-package compiled files in failed `grh-prune/A/candidate/.lake/build` were manually erased: host free 32,053,080,064 → 34,345,594,880 B, observed +2,292,514,816 B. All setup files and 4,023 other build files remained metadata-identical. Other writers stayed active; the delta is not exclusive attribution. Every other payload is retained or proposed for approval; baseline/latest/backing workspaces and shared caches are kept.

## Validation, CI and remaining limits

61 unit/mechanics tests pass, including the exact 9.255 GB breach regression and the source-closed space fallback. Native reference fixtures pass on Lean 4.35.0 (48.068 s) and 4.34.1 (48.197 s), with positive hint acceptance, essential-hint restore, a real admission refusal and recovery using the same built input. Twenty-eight gate/inventory/core comparisons remain unchanged against PR 7. Both project results were independently reconstructed and their actual inventory/types/owners checked; `grh-current` and `nonvanishing-current` now identify them.

Hosted kernel/full/stream CI on both pinned versions is reported in the pull request checks and final handoff. One workflow run is configured for at most 18runner minutes, within the confirmed $0 quota/limit and 30-minute cap. Local Mac project evidence is kernel tier; full Comparator validation is for the hosted small fixtures, not the large projects.

The original task 48 SIGTERM sender remains unknown; this block did not restart that probe or any daemon. All new controlled stops have explicit resource/time/sender receipts. Some fatal-build logs also contain a macOS process-group cleanup PermissionError; no result was accepted from those failures. Compiler processes were audited stopped at project handoffs. Source-command mapping and lazy generated-family creation remain conservative; known inventory failures become explicit C guards rather than relaxing the gate. The final NN result has no post-success B pass: `post-a-hint-admission.json` records the insufficient complete-gate window. Further A/B work requires another block; the full NN A admission requires over 40GBfree after cloning under the current 14GBgrowth+11GBshutdown reserve.

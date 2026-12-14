# Phase A — PARTIAL / gate BLOCKED

Ended 2026-12-13T01:25:45.945080Z. Os's extension allowed admission until04:18UTC at most; the repeated compiler failure ended A earlier under the instruction to move on. Phase B's14h budget now ends15:25:45UTCDec13. Absolute96h stop remains08:18:11UTCDec16.

A1 completed the same-counter Sard reconciliation. A2–A5 documentation prepared. A6 implemented the Os-corrected gate but cannot claim full validation. A7 v0.3.0 and fast-default promotion held. No phase PR/release; this checkpoint is prepared for the public history with a later checked phase PR.

SardMoreira2786449d/Lean4.36.0, historical prior-policy kernel tier: R010 closure19files3513→3128 nonblank/noncomment lines/40239→35374tokens(4865saved), whole23files3823→3247/43385→36148(7237saved),68sourcecommands. Prior-policy fast closure19files3513→3116/40239→35169(5070saved), whole23files3823→3235/43385→35943(7442saved),69commands. Both remove2372outside-closure tokens; extra205insidelemma explains2167gap. Same token counter; no comment/docstring effect. Historical warm current-slow/merged4642.145/809.034s, same69/identical two patches; baseline excluded both. Current slow is not v0.2; no multiple. Zeta prior-policy warm75.2min(Lean4.33RC2) misses1h goal.

## Gate and validation

Decided by Os: identical helper type/body+owner passes with no metadata flag; changed kept helpers need kernel-certified typeProp in replayed environment; nonProp changes fail. Removed-source helpers may disappear only with authenticated compiled owner/source range/hash and no kept references, plus stock replay. Private names resolve through actual compiled data/Lean API. Source/unknown, axiom and exact statement checks intact; no kernel-result cache.

Corrected revision4 component suite passed all five methods on Lean4.35.0 in450.966s, before subsequent compatibility code change. Actual unchanged private proof helper, Prop owner-change positive, nonProp owner-change negative, kept-definition-helper-body negative, removed structural helper positive, changed-definition/restored and32769-nodeDAG covered. Fixture-only peakRSS5.717GB/foot4.531GB decimal. Earlier352.445s fixture-syntax failure remains charged; test-only correction did not change production gates.

Lean4.34 first249.189s command failed compiling BEq ConstantInfo. One general compatibility correction compares constructor payloads explicitly and adds equality regressions. **Second222.497s command also failed compilation: BEq InductiveVal absent at DependencyAudit.lean:92:36. BLOCKED, no third attempt.** All five methods errored before the body audit; not neededness or a proof counterexample. No remaining pin/corpus/full-native job ran after this failure. All three new-policy corpus jobs remain never-started, blocked by native prerequisite. Pure340tests328pass12native skipped2.933s does not certify native execution. Full public CI not launched.

Old-policy failures remain preserved: Batteries private matcher authority gap; Sard missing private proof-helper metadata; zeta committed-footprint stop after12304.594s, RSS26.392GB/foot32.215GB decimal. None is upgraded to revision4 acceptance. No gate waiver, resource increase, source proof hand-edit or evidence deletion.

## Decisions for Os

- Mark4.34 blocked after its second failure; do not make a third fixture/compiler attempt or silently drop that supported pin.
- Hold v0.3.0/default promotion, recall acceptance and new-gate cold trim pairs. Every frozen recall name remains untested under the current policy, with original denominators intact.
- Move to Phase B independent work: lake shake/import and incremental-build measurements on APFS copies of prior-policy retained trimmed outputs, clearly labelled. No new gate acceptance inferred. Exact unsupported tool errors are valid findings.
- B4 documentation excludes lean-minimizer as a single-file bug-reproduction tool; no tool patches or external posts.

One heavy job/caffeinate; idle1/up5, requested30GiB RSS AND footprint/hard36GiB, floors15/60GB+11GBreserve,100GBrealgrowth per new experiment. Last free103.555GBinternal/349.417GBexternal. Original baselines/caches/SDKs/checkouts/records retained. Controller remains active for the unattended run; forced disconnect/reboot fault injection untested.

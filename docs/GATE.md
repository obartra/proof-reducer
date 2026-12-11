# Gate policy

A successful `trim` or fully patched input must build, replay in the stock kernel, pass the allowed-axiom audit and retain exactly the baseline's elaborated target statements. The command reports kernel tier. Build alone, a static report or an intermediate candidate does not meet this gate.

The baseline binds source commit and source hashes, compiler identity, dependency pins, target names and statement types. The adapter checks the official compiler commit. Source inventories require the planned authored-command changes exactly; unknown compiled records must also match exactly. Compiler-generated non-source families are mapped to source owners, and every appearance, disappearance or owner change is recorded in provenance. A source declaration named like a generated helper is not exempt.

Stock replay checks the exported target dependency environment, or the pin's module replay protocol where required. The target axiom audit allows `propext`, `Classical.choice` and `Quot.sound`, and rejects `sorryAx` or any other unapproved axiom. The final exact statement comparison is against the trusted baseline's elaborated types, not a textual approximation. `.olean`/`.ilean` artifacts for every emitted registered module, including the synthetic default root, must exist before gating. The emitted bare `lake build` must pass.

Patch mode adds checks that each patch applies independently to the original input commit, that the complete series reproduces the gated source manifest exactly, and that the fully patched original project passes the same mandatory gates. It preserves the input Lake configuration. Subsets of the series have no gate claim. Report mode gates its baseline only; listed removals are proposals.

Full tier additionally uses the independent Comparator with a configured trusted challenge and compatible pin. Public fixtures exercise full tier on 4.35.0 and 4.34.1. The CLI and corpus table do not claim full tier merely because those fixtures pass.

## Archive exception: rebuilt-kernel

For the RH archive, the required unchanged-module coverage is the proof-owner cone (146,440 modules) plus anything a candidate rebuilds. Removed modules need no replay receipt. Every rebuilt module must have a fresh stock replay receipt. Axiom audit, exact target statement diff, compiled/source inventory and source edit checks remain mandatory. Unchanged modules use pinned upstream artifacts, with baseline replay pending. This tier is labelled **rebuilt-kernel**, not accepted kernel. It upgrades only when receipts cover all required unchanged modules with zero mismatches. The full rule is retained in [the historical archive gate](history/STAGE1-ARCHIVE-GATE.md).

Replay was paused at 8,171/146,440 proof-owner modules, observed 2026-12-10T14:36:27.777617+00:00. No paused progress is silently counted as verification. The published Nonvanishing and readable GRH reductions are at accepted kernel tier; they do not use this archive exception.

## Execution limits

Production copy, build and export admissions enforce 15 GB internal / 60 GB external floors, plus an 11 GB shutdown reserve and estimated writes. External jobs verify volume identity, ownership and fail closed on disconnect. Aggregate RSS is limited to 36 GiB, with earlier watchdog thresholds. Failure and restore receipts remain durable; only finished scratch may be cleaned under its applicable authorization. Hosted public fixtures use bounded disposable runners with a separately explicit 8 GB test floor.

Fixtures cover unplanned source edits, mapped generated ownership changes, missing output artifacts, keep protection, report/patch behavior, failed/resumed output and artifact tampering. No fixture justifies waiving a failed corpus gate. [Reproduction and result IDs](RESULTS.md).

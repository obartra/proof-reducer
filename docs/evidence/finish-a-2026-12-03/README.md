# PR D evidence index

The authoritative current report is [finish class A / explain class C](../../history/STAGE1-FINISH-A-2026-12-03.md). Original run receipts, logs, provenance and evidence remain under `${HOME}/stage1-runs/finish-a-1203`; no erase in this block removed those records. Large published payloads are compressed losslessly. Logical sizes and APFS allocated sizes are not physical free-space gains.

- `nonvanishing/nonvanishing-finish-a`: deliberate checkpoint stop, zero published cuts.
- `nonvanishing/nonvanishing-all-a`: successful build, exact-inventory rejection, zero published cuts.
- `nonvanishing/inventory-failure`: source context and full generated-record discrepancies.
- `nonvanishing/nonvanishing-recovered-a`: 2,102 newly accepted A commands, full kernel gate, independently reconstructed source/inventory and promotion.
- `nonvanishing/nonvanishing-small-a` and `nonvanishing/nonvanishing-narrow-a`: failed smaller inventory trials and bounded bisections; zero new cuts.
- `nonvanishing/nonvanishing-three-a`: three-command context control, 124 modules compiled; one extra / two missing cone-key record occurrences, zero cuts.
- `grh/class-c-explanation` and `nonvanishing/class-c-explanation`: complete canonical C ledgers, single-policy counterfactuals, full edge-coverage audits and top-20 rankings.
- `nonvanishing/inventory-cone-membership-audit.json`: frozen cone-key membership of every inventory discrepancy.
- `stream-checks`: explicit 4.34.1/4.35.0 import-versus-stream comparisons, both pass.
- `read-only-auditors`: exact independent collector and C coverage-checker source.
- `hint-postmortem`: ten source/provenance replays, exact Lean errors and search coverage.
- `approved-failed-setup-erase`: exact 3,678-file user exception and protected-state audit.
- `approved-old-failed-setup-erase`: exact 1,005-file user exception and protected-state audit.
- `interim-cleanup`: stopped-root review and exact approved manifests. The provisional scan is superseded by the disposition: Setup-named/config remnants stay protected.
- `gate-invariance.json`: unchanged gate/helper hashes and inventory AST relative to PR #8.
- `unit-post-proof.log`: 77 passing pure tests including the 9.255 GB admission regression.

Source counts refer to the original root-package closure; declarations are compiled records, including repeated generated records. Every new result needs a winning full-gate trial. A completed fallback with zero new cuts is not presented as newly proved pruning. Resource minima are observed host free bytes amid other writers; peak RSS is the owned process tree or higher tool observation.

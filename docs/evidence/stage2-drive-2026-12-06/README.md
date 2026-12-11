# Drive continuation evidence

These are compact copies of receipts from
`${RUN_VOLUME}/stage2-runs/fold-s2-1205` and
`${RUN_VOLUME}/proof-reducer/stage1-migration-20261206`.
Full sources, compiled artifacts, build logs, export payloads and erase manifests
remain on the drive. The internal migration sources remain intact.

`bindings.json` records each original path, original SHA-256 and size, exported
path, exported SHA-256 and encoding. For a gzip export, decompress before checking
the original hash. Compression metadata is not proof data.

| Record | Meaning |
| --- | --- |
| `migration/verified-copy-audit.json` | Independently read-back-verified SHA scopes, cache counts, ownership and links |
| `migration/compiled-byte-comparison.json` | All 5,848 canary compiled parts compared with the internal publication |
| `migration/alias-switched.json` | Alias switch after the successful canary; internal original retained |
| `migration/internal-backup-erase-proposal.json` | Exact proposed duplicate paths; not an erase receipt |
| `*/status.json`, `gate.json`, `publication.json` | Completion, mandatory gates and publication; a running snapshot is not an accepted result |
| `*/source-plan.json.gz` | Exact cumulative edits relative to the retained S1 input |
| `*/inventory-check.json`, `contexts.json`, `wrapper-bindings.json` | Planned source inventory and rebuilt caller/binding checks |
| `*/repairs.json` | Compiler-driven form retries and final withdrawals, kept separate |
| `*/controller-reschedule.json` | Deliberate stop, exact sender/recipient and measured scheduling reason |
| `*/workspace-cleaned.json` | Private unpublished workspace erase with real host free-space readings |
| `*/cleanup-reference-audit.json` | Protected setup/link scan before an erase |
| `*/missing-hint-reference-finding.json` | Concrete `.ilean` omission and compiler rejection; no publication |
| `jobs/` | Supervisor wall time, RSS, free-space samples and exit status |
| `runtimes/` | SHA-bound frozen source and native-reader identities |
| `native/` | Pinned compiler controls, including multi-line statement layout |
| `closing/final-followup-admission.json` | Remaining fixed deadline versus full transaction reserves; no new candidate |
| `closing/source-capture-audit.json` | Computational caller limitation, read-only screen and two specific manual reviews |
| `closing/cleanup-ledger-drive.json` | Every actual private-workspace erase and host-space pair |
| `closing/drive-watch-v2-stop.json`, `session-close.json` | Attributed event audit, owned collector stop and final host readings |

Only a completed mandatory gate followed by a publication receipt contributes
accepted savings. Generated inventory changes in a cumulative result must not be
added again as incremental source removals. Pilot form retries, ultimate restores,
resource/time holds and intentional operator stops have different meanings.

See [the measured report](../../history/STAGE2-MEASURE.md) and
[migration report](../../history/STAGE2-SANDISK-2026-12-06.md) for the corresponding tables.

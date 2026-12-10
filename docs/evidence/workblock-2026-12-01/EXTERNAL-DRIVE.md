# External drive: backup return and layout hold

The user changed the initial internal-backup erasure request into a verified move back to the SanDisk. The payload is private Hall/gogetink material. The public Lean archive and its download/cache documentation cannot restore it.

The 1 TB SanDisk currently has two physical data partitions and seven APFS volumes:

| Physical data partition | Volumes | Current purpose |
| --- | --- | --- |
| Approximately 700 GB | ProofReducer, Extreme | Partial saved-native restore; destination for the returned certified backup |
| Approximately 300 GB | iOS Backups, GoGetInk, MigrationStage, MigrationControl, MigrationExecutionControl | Protected data plus source image, staging and migration evidence |

The volume count is not seven physical partitions. No partition or volume was erased or resized during this block. The saved-native restore remains incomplete. The target occupies approximately 15.6 GB allocated, but the prior accepted payload prefix is 10,631,967,696 logical bytes / 198,000 entries / 99 batches. The complete source is 126,963,627,130 bytes / 1,259,844 entries. Remaining logical payload is 116,331,659,434 bytes: at least 6,933.9 seconds of raw transfer at the existing 16 MiB/s rate, before metadata, rests and independent full verification. It cannot fit the remaining block. The fallback keeps every recovery volume and the verified returned backup on Extreme.

Before temporary migration volumes can be retired, complete and independently accept the saved-native restore, then relocate and verify their control/evidence files. Keep the saved source image until that acceptance. Any later consolidation of the two physical data partitions also needs a concrete plan protecting the GoGetInk and backup data. No such destructive consolidation was attempted here.

The backup move is complete. Fresh manifest and all per-file hashes are outside the payload at `${HOME}/storage-audits/sandisk-migration-2026-11-27/payload-erasure-review-20261201`. Copy verification and source-retirement receipts are in its sibling `archive-return-20261201`. The external destination is `${RUN_VOLUME}/internal-archive-backup-20261201`; the old internal payload is absent. Its approved retirement recovered 43,766,001,664 observed internal free bytes, with every other audit file preserved.

At 02:42 CET Dec2 the native restore target `${RUN_VOLUME}`, UUID `D0DCBEDE-E931-47B9-8A61-95E5E535EC06`, passed a bounded read-only `diskutil verifyVolume` check. The filesystem reported OK / exit0 and restored its original mounted state. No repair, copy or partition change was attempted. Device UUIDs still matched afterward, and saved source UUID `A8CDDCEB-2BFC-424D-B909-50E97098D3D9` remained read-only. Free internal space after this check was 50,290,475,008 bytes. Raw log and device snapshots remain under `workblock-1201/external-filesystem-check`.

The old mixed-prefix audit completed successfully on Nov30; its 99 raw prefix metadata logs were rehashed and are empty, and its referenced prefix-hash/evidence artifacts match. This is a review of historical receipts, not fresh full payload acceptance. First unaccepted batch is99; preserve its failed buffer and every prior receipt. Do not relaunch accepted0..98. A new immutable recovery plan must recheck current hardware/source/protected volumes, complete current-prefix and partial-buffer metadata review, then copy99 onward with the current >15GB floor. Full independent acceptance must precede retiring migration volumes. Exact references and remaining-byte calculation are in `native-restore-continuation.json` beside this report.

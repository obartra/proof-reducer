# Disk inventory, 2026-12-10

Report only. No files were erased. The private inventory contains 13,414,028
file entries and 1,497 resolved symlinks. The only home-directory `stage1-runs*`
entry is a symlink to the external run tree. All 135 unreadable directories are
Spotlight metadata; project directories were readable.

| Group | Logical GB | Allocated GB |
|---|---:|---:|
| Published results, reproduction inputs and protected caches | 651.585 | 679.387 |
| Resumable RH archive work and checkpoints | 344.386 | 354.581 |
| Superseded attempts and scratch, records retained | 348.405 | 349.253 |
| Certified duplicate exports/build copies | 0.643 | 0.722 |
| Uncertified legacy partial native copy | 1.676 | 1.704 |
| Operating-system metadata | 10.380 | 10.410 |

APFS clone extents appear in more than one directory's allocated total. These
numbers therefore do not measure reclaimable physical space. The shared APFS
container is 700 GB; the ProofReducer volume had 295.931 GB free after inventory.
Internal free space was approximately 121 GB. The inventory's per-file manifest,
resolved links, classifications and SHA-256 receipt are retained with the run.

## Proposed erase list, awaiting explicit approval

Paths below are relative to the external `stage1-runs` tree. Exact per-file
allowlists and identity metadata are retained privately. Baselines, published
results, current-link targets and Mathlib/helper caches are excluded. E001 and
E002 are entire superseded duplicate source/export copies: they contain duplicated
evidence, while original run records and the canonical published evidence remain.
Their export manifests have separate retained copies. E005–E007 are compiled-file
allowlists and exclude every setup, log, receipt, provenance and evidence child.
No unique run record is proposed for erasure.

| ID | Proposed payload | What supersedes it | Allocated upper bound, bytes |
|---|---|---|---:|
| E001 | `v01-release-final-1213/public-export` | Published `public-export-final` and canonical release evidence | 396,668,928 |
| E002 | `v01-release-final-1213/wheel-source` | Published source; finished package-build snapshot | 325,685,248 |
| E003 | `v01-release-final-1213/export-venv` | Re-creatable finished export environment | 16,756,736 |
| E004 | `v01-validation-1213/lean-4.33.0-rc2-darwin_aarch64.tar.zst` | Retained extracted SDK and authenticated download receipt | 556,236,800 |
| E005 | Allowlisted compiled fixture artifacts under `v01-release-final-1213/tmp` | Finished fixture receipts; source/setup state retained | 32,526,336 |
| E006 | Allowlisted compiled fixture artifacts under `v01-release-1213/tmp` | Finished fixture receipts; source/setup state retained | 1,069,056 |
| E007 | Allowlisted compiled fixture artifacts under `v01-validation-1213/tmp` | Finished fixture receipts; source/setup state retained | 9,695,232 |
| Total | | | 1,338,638,336 |

Real recovery is between zero and this allocated upper bound; only host free
space before and after an approved erase can measure it. Larger old attempts
remain excluded until retained setup-state references have been audited. The
active public Git common directory is `public-export-final/.git` and must stay.
The legacy native archive copy is incomplete and is not an approved substitute
for the original sparsebundle. All RH checkpoints remain resumable and stopped.

## Active v0.2 work created after the initial inventory

The initial recursive manifest excluded its own changing run directory. A 2026-12-11 02:40 UTC snapshot adds that directory below. These are `du` allocated bytes, including shared APFS clone blocks; they are not additional physical usage or an erase estimate. Root-level inventory/status files add 257,286,144 allocated bytes. Current source, SDKs, baselines, live outreach, result receipts and caches remain protected. Finished comparison/fixture/metadata scratch is listed but no further erase is proposed without a reference audit.

| Child of the active run | Allocated bytes | Role |
|---|---:|---|
| `cache` | 4,288,512 | Owned build-hook/tool caches |
| `comparison` | 19,462,582,272 | Unpruned corpus copies, tool builds, comparison outputs and records |
| `logs` | 598,016 | Run logs |
| `metadata-venv` | 33,792,000 | Finished citation/YAML validator environment |
| `outreach` | 75,839,520,768 | Retained inputs/baselines, failed RH build, current SardMoreira retry and records |
| `outreach-rh-input` | 42,958,848 | Pinned upstream source inventory |
| `proposal-copy-manifests` | 6,021,120 | Preserved duplicate-export manifests |
| `release-assets` | 2,088,960 | Prospective release evidence assets |
| `release-staging` | 25,939,968 | Sanitized per-ID bundle contents |
| `source` | 192,999,424 | Active public source branch |
| `tmp` | 28,054,745,088 | Fixture workspaces and generated helper/build artifacts; records retained |
| `toolchains` | 8,069,636,096 | Authenticated new-pin SDKs and download state |

Allocated total including root files: 131,992,457,216 bytes. Host free at this snapshot: 105,279,635,456 bytes internal and 205,574,647,808 external; ownership enabled. No proposed erase was executed. Changes since the initial inventory include this block's builds and other host/container activity; they are not attributed to one writer.

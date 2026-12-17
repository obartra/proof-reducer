# RH archive: permanently retired

On 2026-12-11, the maintainer authorized erasing the archive checkpoints, receipts and
workspaces. This work will not resume. The published R008 evidence bundle is
retained locally and on the GitHub release; its rebuilt-kernel claim is
unchanged. No completed full-baseline replay is claimed. A supported-pin
4.33.1 dependency cache and SDK remain outside the erased archive trees.
The running community RH rerun is separate and remains protected.

The status and commands below are historical; **do not run them**. The erase
report records completed sets and actual free-space changes.

---

# RH archive paused

Paused 2026-12-10 00:15–00:20 UTC at the maintainer's direction for v0.1 packaging.
All replay/component/class-B/profile controls are false. The launchd agent is
unloaded and disabled; its bootstrap and all owned Lean/checker/caffeinate
processes have exited. Checkpoints, receipts, immutable runtimes and results
remain. No payload was erased.

Baseline last status: 7,980 / 146,440 modules (the database is authoritative).
A005 is locally retained at rebuilt-kernel tier: 71 modules, 4,534 lines,
74,838 tokens, 919 records removed; 93/93 rebuilt replay receipts and all gates
passed. Accepted archive savings remain zero pending unchanged-module replay.
Class B remains aborted and must not be restarted from the old queue.

Status (while paused, status files are intentionally stale):

```sh
S="$HOME/Library/Application Support/ProofReducer/rh-archive-1210-v10/rh-service"
"$S" status all
"$S" status profile
```

Resume baseline only, after Os resumes RH work and resource admission passes:

```sh
launchctl enable gui/$(id -u)/org.proofreducer.rharchive
launchctl bootstrap gui/$(id -u) "$HOME/Library/LaunchAgents/org.proofreducer.rharchive.plist"
"$HOME/Library/Application Support/ProofReducer/rh-archive-1210-v10/rh-service" start replay
```

Stop cleanly again:

```sh
"$HOME/Library/Application Support/ProofReducer/rh-archive-1210-v10/rh-service" stop all
launchctl disable gui/$(id -u)/org.proofreducer.rharchive
# After owned workers finish their stop transaction:
launchctl bootout gui/$(id -u)/org.proofreducer.rharchive
```

Checkpoint: `${RUN_VOLUME}/stage1-runs/rh-archive-1207/checkpoints/kernel/kernel.sqlite3`.
Runtime: immutable v10, source `6e6d382`. Previous report:
[RH archive replay profiling](STAGE1-RH-ARCHIVE-2026-12-12.md).

## Read-only inventory update, 2026-12-11

The original checkpoint database now records 8,171 / 146,440 successful
module replay receipts (138,269 remaining). This supersedes only the progress
count in the earlier paused snapshot, not its gate tier. Archive work remains
shelved; no service was resumed. The inventory and proposed superseded build
payload erases are in [disk accounting](DISK-ACCOUNTING-2026-12-11.md).

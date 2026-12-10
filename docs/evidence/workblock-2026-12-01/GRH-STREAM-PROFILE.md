# GRH streaming-cone profile

Both runs indexed **11,779 modules** and exactly matched all **219,982 declaration keys and canonical owners** from the accepted closed GRH input. The original code and project source hashes are unchanged. Experiments ran serially while the other host work continued.

| Measurement | Control: native 128 / 192 MiB | Experiment: native 256 / 384 MiB |
| --- | ---: | ---: |
| Reader launches | 98.000 | 49.000 |
| Reader subprocess seconds | 339.102 | 192.712 |
| SQLite ingestion seconds | 45.527 | 43.904 |
| Frontier seconds | 30.275 | 31.538 |
| Serialization seconds | 1.208 | 1.291 |
| Steady index seconds | 416.112 | 269.446 |
| Fresh reader compilation seconds | 0.001 | 11.606 |
| Wall including clone seconds | 463.871 | 326.120 |
| Peak subprocess-tree RSS, GiB | 1.16 | 1.99 |

Readers account for 81.5% of the control index time. Increasing the Python request alone had no meaningful effect: the native reader still stopped at 128 modules or 192 MiB. The isolated experiment raised both native bounds and kept a 256-module Python request. It halved reader launches, reduced reader time **43.2%**, steady index time **35.2%**, and wall including clone/fresh compilation **29.7%**.

The larger reader remained below 2 GiB peak RSS on GRH, well below the 36 GiB job budget. This is a concrete tuning improvement, with full key/owner equivalence on the real project. It is an experiment, not a production default change. The original Native.lean and stream.py remain byte-for-byte unchanged; no baseline helper hash or validity gate was changed. A reviewable proposal patch is retained beside this report. The proposed default change remains for a later CI run and corresponding helper-version revalidation; the current block already used 57 of 60 runner minutes.

Raw timing receipts, experimental source, compiled reader and every batch remain under the run tree. The JSON summary includes hashes of both raw comparisons. Timings are observed sequential samples with continuing host activity, not a statistical benchmark.

## SQLite frontier follow-up

A separate SQLite-only experiment cloned the completed index and re-ran reachability with larger query batches. All 219,982 keys and canonical owners matched in every variant; the original database SHA and production code remained unchanged. No Lean build or native reader ran.

| Query batch | Frontier seconds | Transactions/chunks |
| --- | ---: | ---: |
|256 first control |30.909 |865 |
|1024 |26.008 |225 |
|4096 |23.863 |70 |
|256 repeated control |31.919 |865 |

The 4,096-key query was 22.8–25.2% faster for the frontier phase against the two controls, a smaller improvement than the native reader experiment. Total experiment wall time was 117.909 seconds, peak RSS 548,012,032 bytes, and minimum free space 50,066,812,928 bytes. SQLite parameter limits must be considered before making this configurable in production. This remains a measured prototype; the production 256-key frontier loop is unchanged. Raw database clones and receipts remain under `workblock-1201/grh-frontier-profile`.

RSS measurement: native/subprocess receipts sample the child process tree every0.2seconds. Separate whole-driver-family samples run every10seconds and may miss brief reader peaks; they are retained in `rss-whole-job-samples.json`. The table reports receipt maxima, not an asserted continuous maximum of every host process.

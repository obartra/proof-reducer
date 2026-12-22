# Verify this certificate

Use a trusted Git revision for the verifier and the SHA-256 manifest. A manifest
stored beside the files cannot authenticate a replacement of the entire bundle.
On Linux with Bubblewrap, Python 3.11+, Git and the pinned Lean toolchain, run
`./verify.sh` from this directory. The script builds in fresh temporary folders,
checks the deletion patch and file hashes, replays both target exports with
Lean's stock checker, and compares both proofs with the same Challenge export.
Only exit zero and a final PASS indicate success. Inspect claim.json for the
extract target, dependencies and the separate kernel gate record.

#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
trap 'echo FAIL >&2' ERR
python3 -I -B verify.py
echo PASS

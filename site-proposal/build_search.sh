#!/usr/bin/env bash
set -euo pipefail
# Keep each index isolated. The root edition has the same text as latest.
for dir in public/latest public/dev public/v/*; do
  npx --yes pagefind@1.4.0 --site "$dir"
done
cp -R public/latest/pagefind public/

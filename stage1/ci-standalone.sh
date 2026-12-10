#!/usr/bin/env bash
# Build the archived 4.34.0 sources with the already verified 4.34.1 compiler.
set -euo pipefail

root="${RUNNER_TEMP:?}/stage1-standalone"
mkdir -p "$root"/{comparator,lean4export,bin}
fetch() {
  local name=$1 revision=$2
  curl -fsSL --retry 2 --max-time 40 \
    "https://codeload.github.com/leanprover/$name/tar.gz/$revision" |
    tar -xz --strip-components=1 -C "$root/$name"
}
fetch comparator d03acab154d269c06e60e4de7e4cc85deebff94b
fetch lean4export 076e8e57707e813375e8f9da8bf989799ace9680
sed -i 's|^scope = "leanprover"$|path = "../lean4export"|; /^rev = "master"$/d' \
  "$root/comparator/lakefile.toml"
for component in comparator lean4export; do
  printf '%s\n' leanprover/lean4:v4.34.1 > "$root/$component/lean-toolchain"
done
lake -d "$root/comparator" update
lake -d "$root/comparator" build comparator
lake -d "$root/lean4export" build lean4export
GOBIN="$root/bin" go install github.com/zouuup/landrun/cmd/landrun@573aa723afb16bb1da2dbe24fc00df46cd0ad13b
{
  echo "STAGE1_COMPARATOR_434=$root/comparator/.lake/build/bin/comparator"
  echo "COMPARATOR_LEAN4EXPORT=$root/lean4export/.lake/build/bin/lean4export"
  echo "COMPARATOR_LANDRUN=$root/bin/landrun"
} >> "$GITHUB_ENV"

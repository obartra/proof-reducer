# Source this file; it creates no folders and starts no work.
export PYTHONPATH=${RUN_VOLUME}/stage1-runs/rh-archive-1208/runtime-v7
export TMPDIR=${RUN_VOLUME}/stage1-runs/rh-archive-1208/tmp
export XDG_CACHE_HOME=${RUN_VOLUME}/stage1-runs/rh-archive-1208/cache
export LAKE_CACHE_DIR=${RUN_VOLUME}/stage1-runs/rh-archive-1208/cache/lake
export LEAN_SYSROOT=${RUN_VOLUME}/cold-2026-11-30/lean-4.33.1-darwin_aarch64
export LEAN_NUM_THREADS=1
export PATH="$LEAN_SYSROOT/bin:/opt/homebrew/bin:/usr/bin:/bin"
export STAGE1_EXTERNAL_VOLUME=${RUN_VOLUME}
export STAGE1_EXTERNAL_UUID=D0DCBEDE-E931-47B9-8A61-95E5E535EC06
export STAGE1_EXTERNAL_FAILURE_MARKER=${RUN_VOLUME}/proof-reducer/stage1-migration-20261206/drive-failure-marker.json
unset ELAN_TOOLCHAIN LEAN_PATH

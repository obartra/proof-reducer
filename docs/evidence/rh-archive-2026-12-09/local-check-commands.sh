# Commands used locally; no hosted workflow.
# Run from the retained worktree or use its frozen PYTHONPATH.
# Before native/matrix checks: replay-control workers=0 and wait for drain;
# the shared heavy lock refuses overlap. All fixture/TMP output is external.
source ${RUN_VOLUME}/stage1-runs/rh-archive-1209/resume-env.sh

# Planner: production policy unset only in mocked pure tests.
env -u STAGE1_EXTERNAL_VOLUME -u STAGE1_EXTERNAL_UUID -u STAGE1_EXTERNAL_FAILURE_MARKER -u STAGE1_TEST_ARCHIVE_NATIVE -u STAGE1_TEST_NATIVE -u STAGE1_TEST_CAPTURE -u STAGE1_TEST_EXPORT_CAPTURE -u STAGE2_TEST_NATIVE /opt/homebrew/bin/python3.13 -B -m unittest -v stage1.fixture.PlannerFixtures stage1.test_mechanics stage1.test_sweep stage1.test_references stage1.test_reference_explain stage1.test_export_capture stage1.test_expected_inventory stage1.test_archive stage1.test_archive_modules stage1.test_archive_cut stage1.test_archive_tiers stage2.test_measure stage2.test_folding stage2.test_costs stage2.test_scheduling stage2.test_external

# New stock native/tier fixtures at the pinned 4.33.1 toolchain.
STAGE1_TEST_ARCHIVE_NATIVE=1 /opt/homebrew/bin/python3.13 -B -m unittest -v stage1.test_archive_tiers

# Serial kernel pin matrix; script records exact per-pin environments.
/usr/bin/caffeinate -dimsu /opt/homebrew/bin/python3.13 -B ${RUN_VOLUME}/stage1-runs/rh-archive-1209/local-kernel-job.py

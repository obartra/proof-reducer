# Hosted CI policy

Os requires explicit approval before any hosted GitHub Actions run. Do not
trigger a workflow, re-run a run/job, or re-enable the disabled workflow without
that approval. Use local planner checks and kernel fixtures instead.

All workflow files use only `workflow_dispatch`. Automatic push and pull-request
triggers are removed. The Stage 1 workflow is also disabled repository-wide to
protect older branches which still have automatic triggers; this does not remove
the manual workflow definition. A future approved manual run needs explicit
re-enabling first. No hosted run was started for the 2026-12-08 block.

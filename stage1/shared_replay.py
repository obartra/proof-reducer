"""Test support: check Lean's core library once, not in every test.

Lean 4.34 and earlier replay each module that a target imports. In a small test
project that is mostly the core library, which takes a minute or more. CI does
that replay once for each version, through the same code as `trim`, and keeps its
record in STAGE1_SHARED_REPLAY. A test may use it only if every compiled file
that Lean loads still has the same hash.

`proof-reducer` never reads this variable. Without it, tests replay everything.
"""
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

FOLDER = os.getenv('STAGE1_SHARED_REPLAY')
# The module that tests run in place of the command.
V01 = 'stage1.shared_replay' if FOLDER else 'stage1.v01'


def shared(testcase=None):
    """Let every gate in this process also look for a record in the shared folder."""
    from . import adapter, checked_modules
    own = checked_modules.find

    def find(folder, compiler, wanted):
        path, record = own(folder, compiler, wanted)
        return (path, record) if record else own(FOLDER, compiler, wanted)

    if FOLDER:
        scratch = tempfile.mkdtemp(prefix='stage1-checked-modules-')
        # Without this, `--slow` and the low-level commands check each project
        # module in a separate process, and then can't use a record.
        batch = property(lambda adapter: True, lambda adapter, value: None)
        for change in (patch.object(checked_modules, 'find', find),
                       # The low-level commands have no folder of their own.
                       patch.object(adapter.Lean434, 'checked_folder', Path(scratch), create=True),
                       patch.object(adapter.Lean434, 'kernel_batch', batch, create=True)):
            change.start()
            if testcase:
                testcase.addCleanup(change.stop)


def is_shared(row):
    """Whether this replay came from the shared folder."""
    return bool(FOLDER) and 'record' in row and (Path(FOLDER)/row['record']).is_file()


def share_with_children():
    """`--slow` runs the low-level commands as separate processes. Share there too."""
    from .runtime import Runner
    run = Runner.run

    def shared_run(runner, step, argv, *args, **options):
        argv = list(argv)
        if argv[1:4] == ['-B', '-m', 'stage1']:
            argv[3:4] = ['stage1.shared_replay', '--stage1']
        return run(runner, step, argv, *args, **options)

    Runner.run = shared_run


if __name__ == '__main__':
    shared()
    share_with_children()
    if sys.argv[1:2] == ['--stage1']:
        from .__main__ import main
        del sys.argv[1]
        sys.exit(main())
    from .v01 import main
    sys.exit(main(sys.argv[1:]))

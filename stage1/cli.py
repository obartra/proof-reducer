"""Route the build-free split away from the options shared by report and trim."""
import sys

OVERVIEW = """usage: proof-reducer {split,report,trim} ...

  split    cut the files that one module needs, without building the project
  report   list possible deletions
  trim     remove what the targets don't need and check the result with Lean

Run proof-reducer COMMAND --help for the options of each command.
"""


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv in (['-h'], ['--help']):
        print(OVERVIEW, end='')
        return 0
    if argv[:1] == ['split']:
        from .split import main as split
        return split(argv[1:])
    from .v01 import main as run
    return run(argv)


if __name__ == '__main__':
    raise SystemExit(main())

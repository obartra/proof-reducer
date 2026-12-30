"""Ask Lean which lemmas a proof uses without naming them.

A proof can use an `@[simp]` lemma that is true by `rfl` and leave no trace in
the compiled file. If a build fails without such a lemma, this says which of the
failing proofs used it, so `trim` doesn't have to guess. It is only a hint. A
build still has to pass with every choice that follows from it.
"""
import json
import re

from .core import deletion_ranges
from .runtime import CommandFailed

OPTIONS = ("-Ddiagnostics=true", "-Ddiagnostics.threshold=0")
_ENTRY = re.compile(r"^\s*(?:\[\S+\] )?(\S+) ↦ \d+")
_HEADING = re.compile(r"^\s*(?:\[\S+\] )?\S.*:\s*$")


def place(text, line, column):
    """Byte offset of a position that Lean reports. Columns count characters."""
    lines = text.split(b"\n")
    if not 0 < line <= len(lines):
        return None
    before = sum(len(row) + 1 for row in lines[:line - 1])
    return before + len(lines[line - 1].decode()[:column].encode())


def original_place(original, edits, offset):
    """Where a byte of the edited file is in the original file."""
    edits = list(edits)
    spans = [(a, b, 0) for a, b in deletion_ranges(original, [e for e in edits if not e.text])]
    spans += [(e.start, e.end, len(e.text.encode())) for e in edits if e.text]
    moved = 0
    for start, end, added in sorted(spans):
        if offset + moved < start:
            break
        moved += end - start - added
    return offset + moved


def read(lines, text):
    """Names by position, from Lean's diagnostics as JSON lines."""
    found = []
    for line in lines:
        try:
            message = json.loads(line)
            data, position = message["data"], message["pos"]
        except (ValueError, KeyError, TypeError):
            continue
        if "\u21a6" not in data:
            continue
        names, tried = set(), False
        for row in data.splitlines():
            entry = _ENTRY.match(row)
            if entry:
                if not tried:
                    names.add(entry[1])
            elif _HEADING.match(row):
                tried = "tried" in row
        offset = place(text, position["line"], position["column"])
        if names and offset is not None:
            found.append((offset, names))
    return found


def ask(adapter, root, source):
    """Check one original file again, and return what its proofs use at each position."""
    try:
        setup = adapter.new_path("setup")
        adapter.run(root, "setup", "setup-file", str(source), output=setup)
        output = adapter.new_path("hidden-uses", ".jsonl")
        adapter.run(root, "hidden-uses", "env", "lean", "--setup", str(setup), "--json", *OPTIONS, str(source), output=output)
        with output.open(errors="replace") as lines:
            return read(lines, source.read_bytes())
    except CommandFailed as exc:
        if exc.receipt["exit_code"] < 0:
            raise
        return []


def same(printed, name):
    """Lean can leave out the open namespaces when it prints a name."""
    return printed == name or name.endswith("." + printed) or printed.endswith("." + name)


def blame(places, uses, commands, names, candidates):
    """The removals that each failing command used, for those that used any.

    `places` are offsets of the errors in the original file, `commands` its
    source commands, and `names` the names of each removal in `candidates`.
    """
    failing = set()
    for p in places:
        around = [(c["end"] - c["start"], c["start"], c["end"]) for c in commands if c["start"] <= p < c["end"]]
        if around:
            failing.add(min(around)[1:])
    found = []
    for start, end in sorted(failing):
        printed = set().union(*(row for offset, row in uses if start <= offset < end))
        used = {i for i in candidates if any(same(p, n) for n in names[i] for p in printed)}
        if used and used not in found:
            found.append(used)
    return found

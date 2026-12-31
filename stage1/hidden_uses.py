"""Ask Lean which lemmas a proof uses without naming them.

A proof can use an `@[simp]` lemma that is true by `rfl` and leave no trace in
the compiled file. If a build fails without such a lemma, this says which of the
failing proofs used it, so `trim` doesn't have to guess. It is only a hint. A
build still has to pass with every choice that follows from it.
"""
import json
import re

from .core import replacements
from .runtime import CommandFailed

OPTIONS = ("-Ddiagnostics=true", "-Ddiagnostics.threshold=0", "-Dpp.fullNames=true")
_ENTRY = re.compile(r"^\s*(?:\[\S+\] )?(\S+) ↦ \d+")
_PRIVATE = re.compile(r"^_private\..*?\.0\.")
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
    moved = 0
    for start, end, text in replacements(original, edits):
        if offset + moved < start:
            break
        moved += end - start - len(text)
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
    except CommandFailed as exc:
        if exc.receipt["exit_code"] < 0:
            raise
        return []
    output = adapter.new_path("hidden-uses", ".jsonl")
    try:
        adapter.run(root, "hidden-uses", "env", "lean", "--setup", str(setup), "--json", *OPTIONS, str(source), output=output)
    except CommandFailed as exc:
        # Lean can fail to print the diagnostics of one declaration. The rest is still useful.
        if exc.receipt["exit_code"] < 0:
            raise
        if not output.is_file():
            return []
    with output.open(errors="replace") as lines:
        return read(lines, source.read_bytes())


def created(adapter, root, module, source, commands):
    """The commands behind each declaration of an original file, or nothing if Lean can't say.

    A proof can make Lean store hidden declarations that nothing refers to, such
    as the equations of a function from another file.
    """
    try:
        setup = adapter.new_path("setup")
        adapter.run(root, "setup", "setup-file", str(source), output=setup)
        rows = adapter.native(root, "created", ["created", str(source), module, str(setup)])[0]
    except CommandFailed as exc:
        if exc.receipt["exit_code"] < 0:
            raise
        return {}
    return {tuple(key): {c["id"] for c in commands if row["start"] <= c["start"] < row["end"]}
            for row in rows for key in row["keys"]}


def same(printed, name):
    """Lean prints a private name without the prefix that makes it private."""
    return _PRIVATE.sub("", printed) == _PRIVATE.sub("", name)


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

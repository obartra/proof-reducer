"""Definitions that store their own line number.

`unreachable!`, `panic!` and `assert!` put the line of the source in the compiled
definition, for their error message. Such a definition changes if it moves, so
`trim` leaves blank lines where it removes code above it.
"""
from collections import defaultdict
from contextlib import closing
import json
import sqlite3
import zlib

STORE = {("panicWithPos",), ("panicWithPosWithDecl",)}


def commands(database, mapping):
    """The ids of the source commands whose definitions store a line number."""
    if not database:
        return set()
    owners = defaultdict(set)
    for record in mapping["records"]:
        if record.get("command_id") is not None:
            owners[record["module"], tuple(record["key"])].add(record["command_id"])
    for command in mapping["commands"]:
        for module in command["aliases"]:
            for name in command["anchors"]:
                owners[module, tuple(name.split("."))].add(command["id"])
    found = set()
    with closing(sqlite3.connect(f"file:{database}?mode=ro", uri=True)) as db:
        for name, module, raw in db.execute("SELECT id, owner, edges FROM declarations WHERE kind != 'theorem'"):
            if isinstance(raw, bytes):
                raw = zlib.decompress(raw).decode()
            if "panicWithPos" not in raw or not STORE & {tuple(e) for e in json.loads(raw)}:
                continue
            # Lean can store it in a helper, such as `foo._unsafe_rec`.
            key = tuple(json.loads(name))
            found |= next((owners[module, key[:n]] for n in range(len(key), 0, -1) if (module, key[:n]) in owners), set())
    return found

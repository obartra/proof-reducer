"""Build and query a disk-backed index of compiled declaration dependencies."""

import gzip
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import sys
import time
import zlib

from .runtime import atomic

BATCH = 256


def key(components):
    return json.dumps(components, ensure_ascii=False, separators=(",", ":"))


def load_batch(db, lines, batch, check, compact=False, *, batch_commit=False):
    """Optionally commit one verified batch, rolling back every partial batch.

    The default preserves historical per-module durability. The opt-in changes
    transaction boundaries only; coverage, counts, ownership and edges use the
    identical parser. It must not commit an unrelated caller transaction.
    """
    if not batch_commit:
        return _load_batch(db, lines, batch, check, compact, commit_modules=True)
    if db.in_transaction:
        raise ValueError('batch ingestion requires a clean transaction boundary')
    db.execute('BEGIN')
    try:
        _load_batch(db, lines, batch, check, compact, commit_modules=False)
        db.commit()
    except BaseException:
        db.rollback()
        raise


def _load_batch(db, lines, batch, check, compact, *, commit_modules):
    """Commit a complete module at a time. Never use a partial module."""
    current, count, imports = None, 0, []
    done = set()
    allowed = set(batch)
    pending_rows = []

    def flush():
        db.executemany("INSERT INTO declarations VALUES (?, ?, ?, ?, ?)", pending_rows)
        pending_rows.clear()

    for n, line in enumerate(lines):
        if n % 256 == 0:
            check()
        row = json.loads(line)
        if "module" in row:
            current = row["module"]
            if current not in allowed or current in done:
                raise ValueError(f"unexpected compiled module {current}")
            count, imports = row["count"], row["imports"]
        elif "complete" in row:
            if current != row["complete"] or count != 0:
                raise ValueError("incomplete compiled module inventory")
            flush()
            db.executemany("INSERT OR IGNORE INTO modules(name, indexed) VALUES (?, 0)",
                           [(name,) for name in imports])
            db.execute("UPDATE modules SET indexed=1, imports=? WHERE name=?", (key(imports), current))
            if commit_modules:
                db.commit()
            allowed.update(imports)
            done.add(current)
            current = None
        else:
            if current is None or count <= 0:
                raise ValueError("compiled declaration outside its module")
            edges = key(row["edges"])
            if compact:
                edges = zlib.compress(edges.encode(), level=1)
            pending_rows.append((key(row["key"]), current, edges, row["kind"], str(row["typeHash"])))
            if len(pending_rows) >= 512:
                flush()
            count -= 1
    if current is not None or not done:
        raise ValueError("compiled module batch produced incomplete output")


def import_order(db, roots):
    """Lean records modules in depth-first postorder, with dependency order intact."""
    adjacency = {name: json.loads(imports) for name, imports in db.execute(
        "SELECT name, imports FROM modules")}
    order = {}
    stack = [(name, False) for name in reversed(roots)]
    while stack:
        name, finished = stack.pop()
        if name in order:
            continue
        if finished:
            order[name] = len(order)
        else:
            stack.append((name, True))
            stack.extend((child, False) for child in reversed(adjacency[name]))
    return order


def resolve(db, ident, order):
    entries = db.execute("SELECT owner, edges, kind, type_hash FROM declarations WHERE id=?",
                         (ident,)).fetchall()
    return choose_owner(entries, ident, order)


def choose_owner(entries, ident, order):
    if not entries:
        raise ValueError(f"compiled cone dependency missing from the index: {ident}")
    entries.sort(key=lambda entry: order[entry[0]])
    first = entries[0]
    if len(entries) == 1:
        return first[:2]
    # Lean records first ownership and may choose a later proof of the same
    # automatically generated theorem. Other duplicate kinds are ambiguous.
    if any(entry[2] == "other" or entry[3] != first[3] for entry in entries):
        raise ValueError(f"ambiguous compiled declaration {ident}")
    info = next((entry for entry in reversed(entries) if entry[2] == "theorem"), entries[-1])
    return first[0], info[1]


def resolve_many(db, identifiers, order):
    """One indexed read per frontier chunk, with the same duplicate-owner rule."""
    entries = {ident: [] for ident in identifiers}
    placeholders = ",".join("?" for _ in identifiers)
    for ident, owner, edges, kind, type_hash in db.execute(
        f"SELECT id, owner, edges, kind, type_hash FROM declarations WHERE id IN ({placeholders})",
        identifiers,
    ):
        entries[ident].append((owner, edges, kind, type_hash))
    return {ident: choose_owner(rows, ident, order) for ident, rows in entries.items()}


def build_cone(adapter, root, modules):
    stamp = adapter.new_path("stream-cone")
    database = stamp.with_suffix(".sqlite")
    receipts = []
    peak_rss = 0
    child_seconds = ingest_seconds = 0
    compact = os.getenv("STAGE1_STREAM_COMPACT", "1") != "0"
    began_compile = time.monotonic()
    binary = adapter.compile_stream_reader(root)
    compile_seconds = time.monotonic() - began_compile
    with sqlite3.connect(database) as db:
        db.executescript("""
            CREATE TABLE modules(name TEXT PRIMARY KEY, indexed INTEGER, imports TEXT);
            CREATE TABLE declarations(id TEXT, owner TEXT, edges TEXT, kind TEXT, type_hash TEXT,
                                      PRIMARY KEY(id, owner));
            CREATE TABLE frontier(id TEXT PRIMARY KEY, visited INTEGER DEFAULT 0, owner TEXT);
        """)
        db.executemany("INSERT INTO modules(name, indexed) VALUES (?, 0)", [(name,) for name in sorted(modules)])
        db.commit()
        check = lambda: adapter.runner.check(root)
        while True:
            batch = [row[0] for row in db.execute(
                "SELECT name FROM modules WHERE indexed=0 ORDER BY name LIMIT ?", (BATCH,))]
            if not batch:
                break
            request = adapter.new_path("module-batch-request")
            output = adapter.new_path("module-batch", ".jsonl.gz" if compact else ".jsonl")
            indexed_names = [r[0] for r in db.execute("SELECT name FROM modules WHERE indexed=1")]
            atomic(request, {"modules": batch, "indexed": indexed_names})
            args = ["lake", "env", str(binary), "stream", str(request)]
            if compact:
                capture = Path(__file__).with_name("stream_capture.py")
                argv = [sys.executable, str(capture), str(output), *args, "-"]
            else:
                argv = [*args, str(output)]
            receipt = adapter.runner.run("module-batch", argv, root)
            peak_rss = max(peak_rss, receipt["peak_rss_bytes"])
            child_seconds += receipt["wall_seconds"]
            began = time.monotonic()
            try:
                with (gzip.open(output, "rt", encoding="utf-8") if compact else output.open()) as stream:
                    load_batch(db, stream, batch, check, compact,
                               batch_commit=getattr(adapter, 'analysis_batch_commit', False))
            except sqlite3.IntegrityError as exc:
                raise ValueError("ambiguous compiled declaration owner") from exc
            ingest_seconds += time.monotonic() - began
            receipts.append(receipt)
        order = import_order(db, sorted(modules))
        db.executemany("INSERT INTO frontier(id) VALUES (?)",
                       [(key(name.split(".")),) for name in adapter.targets])
        db.commit()
        began_frontier = time.monotonic()
        while True:
            check()
            pending = db.execute("SELECT id FROM frontier WHERE visited=0 LIMIT 256").fetchall()
            if not pending:
                break
            resolved = resolve_many(db, [ident for (ident,) in pending], order)
            additions, updates = set(), []
            for (ident,) in pending:
                owner, edges = resolved[ident]
                if isinstance(edges, bytes):
                    edges = zlib.decompress(edges)
                additions.update(key(edge) for edge in json.loads(edges))
                updates.append((owner, ident))
            db.executemany("INSERT OR IGNORE INTO frontier(id) VALUES (?)", [(ident,) for ident in sorted(additions)])
            db.executemany("UPDATE frontier SET visited=1, owner=? WHERE id=?", updates)
            db.commit()
        frontier_seconds = time.monotonic() - began_frontier
        began_serialize = time.monotonic()
        owners = [{"key": json.loads(ident), "module": module} for ident, module in db.execute(
            "SELECT id, owner FROM frontier ORDER BY id")]
        indexed = db.execute("SELECT count(*) FROM modules").fetchone()[0]
    result = {"cone": [row["key"] for row in owners], "owners": owners}
    atomic(stamp, result)
    with stamp.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    return result, {"evidence": stamp.name, "evidence_sha256": digest,
                    "database": database.name, "modules_indexed": indexed,
                    "compressed_artifacts": compact,
                    "peak_rss_bytes": peak_rss, "child_seconds": child_seconds,
                    "ingest_seconds": ingest_seconds, "compile_seconds": compile_seconds,
                    "frontier_seconds": frontier_seconds,
                    "serialize_seconds": time.monotonic() - began_serialize, "batches": receipts}

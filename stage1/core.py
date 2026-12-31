"""Planning and recovery independent of Lean's release-specific interfaces."""

from bisect import bisect_left
from dataclasses import dataclass
from pathlib import Path

from .leanlean_tokens import count_lean_tokens_in_source, remove_lean_comments


# Only inspect plain declaration syntax. Unknown wrappers can register elaborators,
# change environment extensions, or expand into more than one command.
ORDINARY = {
    "Lean.Parser.Command." + kind
    for kind in ("theorem", "definition", "abbrev", "opaque", "inductive", "structure")
}


@dataclass(frozen=True)
class Edit:
    module: str
    start: int
    end: int
    keys: tuple
    whole: bool = False
    text: str = ""  # What to write instead. Only import lines use it.
    line: bool = False  # Changes nothing here, but keeps `start` on its original line.


def import_closure(index, roots):
    """Follow module imports only; declaration dependencies are irrelevant here."""
    rows = {row["module"]: row for row in index}
    pending, seen = list(roots), set()
    while pending:
        module = pending.pop()
        if module in seen:
            continue
        seen.add(module)
        if module in rows:
            pending.extend(rows[module]["imports"])
    return seen


def near_target_order(index, modules, roots):
    """Prefer modules near protected targets for a bounded declaration pilot."""
    imports = {row["module"]: row["imports"] for row in index}
    distance, frontier = {}, set(roots)
    level = 0
    while frontier:
        current = frontier - distance.keys()
        if not current:
            break
        distance.update((module, level) for module in current)
        frontier = {dep for module in current for dep in imports.get(module, ())}
        level += 1
    return sorted(modules, key=lambda module: (distance.get(module, float("inf")), module))


def module_plan(index, sources, target_modules, protected=()):
    closure = import_closure(index, target_modules)
    retained = closure | import_closure(index, protected)
    rows = {row["module"]: row for row in index}
    edits = [Edit(module, 0, len(source), tuple(
        tuple(d["key"]) for d in rows.get(module, {}).get("declarations", [])
    ), True) for module, source in sorted(sources.items()) if module not in retained]
    return edits, closure


def shared_declaration_keys(index):
    # Lean can realize the same generated theorem in several importing modules.
    # Preserve every copy even when the target cone does not reference it.
    return {
        tuple(decl["key"])
        for row in index
        for decl in row["declarations"]
        if decl.get("canonical_module", row["module"]) != row["module"]
    }


def plan(index, commands, cone, source, roots, editable):
    rows = {row["module"]: row for row in index}
    names = {tuple(key) for key in cone} | shared_declaration_keys(index)
    references = {
        name.removeprefix("_root_.")
        for entries in commands.values()
        for cmd in entries
        if cmd["kind"].rsplit(".", 1)[-1] in {"attribute", "export"}
        for name in cmd["idents"]
    }
    edits, reasons = [], {}
    removable = set()
    for module, row in rows.items():
        if module not in editable:
            reasons[module] = "dependency, configured challenge, or outside editable source roots"
            continue
        own = {tuple(item["key"]) for item in row["declarations"]}
        inventory = commands.get(module, [])
        assigned = [tuple(key) for cmd in inventory for key in cmd["keys"]]
        if set(assigned) != own or len(assigned) != len(own):
            reasons[module] = "source inventory and compiled ownership disagree"
            continue
        module_edits = []
        for cmd in inventory:
            keys = tuple(tuple(k) for k in cmd["keys"])
            if not keys or cmd["kind"] not in ORDINARY or names.intersection(keys):
                continue
            raw = source[module][cmd["start"]:cmd["end"]].decode("utf-8")
            if "@[" in raw or any(
                ".".join(map(str, key[i:])) in references
                for key in keys for i in range(len(key))
            ):
                continue
            module_edits.append(Edit(module, cmd["start"], cmd["end"], keys))
        edits.extend(module_edits)
        if len(module_edits) == len(inventory) and module not in roots:
            removable.add(module)

    # A surviving module protects its entire import closure, including empty files.
    pending = list(rows.keys() - removable)
    surviving = set(pending)
    while pending:
        module = pending.pop()
        for dependency in rows[module]["imports"]:
            if dependency in rows and dependency not in surviving:
                surviving.add(dependency)
                pending.append(dependency)
    removed = removable - surviving
    return [e for e in edits if e.module not in removed] + [
        Edit(module, 0, len(source[module]), tuple(
            tuple(d["key"]) for d in rows[module]["declarations"]
        ), True)
        for module in sorted(removed)
    ], reasons


def deletion_ranges(source, edits):
    """Coalesce deleted command lines and compact only their adjoining gaps."""
    spans = []
    tail = 0
    for edit in sorted(edits, key=lambda e: e.start):
        start, end = edit.start, edit.end
        if not tail <= start < end <= len(source):
            raise ValueError("overlapping or invalid native command spans")
        tail = end
        # Never consume an adjacent comment or a surviving same-line token.
        left = source.rfind(b"\n", 0, start) + 1
        right = source.find(b"\n", end - 1)
        right = len(source) if right < 0 else right + 1
        if source[left:start].strip(b" \t") or source[end:right].strip(b" \t\r\n"):
            spans.append((start, end, False))
            continue
        if spans and spans[-1][2] and not source[spans[-1][1]:left].strip(b" \t\r\n"):
            left = spans.pop()[0]
        spans.append((left, right, True))

    for start, end, full in spans:
        if full:
            line_start, line_end = start, end
            while start:
                prev = source.rfind(b"\n", 0, start - 1) + 1
                if source[prev:start].strip(b" \t\r\n"):
                    break
                start = prev
            # Keep one original blank line between surviving commands, never
            # introduce one, and leave all unrelated whitespace untouched.
            while end < len(source):
                stop = source.find(b"\n", end)
                stop = len(source) if stop < 0 else stop + 1
                if source[end:stop].strip(b" \t\r\n"):
                    break
                end = stop
            if start and end < len(source):
                if start < line_start:
                    start = source.index(b"\n", start) + 1
                elif end > line_end:
                    end = source.rfind(b"\n", line_end - 1, end - 1) + 1
        yield start, end


OFFSETS = {"start", "end", "head_end", "in_start", "in_end"}


def original_offsets(value, data):
    """Move parser offsets to the bytes on disk.

    Lean reads each Windows line ending as one character, so its offsets fall
    behind by one byte a line.
    """
    if b"\r\n" not in data:
        return value
    ends, at = [], data.find(b"\r\n")
    while at >= 0:
        ends.append(at - len(ends))  # Offset of this line's end in Lean's copy.
        at = data.find(b"\r\n", at + 2)
    move = lambda offset: offset + bisect_left(ends, offset)
    def convert(item):
        if isinstance(item, list):
            return [convert(x) for x in item]
        if isinstance(item, dict):
            return {k: move(v) if k in OFFSETS and type(v) is int
                    else [[move(a), move(b)] for a, b in v] if k == "mutual_members"
                    else convert(v) for k, v in item.items()}
        return item
    return convert(value)


def replacements(original, edits):
    """The sorted ranges to replace, each with its new bytes."""
    edits = list(edits)
    spans = [(a, b, b"") for a, b in deletion_ranges(original, [e for e in edits if not e.text and not e.line])]
    spans = sorted(spans + [(e.start, e.end, e.text.encode()) for e in edits if e.text])
    fixed = sorted((e.start for e in edits if e.line), reverse=True)
    lost, last = 0, None
    for number, (start, end, text) in enumerate([*spans, (len(original), len(original), b"")]):
        # Leave blank lines where the last removal above each fixed place was.
        while fixed and fixed[-1] <= start:
            fixed.pop()
            if last is not None and lost > 0:
                a, b, before = spans[last]
                spans[last] = (a, b, before + b"\n" * lost)
                lost = 0
        if number < len(spans):
            lost += original.count(b"\n", start, end) - text.count(b"\n")
            last = number
    return spans


def overlay(original, edits):
    pieces = []
    cursor = 0
    for start, end, text in replacements(original, edits):
        if not cursor <= start < end <= len(original):
            raise ValueError("overlapping source edits")
        pieces += [original[cursor:start], text]
        cursor = end
    pieces.append(original[cursor:])
    return b"".join(pieces)


def recover(edits, attempt, checkpoint):
    """Keep a known-passing subset. Test module groups before command groups."""
    if attempt(edits):
        return edits, {}
    accepted = []
    restored = {}

    def add(groups):
        trial = [edit for group in groups for edit in group]
        if attempt(accepted + trial):
            accepted.extend(trial)
        elif len(groups) > 1:
            mid = len(groups) // 2
            add(groups[:mid])
            add(groups[mid:])
        elif len(trial) > 1:
            add([[edit] for edit in trial])
        else:
            restored[trial[0]] = "failed build or validity gate with this deletion"
            checkpoint(accepted, restored)

    groups = {}
    for edit in edits:
        groups.setdefault(edit.module, []).append(edit)
    if groups:
        partitions = list(groups.values())
        if len(partitions) == 1:
            partitions = [[edit] for edit in edits]
        if len(partitions) == 1:
            restored[edits[0]] = "failed build or validity gate with this deletion"
            checkpoint(accepted, restored)
        else:
            mid = len(partitions) // 2
            add(partitions[:mid])
            add(partitions[mid:])
    return accepted, restored


def metrics(source):
    if source is None:
        return dict(files=0, lines=0, leanlean_tokens=0)
    text = source.decode("utf-8")
    return dict(files=1, lines=sum(bool(line.strip()) for line in
                remove_lean_comments(text).splitlines()),
                leanlean_tokens=count_lean_tokens_in_source(text))


def read_sources(root, config):
    """Discover Lake library globs and executable roots from resolved Lake TOML."""
    base = root / config.get("srcDir", ".")
    modules, roots = {}, set()
    for lib in config.get("lean_lib", []):
        src = (base / lib.get("srcDir", ".")).resolve()
        declared = lib.get("roots", [lib["name"]])
        roots.update(declared)
        for glob in set(declared + lib.get("globs", declared)):
            prefix = glob[:-2] if glob.endswith((".+", ".*")) else glob
            prefix_path = src.joinpath(*prefix.split("."))
            if not glob.endswith(".+"):
                path = prefix_path.with_suffix(".lean")
                if path.is_file():
                    register(modules, prefix, path)
            if glob.endswith((".+", ".*")):
                for path in prefix_path.rglob("*.lean"):
                    name = ".".join(path.relative_to(src).with_suffix("").parts)
                    register(modules, name, path)
        # Library roots recursively include local modules imported inside the
        # namespace even if they are omitted from the default library globs.
        for name in declared:
            for path in src.joinpath(*name.split(".")).rglob("*.lean"):
                module = ".".join(path.relative_to(src).with_suffix("").parts)
                register(modules, module, path)
    for exe in config.get("lean_exe", []):
        name = exe.get("root", exe["name"])
        src = base / exe.get("srcDir", ".")
        path = src.joinpath(*name.split(".")).with_suffix(".lean")
        if path.is_file():
            register(modules, name, path)
            roots.add(name)
    if any(not path.resolve().is_relative_to(root) for path in modules.values()):
        raise ValueError("Lake source roots outside the copied project")
    return modules, roots


def register(modules, name, path: Path):
    path = path.resolve()
    if name in modules and modules[name] != path:
        raise ValueError(f"ambiguous Lake module {name}")
    modules[name] = path

"""Compare the statements in two proof exports from the same Lean version.

`leanexport` writes one JSON object on each line. Names, levels and expressions
have increasing numbers, and later lines refer to them. A statement needs few of
those lines, so read only the ones that it reaches.
"""
from bisect import bisect_right
import hashlib
import json
import mmap
import re

BLOCK = 1 << 16
_OTHER = re.compile(rb'^\{"(?:in|il|def|thm|axiom|opaque|quot|inductive)":.*$', re.M)
_EXPRESSION = re.compile(rb'"ie":(\d+)[,}]')
_PROOF = re.compile(r"_proof_\d+")
_LITERALS = {"natVal": ("Nat",), "strVal": ("String", "Char", "List", "Nat")}


class StatementsDiffer(ValueError):
    pass


class Export:
    def __init__(self, path):
        with path.open("rb") as stream:
            self.data = mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ)
        self.names, self.levels, self.declarations, self.axioms = {0: ()}, {0: ("zero",)}, {}, set()
        self.blocks, self.starts, self.first = {}, [], []
        self.digests, self.used = {}, {}
        for match in _OTHER.finditer(self.data):
            self.record(json.loads(match[0]))
        start = 0
        while start < len(self.data):
            end = self.data.find(b"\n", min(start + BLOCK, len(self.data)))
            end = len(self.data) if end < 0 else end + 1
            found = _EXPRESSION.search(self.data, start, end)
            if found:
                self.starts.append((start, end))
                self.first.append(int(found[1]))
            start = end

        if any(a >= b for a, b in zip(self.first, self.first[1:])):
            raise ValueError("the export's expressions are out of order")

    def record(self, row):
        if "in" in row:
            part = row.get("str") or row["num"]
            self.add(self.names, row["in"], (*self.names[part["pre"]], part["str"] if "str" in row else part["i"]))
        elif "il" in row:
            kind = next(k for k in row if k != "il")
            value = row[kind]
            parts = [self.names[value]] if kind == "param" else [
                self.levels[v] for v in (value if isinstance(value, list) else [value])]
            self.add(self.levels, row["il"], (kind, *parts))
        else:
            kind, value = next(iter(row.items()))
            if kind == "inductive":
                members = [*value["types"], *value["ctors"], *value["recs"]]
            else:
                members = [value]
            for member in members:
                self.add(self.declarations, self.names[member["name"]], (kind, value))
            if kind == "axiom":
                self.axioms.add(self.names[value["name"]])

    @staticmethod
    def add(table, key, value):
        if key in table:
            raise ValueError(f"the export defines {key} twice")
        table[key] = value

    def expression(self, number):
        block = bisect_right(self.first, number) - 1
        if block < 0:
            raise ValueError(f"the export has no expression {number}")
        rows = self.blocks.get(block)
        if rows is None:
            rows = self.blocks[block] = {}
            for line in self.data[slice(*self.starts[block])].splitlines():
                found = _EXPRESSION.search(line)
                if found:
                    self.add(rows, int(found[1]), line)
        return json.loads(rows[number])

    def digest(self, root):
        """A hash of an expression with every name written out, and the names that it uses."""
        stack = [root]
        while stack:
            number = stack[-1]
            if number in self.digests:
                stack.pop()
                continue
            row = self.expression(number)
            if row.pop("ie") != number or len(row) != 1:
                raise ValueError(f"unexpected expression in the export: {number}")
            kind, value = next(iter(row.items()))
            children = [value[k] for k in ("fn", "arg", "type", "value", "body", "struct", "expr") if isinstance(value, dict) and k in value]
            proof = self.generated_proof(value) if kind == "const" else None
            if proof:
                children = [proof["type"]]
            waiting = [c for c in children if c not in self.digests]
            if waiting:
                stack += waiting
                continue
            used = set()
            if proof:
                # Lean numbers these again after a removal. Any proof of the same thing will do.
                kind, text = "proof", [self.digests[proof["type"]], [self.names[p] for p in proof["levelParams"]],
                                       [self.levels[u] for u in value["us"]]]
            elif kind == "const":
                text = [self.names[value["name"]], [self.levels[u] for u in value["us"]]]
                used.add(self.names[value["name"]])
            elif kind == "sort":
                text = self.levels[value]
            elif kind in ("natVal", "strVal", "bvar"):
                text = value
                used.update((n,) for n in _LITERALS.get(kind, ()))
            elif kind in ("app", "lam", "forallE", "letE", "proj", "mdata"):
                text = {k: self.digests[v] if k in ("fn", "arg", "type", "value", "body", "struct", "expr") else
                        written(self.names[v]) if k == "name" else
                        self.names[v] if k == "typeName" else v for k, v in value.items()}
                if kind == "proj":
                    used.add(self.names[value["typeName"]])
            else:
                raise ValueError(f"unknown expression in the export: {kind}")
            self.digests[number] = hashlib.sha256(json.dumps([kind, text], sort_keys=True).encode()).hexdigest()
            self.used[number] = (children, used)
            stack.pop()
        return self.digests[root]

    def generated_proof(self, value):
        name = self.names[value["name"]]
        if name and isinstance(name[-1], str) and _PROOF.fullmatch(name[-1]):
            kind, row = self.declarations.get(name, ("", None))
            return row if kind == "thm" else None

    def constants(self, roots):
        found, seen, stack = set(), set(), list(roots)
        while stack:
            number = stack.pop()
            if number not in seen:
                seen.add(number)
                children, used = self.used[number]
                found |= used
                stack += children
        return found

    def plain(self, value, key=""):
        """A declaration with its numbers replaced by what they stand for."""
        if isinstance(value, dict):
            return {k: self.plain(v, k) for k, v in value.items()}
        if key in ("name", "induct", "ctor", "all", "levelParams", "ctors"):
            return [self.plain(v, key) for v in value] if isinstance(value, list) else self.names[value]
        if key in ("type", "value", "rhs"):
            return self.digest(value)
        if isinstance(value, list):
            return [self.plain(v) for v in value]
        return value

    def statement(self, name):
        """What a declaration says, and the names that it needs. A proof isn't part of it."""
        if name not in self.declarations:
            raise ValueError(f"the export has no {'.'.join(map(str, name))}")
        kind, value = self.declarations[name]
        value = {k: v for k, v in value.items() if not (kind == "thm" and k in ("value", "all"))}
        text = [kind, self.plain(value)]
        numbers = []
        def collect(item):
            if isinstance(item, dict):
                numbers.extend(v for k, v in item.items() if k in ("type", "value", "rhs"))
                for v in item.values():
                    collect(v)
            elif isinstance(item, list):
                for v in item:
                    collect(v)
        collect(value)
        return text, self.constants(numbers)


def written(name):
    """The name of a bound variable as the source has it.

    Lean adds numbers to a name that a macro made or that nothing can refer to.
    They depend on the code before it.
    """
    return (*name[:name.index("_@")], "_@") if "_@" in name else name


def compare(original, result, targets, axioms, primitives=()):
    """Raise unless every target says the same in both exports, down to each definition that it uses.

    For a definition, that includes its value.
    `primitives` have their own rules in a checker, so they must be the same too.
    """
    before, after = Export(original), Export(result)
    with before.data, after.data:
        # Compare whole names. The one-part name «Classical.choice» only looks like the axiom.
        extra = after.axioms - {tuple(a.split(".")) for a in axioms}
        if extra:
            raise ValueError(f"forbidden axioms in the result: {sorted('.'.join(map(str, a)) for a in extra)}")
        waiting = [by_name(after, t) for t in targets]
        waiting += [n for n in (tuple(p.split(".")) for p in primitives) if n in before.declarations or n in after.declarations]
        seen = set(waiting)
        while waiting:
            name = waiting.pop()
            (left, uses), (right, needs) = before.statement(name), after.statement(name)
            if left != right or uses != needs:
                raise StatementsDiffer(f"the original and the result differ in {'.'.join(map(str, name))}")
            waiting += needs - seen
            seen |= needs
        return dict(passed=True, targets=sorted(targets), declarations=len(seen),
                    axioms=sorted(".".join(map(str, a)) for a in after.axioms))


def by_name(export, target):
    found = [n for n in export.declarations if ".".join(map(str, n)) == target]
    if len(found) != 1:
        raise ValueError(f"the export has {len(found)} declarations with the name {target}")
    return found[0]

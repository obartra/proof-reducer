"""No-elaboration command reference graph and conservative hint-list edits.

All offsets refer to the immutable original source, not to an edited workspace.
The graph is a proposal: the ordinary inventory and kernel gate still decide.
"""

from bisect import bisect_right
from collections import Counter, defaultdict, deque
import gzip
import hashlib
import json
import re

from .ilean import read as read_ilean

from .core import metrics
from .fastmap import Positions
from .leanlean_tokens import remove_lean_comments
from .runtime import atomic, sha


IDENT = r"(?:«[^»\n]+»|[^\W\d][\w'!?]*|_[\w'!?]+)"
LEX = re.compile(IDENT + r"(?:\." + IDENT + r")*|:=|<;>|=>|[^\s]", re.UNICODE)
NAME = re.compile(IDENT + r"(?:\." + IDENT + r")*\Z", re.UNICODE)
TACTICS = {
    "simp",
    "simp_all",
    "simp?",
    "linarith",
    "nlinarith",
    "positivity",
    "polyrith",
    "rw",
    "erw",
    "simp_rw",
    "dsimp",
    "norm_num",
    "field_simp",
}
REQUIRED_LIST = {"rw", "erw", "simp_rw"}


def tokens(data):
    text = data.decode()
    masked = remove_lean_comments(text, mask_strings=True)
    # Masking preserves character offsets, not byte offsets of Unicode comments.
    offsets, pos = [0], 0
    for ch in text:
        pos += len(ch.encode())
        offsets.append(pos)
    return [
        (m.group(), offsets[m.start()], offsets[m.end()]) for m in LEX.finditer(masked)
    ]


def hint_lists(data, command, syntax=None):
    """Recognized tactic lemma-list entries, inside a proof body only.

    Whole compound hint entries can be dropped; non-hint terms, quotations and
    unknown grammars are retained. `simp only []` stays `simp only []`: dropping
    `only` would change proof search. Empty ordinary lists can become bare tactics.
    """
    ts = tokens(data[command["start"] : command["end"]])
    ts = [(v, s + command["start"], e + command["start"]) for v, s, e in ts]
    stack, pairs, assignment = [], {}, None
    for i, (v, s, e) in enumerate(ts):
        if v == ":=" and not stack and assignment is None:
            assignment = e
        if v in {"(", "[", "{"}:
            stack.append((v, i))
        elif v in {")", "]", "}"}:
            if not stack or stack[-1][0] != {")": "(", "]": "[", "}": "{"}[v]:
                return []
            _, j = stack.pop()
            pairs[j] = i
    if stack or assignment is None:
        return []
    authorizations = {}
    if syntax is not None:
        if not syntax.get("parsed"):
            return []
        for node in syntax["nodes"]:
            kind = node["kind"]
            if (
                (".Tactic." in kind or kind.startswith("Aesop."))
                and node.get("in_value")
                and not node.get("in_signature")
            ):
                key = (node["start"] + command["start"], node["atom"])
                old = authorizations.get(key)
                score = lambda n: ("tacticSeq" in n["kind"], n["end"] - n["start"])
                if old is None or score(node) < score(old):
                    authorizations[key] = node

    def tactic_position(j):
        if syntax is not None:
            return (ts[j][1], ts[j][0]) in authorizations
        if j == 0:
            return False
        previous = ts[j - 1][0]
        if previous in {"by", ";", "<;>", "·", "all_goals", "any_goals", "try"}:
            return True
        gap = data[ts[j - 1][2] : ts[j][1]]
        # Multiline term applications, local variables named `simp`, etc. are
        # not tactic calls merely because their spelling matches a tactic.
        return b"\n" in gap and previous not in {
            "exact",
            "refine",
            "apply",
            "show",
            "from",
            ":=",
            "=>",
            "fun",
            ":",
            ",",
            "(",
            "[",
            "{",
            "$",
            "=",
        }

    result = []
    for i, (v, start, _) in enumerate(ts):
        if v != "[" or start < assignment or i not in pairs:
            continue
        j, only = i - 1, False
        if j >= 0 and ts[j][0] == "only":
            only, j = True, j - 1
        # A `(config := ...)` block between the tactic and its list.
        if j >= 0 and ts[j][0] == ")":
            opening = next((a for a, b in pairs.items() if b == j), None)
            if opening is None or [t[0] for t in ts[opening + 1 : opening + 3]] != [
                "config",
                ":=",
            ]:
                continue
            j = opening - 1
        if j < 0 or ts[j][0] not in TACTICS:
            continue
        if not tactic_position(j):
            continue
        # Never modify a quoted syntax template, even when it looks like a proof.
        if any(t[0] == "`" for t in ts[:i]):
            continue
        end_i, cuts, nesting = pairs[i], [i + 1], 0
        if (
            syntax is not None
            and ts[end_i][2]
            > authorizations[ts[j][1], ts[j][0]]["end"] + command["start"]
        ):
            continue
        for k in range(i + 1, end_i):
            z = ts[k][0]
            if z in {"(", "[", "{"}:
                nesting += 1
            elif z in {")", "]", "}"}:
                nesting -= 1
            elif z == "," and nesting == 0:
                cuts.append(k + 1)
        entries = []
        for n, a in enumerate(cuts):
            b = cuts[n + 1] - 1 if n + 1 < len(cuts) else end_i
            part = ts[a:b]
            if not part:
                continue
            name_part = part[1:] if part[0][0] in {"←", "-"} else part
            simple = len(name_part) == 1 and bool(NAME.fullmatch(name_part[0][0]))
            entries.append(
                dict(
                    start=part[0][1],
                    end=part[-1][2],
                    name=name_part[0][0] if simple else None,
                    name_start=name_part[0][1] if simple else None,
                    name_end=name_part[0][2] if simple else None,
                )
            )
        value = dict(
            start=start,
            end=ts[end_i][2],
            tactic=ts[j][0],
            only=only,
            entries=entries,
            command_id=command["id"],
            module=command["module"],
        )
        if syntax is not None:
            value["parser_node"] = authorizations[ts[j][1], ts[j][0]]
        result.append(value)
    for i, end_i in pairs.items():
        if (
            ts[i][0] != "("
            or ts[i][1] < assignment
            or i + 2 >= end_i
            or ts[i + 1][0] != "add"
        ):
            continue
        j = i - 1
        while j >= 0 and ts[j][0] == ")":
            opening = next((a for a, b in pairs.items() if b == j), None)
            if opening is None:
                break
            j = opening - 1
        if (
            j < 0
            or ts[j][0] != "aesop"
            or not tactic_position(j)
            or any(t[0] == "`" for t in ts[:i])
        ):
            continue
        value = dict(
            start=ts[i][1],
            end=ts[end_i][2],
            tactic="aesop",
            only=False,
            container="aesop-add",
            entries=[
                dict(
                    start=ts[i + 2][1],
                    end=ts[end_i - 1][2],
                    name=None,
                    name_start=None,
                    name_end=None,
                )
            ],
            command_id=command["id"],
            module=command["module"],
        )
        if syntax is not None:
            value["parser_node"] = authorizations[ts[j][1], ts[j][0]]
        result.append(value)
    # Nested recognized tactic lists inside another hint term need a tree edit.
    # Retain them until that grammar is supported; never emit overlapping edits.
    return [
        h
        for h in result
        if not any(
            h is not other
            and max(h["start"], other["start"]) < min(h["end"], other["end"])
            for other in result
        )
    ]


def fixed_point(eligible, edges, absent=()):
    """Greatest removable set: no edge from it to any surviving consumer.

    Cycles of exclusively deletable commands are removed together. An anchored
    consumer propagates retention backwards, regardless of whether its reference
    is in a hint. B is computed only after this A fixpoint has converged.
    """
    eligible, absent = set(eligible), set(absent)
    incoming, removable = defaultdict(set), set(eligible)
    for edge in edges:
        if edge["consumer"] not in absent:
            incoming[edge["consumer"]].add(edge["producer"])
    queue = deque(c for c in incoming if c not in removable)
    while queue:
        for producer in incoming[queue.popleft()]:
            if producer in removable:
                removable.remove(producer)
                queue.append(producer)
    classes = {c: "A" for c in removable}
    relevant = defaultdict(list)
    for edge in edges:
        if edge["consumer"] not in absent and edge["consumer"] not in removable:
            relevant[edge["producer"]].append(edge)
    for cid in eligible - removable:
        classes[cid] = (
            "B"
            if relevant[cid] and all(e.get("strippable") for e in relevant[cid])
            else "C"
        )
    return classes


def closed_removals(proposed, universe, edges, absent=()):
    """Restored A callers also restore their dependencies; no elaboration."""
    proposed, universe, absent = set(proposed), set(universe), set(absent)
    kept = universe - proposed
    dependencies = defaultdict(set)
    for e in edges:
        if e["consumer"] not in absent and e["producer"] in universe:
            dependencies[e["consumer"]].add(e["producer"])
    queue = deque(kept)
    while queue:
        for dependency in dependencies[queue.popleft()] - kept:
            kept.add(dependency)
            queue.append(dependency)
    return proposed - kept


def observed_module_groups(previous):
    """An unstable inventory group is unknown, never individual blame."""
    result = []
    for path in sorted((previous / "evidence").glob("trial-*.json")):
        row = json.loads(path.read_text())
        if (
            row.get("passed")
            or not row.get("build_passed")
            or row.get("phase") not in {"A", "ordinary"}
            or "compiled inventory differs" not in row.get("reason", "")
        ):
            continue
        diff = previous / "evidence" / f"inventory-diff-{row['number']:04d}.json"
        if not diff.exists():
            continue
        changes = json.loads(diff.read_text())
        deleted_modules = {e["module"] for e in row["edits"]}
        result.append(
            dict(
                modules=sorted(set(changes) & deleted_modules),
                failed_trial=str(path),
                failed_trial_sha256=sha(path),
                inventory_diff=str(diff),
                inventory_diff_sha256=sha(diff),
                reason="unresolved compiled-inventory module group; conservative retention, no individual necessity claim",
            )
        )
    return result


def observed_barriers(previous):
    """Extract single-change generated-realization failures, not batch blame.

    A failed batch by itself implicates nobody. A previous exact-inventory pass
    on precisely all-but-one edits supplies a contextual negative control.
    """
    trials = []
    for path in sorted((previous / "evidence").glob("trial-*.json")):
        row = json.loads(path.read_text())
        row["_path"] = path
        trials.append(row)

    def keyed(row):
        return {(e["module"], e["start"], e["end"]): e for e in row["edits"]}

    result = {}
    for row in trials:
        if row.get("passed") or "compiled inventory differs" not in row.get(
            "reason", ""
        ):
            continue
        diff = previous / "evidence" / f"inventory-diff-{row['number']:04d}.json"
        if not diff.is_file():
            continue
        changes = json.loads(diff.read_text())
        keys = [v[0] for d in changes.values() for values in d.values() for v in values]
        if not keys or any(k[-1] != "congr_simp" for k in keys):
            continue
        failed = keyed(row)
        controls = [
            p
            for p in trials
            if p["number"] < row["number"]
            and p.get("inventory_passed")
            and p.get("passed")
            and p["phase"] == row["phase"]
            and set(keyed(p)) < set(failed)
            and len(set(failed) - set(keyed(p))) == 1
        ]
        if not controls:
            continue
        control = max(controls, key=lambda p: p["number"])
        culprit = next(iter(set(failed) - set(keyed(control))))
        result[culprit] = dict(
            module=culprit[0],
            start=culprit[1],
            end=culprit[2],
            failed_trial=str(row["_path"]),
            failed_trial_sha256=sha(row["_path"]),
            passing_control=str(control["_path"]),
            passing_control_sha256=sha(control["_path"]),
            inventory_diff=str(diff),
            inventory_diff_sha256=sha(diff),
            affected_generated_keys=keys,
            reason="single added deletion changed surviving generated congr_simp realization; contextual evidence, not universal necessity",
        )
    return list(result.values())


SCOPE = re.compile(r"(?m)(?:^[ \t]*(?:@\[[^\]\n]*\][ \t]*)?(?:(?:public|private|noncomputable|meta)[ \t]+)*(namespace|section|mutual|end)"
                   r"|\b(open|export))\b(?=([^\n]*(?:\n[ \t]+[^\n]*)*))".encode())
NAMES = re.compile(IDENT + r"(?:\." + IDENT + r")*")


def masked(data):
    """Blank out comments and strings without moving any byte."""
    text = data.decode()
    clean = remove_lean_comments(text, mask_strings=True)
    return b"".join(new.encode() if new == old else b"\n" if old == "\n" else b" " * len(old.encode())
                    for old, new in zip(text, clean, strict=True))


def opened_namespaces(data):
    """Return the namespace parts open at an offset, and those the file exports to its importers."""
    starts, opened, exported, stack = [0], [frozenset()], set(), [set()]
    for match in SCOPE.finditer(masked(data)):
        rest = match[3].decode()
        if match[1]:
            # `namespace A.B` can be closed by `end A.B`, or by `end B` and `end A`.
            name = NAMES.match(rest.split("\n")[0].strip())
            parts = name[0].split(".") if name and match[1] != b"mutual" else [None]
            if match[1] == b"end":
                del stack[max(1, len(stack) - len(parts)):]
            else:
                stack += [{p} if match[1] == b"namespace" else set() for p in parts]
        else:
            parts = {p for name in NAMES.findall(rest) for p in name.split(".")}
            stack[-1] = stack[-1] | parts
            if match[2] == b"export":
                exported |= parts
        starts.append(match.start())
        opened.append(frozenset().union(*stack))
    return lambda offset: opened[bisect_right(starts, offset) - 1], exported


def typed_name(data, file_tokens, k):
    """Whether a type gives this name its namespace, as in `(f x).name` and `{ name := 0 }`.

    `let name := 0` and `(name := 0)` only name a variable. In `have : 0 < name := h`
    the name ends an expression.
    """
    previous, _, end = file_tokens[k - 1] if k else ("", 0, 0)
    if previous == ".":
        return True
    if k + 1 == len(file_tokens) or file_tokens[k + 1][0] != ":=":
        return False
    if previous in ("let", "have", "set", "mut", "letI", "haveI", "("):
        return False
    return previous in ("{", ",", ";", "with", "where", "rec", "") or b"\n" in data[end:file_tokens[k][1]]


def graph(
    mapping,
    sources,
    paths,
    root,
    fixed=(),
    runner=None,
    lexical_backstop=True,
    barriers=(),
    imports=None,
    syntax=None,
    generation_guard=False,
    inventory_groups=(),
    detailed_positions=False,
):
    commands = {c["id"]: c for c in mapping["commands"]}
    mapped_local_owners = {
        (r["module"], r["name"]): r["command_id"] for r in mapping["records"]
        if r.get("canonical_module", r["module"]) == r["module"]
    }
    # The original eligible set is retained even when a previous PR removed some.
    proposals = {(e["module"], e["start"], e["end"]) for e in mapping["edits"]}
    eligible = {
        c["id"]
        for c in commands.values()
        if any((a, c["start"], c["end"]) in proposals for a in c["aliases"])
    }
    absent = {
        c["id"]
        for c in commands.values()
        if any(
            e.module in c["aliases"] and e.start <= c["start"] and c["end"] <= e.end
            for e in fixed
        )
    }
    by_module, names, short, suffixes = (
        defaultdict(list),
        defaultdict(set),
        defaultdict(set),
        defaultdict(set),
    )
    for c in commands.values():
        for module in c["aliases"]:
            by_module[module].append(c)
    for r in mapping["records"]:
        if r["command_id"] in eligible:
            names[r["name"]].add(r["command_id"])
            parent, _, last = r["name"].rpartition(".")
            short[last].add((r["command_id"], parent.rpartition(".")[2]))
            parts = r["name"].split(".")
            for i in range(len(parts)):
                suffixes[".".join(parts[i:])].add(r["command_id"])
    lists, edges, evidence, unknown = {}, [], {}, []
    scopes = {m: opened_namespaces(d) for m, d in sources.items()} if lexical_backstop else {}
    exported = set().union(*(e for _, e in scopes.values()))
    for module, data in sources.items():
        if runner:
            runner.check(root)
        visible, pending = {module}, [module]
        while pending and imports is not None:
            for dependency in imports.get(pending.pop(), ()):
                if dependency not in visible:
                    visible.add(dependency)
                    pending.append(dependency)
        cs = sorted(by_module[module], key=lambda c: c["start"])
        starts = [c["start"] for c in cs]

        def consumer_at(start, end):
            j = bisect_right(starts, start) - 1
            return cs[j]["id"] if j >= 0 and end <= cs[j]["end"] else None

        module_lists = []
        for c in cs:
            if c["id"] not in lists:
                lists[c["id"]] = hint_lists(
                    data,
                    c,
                    None if syntax is None else syntax.get(c["id"], {"parsed": False}),
                )
            module_lists.extend(lists[c["id"]])
        direct_hint = {}
        hint_entries = []
        for n, h in enumerate(module_lists):
            h["id"] = f"{module}:{h['start']}:{h['end']}"
            for k, entry in enumerate(h["entries"]):
                hint_entries.append(
                    (entry["start"], entry["end"], h["id"], k, h["tactic"])
                )
                if entry["name"]:
                    direct_hint[entry["name_start"], entry["name_end"]] = (
                        h["id"],
                        k,
                        h["tactic"],
                    )
        hint_entries.sort()
        entry_starts = [e[0] for e in hint_entries]

        def hint_at(start, end):
            direct = direct_hint.get((start, end))
            if direct:
                return direct
            j = bisect_right(entry_starts, start) - 1
            if j >= 0 and end <= hint_entries[j][1]:
                return hint_entries[j][2:]
            return None

        artifact = mapping["ilean_evidence"].get(module, {})
        path = root / ".lake/build/lib/lean" / (module.replace(".", "/") + ".ilean")
        positions, covered, resolved_ranges = Positions(data), set(), set()
        if "sha256" not in artifact or sha(path) != artifact["sha256"]:
            unknown.append(
                dict(module=module, reason="missing or changed compiled references")
            )
            # Missing metadata cannot prove absence of a reference.
            edges.extend(
                dict(
                    producer=c,
                    consumer=None,
                    module=module,
                    kind="unknown metadata",
                    strippable=False,
                )
                for c in eligible
            )
            continue
        ilean = read_ilean(path,module)
        evidence[module] = dict(path=str(path), sha256=artifact["sha256"])
        # Declaration-name selectors bind a name; they do not use a homonym
        # owned by another command. In particular, unrelated `where go`
        # binders must not retain every private `.go` helper in the file.
        # Only selectors of locally mapped anchors are exempt. Unresolved
        # occurrences in bodies, macros, hints and namespace commands remain
        # protected by the lexical backstop below.
        for command in cs:
            for name in command["anchors"]:
                loc = ilean.get("decls", {}).get(name)
                if isinstance(loc, list) and len(loc) == 8:
                    try:
                        a, b = positions.byte(*loc[4:6]), positions.byte(*loc[6:8])
                        if command["start"] <= a < b <= command["end"]:
                            resolved_ranges.add(tuple(loc[4:8]))
                    except (ValueError, TypeError):
                        pass  # Invalid metadata never authorizes an exemption.
        for encoded, reference in ilean.get("references", {}).items():
            try:
                ident = json.loads(encoded).get("c")
                if not ident:
                    continue
                definition = reference.get("definition")
                if ident.get("m") == module and definition and len(definition) >= 4:
                    # A proof-local `let rec go` may have no declaration range
                    # of its own, while its .ilean reference entry still binds
                    # the compiled helper's definition selector. Authenticate
                    # that selector against the helper's mapped source owner.
                    a = positions.byte(*definition[:2])
                    b = positions.byte(*definition[2:4])
                    owner = consumer_at(a, b)
                    if (owner is not None and
                            data[a:b].decode() == ident["n"].rsplit(".", 1)[-1] and
                            (mapped_local_owners.get((module, ident["n"])) == owner or
                             ((module, ident["n"]) in mapped_local_owners and
                              len(definition) > 4 and
                              definition[4] in commands[owner]["anchors"]))):
                        resolved_ranges.add(tuple(definition[:4]))
                # A spelling bound to a different compiled constant is not an
                # unresolved reference to every homonym in the whole package.
                for loc in reference.get("usages", []):
                    resolved_ranges.add(tuple(loc[:4]))
                producers = names.get(ident["n"], ())
                if not producers:
                    continue
                for loc in reference.get("usages", []):
                    start, end = positions.byte(*loc[:2]), positions.byte(*loc[2:4])
                    cid = consumer_at(start, end)
                    hint = hint_at(start, end)
                    kind = (
                        "hint:" + hint[2]
                        if hint
                        else "term_or_other"
                        if cid is not None
                        else "attribute_or_other"
                    )
                    for producer in producers:
                        edges.append(
                            dict(
                                producer=producer,
                                consumer=cid,
                                module=module,
                                path=str(paths[module].relative_to(root)),
                                start=start,
                                end=end,
                                line=loc[0] + 1,
                                column_utf16=loc[1],
                                spelling=data[start:end].decode(),
                                name=ident["n"],
                                defining_module=ident["m"],
                                kind=kind,
                                strippable=bool(hint) and len(producers) == 1,
                                hint_id=hint[0] if hint else None,
                                entry=hint[1] if hint else None,
                                evidence="ilean",
                            )
                        )
                        covered.add((producer, start, end))
            except (ValueError, KeyError, TypeError, IndexError) as exc:
                unknown.append(dict(module=module, reason=str(exc)))
                edges.extend(
                    dict(
                        producer=c,
                        consumer=None,
                        module=module,
                        kind="invalid references",
                        strippable=False,
                    )
                    for c in eligible
                )
        if lexical_backstop:
            # .ilean is elaboration reference data, not a lossless syntax tree.
            # Unrecorded spelling in a macro/hint must never masquerade as A.
            file_tokens = tokens(data)
            opened_at = scopes[module][0]
            for k, (value, start, end) in enumerate(file_tokens):
                if "." in value:
                    producers = suffixes.get(value, ())
                elif value in short:
                    # A bare name means `Foo.name` only where Foo is open. Keep
                    # every match that takes its namespace from a type.
                    loose = typed_name(data, file_tokens, k)
                    owner = commands.get(consumer_at(start, end), {})
                    inside = opened_at(start) | exported | {p for a in owner.get("anchors", ()) for p in a.split(".")}
                    producers = {cid for cid, parent in short[value]
                                 if loose or not parent or parent in inside}
                else:
                    continue
                if imports is not None:
                    producers = [
                        p for p in producers if set(commands[p]["aliases"]) & visible
                    ]
                if not producers:
                    continue

                def coordinate(offset):
                    line = bisect_right(positions.starts, offset) - 1
                    return line, len(
                        data[positions.starts[line] : offset]
                        .decode()
                        .encode("utf-16-le")
                    ) // 2

                if (*coordinate(start), *coordinate(end)) in resolved_ranges:
                    continue
                cid = consumer_at(start, end)
                if cid is None and k and file_tokens[k - 1][0] in ("namespace", "end", "section"):
                    continue  # The line makes this namespace itself. It doesn't need a type with that name.
                parsed = (syntax or {}).get(cid, {})
                if parsed.get('parsed') and any(
                        b.get('kind') == 'Lean.Parser.Term.letId' and
                        b.get('name') == value and
                        commands[cid]['start'] + b['start'] == start and
                        commands[cid]['start'] + b['end'] == end
                        for b in parsed.get('bindings', ())):
                    continue  # This token introduces a local binder, not a use.
                for producer in producers:
                    if (producer, start, end) in covered or cid == producer:
                        continue
                    hint = hint_at(start, end)
                    # Lexical homonyms are ambiguous: retain unless .ilean bound
                    # the exact same producer above. No guessed name resolution.
                    edges.append(
                        dict(
                            producer=producer,
                            consumer=cid,
                            module=module,
                            path=str(paths[module].relative_to(root)),
                            start=start,
                            end=end,
                            line=data.count(b"\n", 0, start) + 1,
                            spelling=value,
                            kind="unresolved_lexical_reference",
                            strippable=False,
                            hint_id=hint[0] if hint else None,
                            evidence="lexical safety backstop",
                        )
                    )
    for barrier in barriers:
        # A previously observed exact-inventory failure is an implicit compiled
        # environment consumer, even when .ilean has no term reference. Keep it
        # as C (other) rather than knowingly repeating a false A proposal.
        for c in commands.values():
            if c["id"] in eligible and (c["module"], c["start"], c["end"]) == (
                barrier["module"],
                barrier["start"],
                barrier["end"],
            ):
                edges.append(
                    dict(
                        producer=c["id"],
                        consumer=None,
                        module=c["module"],
                        path=c["path"],
                        start=c["start"],
                        end=c["end"],
                        line=sources[c["module"]].count(b"\n", 0, c["start"]) + 1,
                        kind="other:observed_generated_realization",
                        strippable=False,
                        evidence=barrier,
                    )
                )
    if generation_guard:
        from .generation import potential_realizers

        edges.extend(potential_realizers(mapping, root, eligible, absent, runner))
    for group in inventory_groups:
        for c in commands.values():
            if (
                c["id"] in eligible
                and c["id"] not in absent
                and set(c["aliases"]) & set(group["modules"])
            ):
                edges.append(
                    dict(
                        producer=c["id"],
                        consumer=None,
                        module=c["module"],
                        kind="other:unresolved_generated_inventory_group",
                        strippable=False,
                        evidence=group,
                    )
                )
    role_counts = {}
    if detailed_positions:
        from .reference_roles import annotate_roles

        role_counts = annotate_roles(
            edges, commands, [h for ls in lists.values() for h in ls], syntax
        )
    classes = fixed_point(eligible, edges, absent)
    rows, summaries, relevant_by_producer = [], {}, defaultdict(list)
    for i, edge in enumerate(edges):
        if edge["consumer"] not in absent and classes.get(edge["consumer"]) != "A":
            relevant_by_producer[edge["producer"]].append(i)
    for cid in sorted(eligible):
        c = commands[cid]
        values = metrics(sources[c["module"]][c["start"] : c["end"]])
        relevant = relevant_by_producer[cid]
        rows.append(
            dict(
                command_id=cid,
                module=c["module"],
                path=c["path"],
                start=c["start"],
                end=c["end"],
                names=c["anchors"],
                classification=classes[cid],
                already_removed=cid in absent,
                lines=values["lines"],
                leanlean_tokens=values["leanlean_tokens"],
                compiled_records=len(c["records"]),
                surviving_references=relevant,
            )
        )
    for cl in "ABC":
        rs = [r for r in rows if r["classification"] == cl]
        live = [r for r in rs if not r["already_removed"]]
        summaries[cl] = dict(
            commands=len(rs),
            live_commands=len(live),
            already_removed=len(rs) - len(live),
            lines=sum(r["lines"] for r in rs),
            leanlean_tokens=sum(r["leanlean_tokens"] for r in rs),
            live_lines=sum(r["lines"] for r in live),
            live_leanlean_tokens=sum(r["leanlean_tokens"] for r in live),
            examples=rs[:10],
        )
    return dict(
        schema=1,
        source_commands=[
            {
                k: c[k]
                for k in (
                    "id",
                    "module",
                    "path",
                    "start",
                    "end",
                    "anchors",
                    "kind",
                    "bucket",
                )
            }
            for c in commands.values()
        ],
        classes=summaries,
        commands=rows,
        references=edges,
        hints=[h for ls in lists.values() for h in ls],
        ilean_evidence=evidence,
        metadata_errors=unknown,
        lexical_backstop=lexical_backstop,
        compiled_environment_barriers=list(barriers),
        generation_guard=generation_guard,
        inventory_groups=list(inventory_groups),
        detailed_positions=detailed_positions,
        reference_role_counts=role_counts,
        reference_kinds=dict(Counter(e["kind"] for e in edges)),
        note="A uses greatest fixpoint. B contains only safely strippable recognized hint entries. "
        "Unrecognized hint grammars, ambiguous spellings and missing metadata stay C.",
    )


def transform(data, module, deletions, selected_ids, graph_data):
    """Apply atomic declaration/hint edits, retaining immutable byte coordinates."""
    selected_ids = set(selected_ids)
    gone = [e for e in deletions if e.module == module]
    if "_transform_by_module" not in graph_data:
        references, hints = defaultdict(list), defaultdict(list)
        for edge in graph_data["references"]:
            if edge.get("strippable"):
                references[edge["module"]].append(edge)
        for h in graph_data["hints"]:
            hints[h["module"]].append(h)
        graph_data["_transform_by_module"] = (references, hints)
    reference_index, hint_index = graph_data["_transform_by_module"]
    by_hint = defaultdict(set)
    for edge in reference_index[module]:
        if (
            edge["producer"] in selected_ids
            and edge.get("strippable")
            and edge["module"] == module
        ):
            # A reference inside another removed declaration needs no hint edit.
            if not any(e.start <= edge["start"] < e.end for e in gone):
                by_hint[edge["hint_id"]].add(edge["entry"])
    replacements, provenance = [], []
    for h in hint_index[module]:
        if h["module"] != module or h["id"] not in by_hint:
            continue
        kept = [
            data[e["start"] : e["end"]]
            for n, e in enumerate(h["entries"])
            if n not in by_hint[h["id"]]
        ]
        new = (
            (data[h["start"] : h["end"]] if kept else b"")
            if h.get("container") == "aesop-add"
            else (
                b"[" + b", ".join(kept) + b"]"
                if kept or h["only"] or h["tactic"] in REQUIRED_LIST
                else b""
            )
        )
        old = data[h["start"] : h["end"]]
        replacements.append((h["start"], h["end"], new))
        provenance.append(
            dict(
                module=module,
                line=data.count(b"\n", 0, h["start"]) + 1,
                command_id=h["command_id"],
                start=h["start"],
                end=h["end"],
                tactic=h["tactic"],
                before=old.decode(),
                after=new.decode(),
                stripped_entries=[
                    data[e["start"] : e["end"]].decode()
                    for n, e in enumerate(h["entries"])
                    if n in by_hint[h["id"]]
                ],
                source_sha256=hashlib.sha256(data).hexdigest(),
            )
        )
        if "parser_node" in h:
            provenance[-1]["parser_node"] = h["parser_node"]
    from .core import deletion_ranges
    replacements += [(a, b, b"") for a, b in deletion_ranges(data, gone)]
    tail = len(data)
    for start, end, new in sorted(replacements, reverse=True):
        if not 0 <= start < end <= tail:
            raise ValueError("overlapping declaration/hint edits")
        data = data[:start] + new + data[end:]
        tail = start
    return data, provenance


def replay_hint_plan(data, module, deletions, hints):
    """Validate a retained hint plan again before trusting its source manifest."""
    replacements = []
    for h in hints:
        if h["module"] != module:
            continue
        command = dict(
            id=h["command_id"],
            module=module,
            start=h["command_start"],
            end=h["command_end"],
        )
        syntax = (
            dict(parsed=True, nodes=[h["parser_node"]]) if "parser_node" in h else None
        )
        matches = [
            v
            for v in hint_lists(data, command, syntax)
            if (v["start"], v["end"]) == (h["start"], h["end"])
        ]
        if len(matches) != 1 or data[h["start"] : h["end"]].decode() != h["before"]:
            raise ValueError("retained edit is not an exact recognized proof hint list")
        original = matches[0]
        counts = Counter(h["stripped_entries"])
        kept = []
        for e in original["entries"]:
            text = data[e["start"] : e["end"]].decode()
            if counts[text]:
                counts[text] -= 1
            else:
                kept.append(text)
        if any(counts.values()):
            raise ValueError("retained stripped hint is absent")
        expected = (
            (h["before"] if kept else "")
            if original.get("container") == "aesop-add"
            else (
                "[" + ", ".join(kept) + "]"
                if kept or original["only"] or original["tactic"] in REQUIRED_LIST
                else ""
            )
        )
        if expected != h["after"]:
            raise ValueError("retained edit changes more than hint entries")
        replacements.append((h["start"], h["end"], expected.encode()))
    from .core import deletion_ranges
    replacements += [(a, b, b"") for a, b in deletion_ranges(data, (e for e in deletions if e.module == module))]
    tail = len(data)
    for start, end, new in sorted(replacements, reverse=True):
        if not 0 <= start < end <= tail:
            raise ValueError("overlapping retained hint/declaration plan")
        data = data[:start] + new + data[end:]
        tail = start
    return data


def write_graph(out, value):
    path = out / "references.json.gz"
    with gzip.open(path, "wt") as stream:
        json.dump(value, stream, sort_keys=True)
    atomic(
        out / "summary.json",
        {
            k: v
            for k, v in value.items()
            if k
            not in {
                "references",
                "hints",
                "commands",
                "ilean_evidence",
                "source_commands",
            }
        },
    )
    atomic(
        out / "reference-hash.json", dict(sha256=sha(path), bytes=path.stat().st_size)
    )

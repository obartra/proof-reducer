"""Read compiled inventories and .ilean ranges; never elaborate source.

This is a proposal mapper, not a validity check. Unknown syntax, ambiguous
ranges and missing families are retained. Every accepted edit still needs the
ordinary exact compiled-inventory and kernel gates.
"""

from bisect import bisect_right
from collections import Counter, defaultdict
from dataclasses import asdict
import gzip
import hashlib
import json
from pathlib import Path
import random
import re

from .ilean import read as read_ilean

from .core import Edit, metrics, overlay
from .leanlean_tokens import remove_lean_comments
from .runtime import atomic, sha


BUCKETS = ("deletable", "generated_helper_of_in_cone_command", "instance",
           "syntax_attribute_scoped_initialize", "unmapped")
PLAIN = {"theorem", "lemma", "def", "abbrev", "opaque", "inductive", "structure", "class"}
HEAD = re.compile(r"^\s*(?:(?:private|protected|noncomputable|unsafe|partial|public)\s+)*"
                  r"(theorem|lemma|def|abbrev|opaque|inductive|structure|class|instance)\b")
WRAPPER_HEAD = re.compile(r"^[ \t]*(?:set_option|open|attribute|include|omit|variable|local|scoped|seal)\b")


def wrapper_offset(masked):
    """Find one trailing wrapper in a linear line scan, with no backtracking."""
    lines = masked.splitlines(keepends=True)
    last = len(lines) - 1
    while last >= 0 and not lines[last].strip():
        last -= 1
    if last < 0 or not re.search(r"\bin\s*\Z", lines[last]):
        return None
    for i in range(last, -1, -1):
        line = lines[i]
        if WRAPPER_HEAD.match(line):
            return sum(len(s) for s in lines[:i])
        if line.strip() and not line[0].isspace():
            return None
    return None


class Positions:
    """LSP line/UTF-16 positions to UTF-8 byte offsets, rejecting half-surrogates."""
    def __init__(self, data):
        self.lines = data.decode("utf-8").splitlines(keepends=True)
        self.lines.append("")
        self.starts = [0]
        for line in self.lines[:-1]:
            self.starts.append(self.starts[-1] + len(line.encode("utf-8")))

    def byte(self, line, column):
        if not 0 <= line < len(self.lines) or column < 0:
            raise ValueError("invalid LSP line/column")
        units, offset = 0, self.starts[line]
        for ch in self.lines[line]:
            if units == column:
                return offset
            units += 2 if ord(ch) > 0xffff else 1
            offset += len(ch.encode("utf-8"))
            if units > column:
                raise ValueError("LSP column splits UTF-16 surrogate pair")
        if units != column:
            raise ValueError("LSP column past line end")
        return offset


def private_selectors(data, ilean, local_names, positions, ranges):
    """Propose gaps only. A name selector alone never authorizes deletion."""
    candidates = []
    module = ilean['module']
    for encoded, ref in ilean.get('references', {}).items():
        try:
            ident = json.loads(encoded).get('c') or {}
            name = ident.get('n', '')
            loc = ref.get('definition')
            if (ident.get('m') != module or name not in local_names or
                    not name.startswith('_private.' + module + '.') or
                    name in ilean['decls'] or not loc or len(loc) != 4):
                continue
            a, b = positions.byte(*loc[:2]), positions.byte(*loc[2:])
            start = positions.starts[loc[0]]
            if (not re.fullmatch(rb'private[ \t]+(?:theorem|lemma)[ \t]+', data[start:a]) or
                    data[a:b].decode() != name.rsplit('.', 1)[-1] or
                    any(lo < b and start < hi for lo, hi, *_ in ranges)):
                continue
            candidates.append((start, name, a, b))
        except (TypeError, ValueError, IndexError, AttributeError):
            continue
    boundaries = sorted({r[0] for r in ranges + candidates} | {len(data)})
    for start, name, a, b in candidates:
        if sum(c[0] == start for c in candidates) != 1:
            continue
        # A missing range cannot tell us whether an attribute belongs to
        # this command. Never detach an attribute or a documentation comment.
        previous = max((hi for _, hi, *_ in ranges if hi <= start), default=0)
        gap = re.sub(rb'(?m)^[ \t]*@\[[^\]\n]*\][ \t]+(?:public[ \t]+)?section[ \t]*$',
                     b'', data[previous:start])
        if b"@[" in gap or b"/--" in gap:
            continue
        end = boundaries[bisect_right(boundaries, start)]
        # Stop before a namespace delimiter. Lean must parse the exact gap.
        raw = re.split(rb'(?m)^end\b', data[start:end], maxsplit=1)[0].rstrip()
        # Leave every trailing wrapper with the following declaration.
        while raw:
            text = raw.decode()
            offset = wrapper_offset(remove_lean_comments(text, mask_strings=True))
            if offset is None:
                break
            raw = text[:offset].rstrip().encode()
        if start + len(raw) > b:
            yield start, start + len(raw), name, a


def module_ranges(data, ilean, *, private_names=None):
    positions = Positions(data)
    ranges, invalid = [], {}
    for name, loc in ilean.get("decls", {}).items():
        try:
            if len(loc) != 8:
                raise ValueError("expected eight LSP coordinates")
            start, end = positions.byte(*loc[:2]), positions.byte(*loc[2:4])
            sel = positions.byte(*loc[4:6])
            if not 0 <= start <= sel < end <= len(data):
                raise ValueError("invalid declaration extent")
            ranges.append((start, end, name, sel))
        except (ValueError, TypeError) as exc:
            invalid[name] = str(exc)
    inferred = {}
    if private_names:
        inferred = {r[2]: r for r in private_selectors(data, ilean, private_names, positions, ranges)}
        ranges.extend(inferred.values())
    # Nested where/structure declarations belong to the enclosing command.
    # Intersecting extents are merged, never independently cut.
    groups = []
    for start, end, name, sel in sorted(ranges):
        if groups and start < groups[-1]["end"]:
            groups[-1]["end"] = max(end, groups[-1]["end"])
            groups[-1]["anchors"].append(name)
        else:
            groups.append(dict(start=start, end=end, anchors=[name],
                               declaration_start=start, selection_start=sel))
    # DeclarationRanges omit command wrappers such as `open X in` and
    # `set_option ... in`. Include those prefixes and conservatively retain the
    # resulting wrapper, rather than leaving a dangling `in` after deletion.
    previous_end = 0
    for group in groups:
        while True:
            gap = data[previous_end:group["start"]].decode()
            masked = remove_lean_comments(gap, mask_strings=True)
            wrapper = wrapper_offset(masked)
            if wrapper is None:
                break
            start = previous_end + len(gap[:wrapper].encode())
            if start >= group["start"]:
                break
            group["start"] = start
        previous_end = group["end"]
    for group in groups:
        if any(n in inferred for n in group['anchors']):
            group['private_selector'] = True
    lookup = {name: i for i, group in enumerate(groups) for name in group["anchors"]}
    return groups, lookup, invalid, positions


def longest_ancestor(name, lookup):
    # Exact names first. Prefix fallback is a proposal only and is independently
    # compared with cached elaborated inventories and the post-build index.
    while name:
        if name in lookup:
            return lookup[name]
        name = name.rsplit(".", 1)[0] if "." in name else ""
    return None


def reference_owned_anchors(ilean, lookup, commands, module, source, local_names, positions):
    """Authenticate source-local helpers omitted from .ilean declaration ranges.

    A definition selector must name a compiled constant in this canonical
    module, lie inside an already mapped command, and explicitly identify its
    enclosing declaration. This adds an exact source anchor and planned key;
    it never exempts a record from the inventory gate.
    """
    pending=[];mapped=[]
    for encoded,row in ilean.get('references',{}).items():
        try:
            ident=json.loads(encoded).get('c');loc=row.get('definition')
            if (ident and ident.get('m')==module and ident.get('n') in local_names and
                    ident['n'] not in lookup and loc and len(loc)>4):
                pending.append((ident['n'],loc))
        except (ValueError,TypeError,KeyError):continue
    while pending:
        remaining=[];changed=False
        for name,loc in pending:
            parent=lookup.get(loc[4])
            if parent is None:remaining.append((name,loc));continue
            command=commands[parent]
            try:a,b=positions.byte(*loc[:2]),positions.byte(*loc[2:4])
            except (ValueError,TypeError):continue
            if (not command['start']<=a<b<=command['end'] or
                    source[a:b].decode()!=name.rsplit('.',1)[-1]):continue
            lookup[name]=parent
            if name not in command['anchors']:command['anchors'].append(name)
            mapped.append(dict(module=module,name=name,command_id=parent,
                enclosing_declaration=loc[4],definition=list(loc[:4]),
                evidence='compiled canonical owner and .ilean local definition selector'))
            changed=True
        if not changed:break
        pending=remaining
    return mapped


def classify(index, cone, sources, paths, root, fixed=(), runner=None, *, reference_definitions=False, private_selectors_enabled=False):
    live = {tuple(k) for k in cone}
    fixed_keys = {k for e in fixed for k in e.keys}
    fixed_records = {(r["module"], tuple(d["key"])) for r in index for d in r["declarations"]
                     if tuple(d["key"]) in fixed_keys}
    commands, lookups, info, refs = {}, {}, {}, []
    reference_anchors=[]
    physical = {}
    for row in index:
        module = row["module"]
        if runner:
            runner.check(root)
        artifact = root / ".lake/build/lib/lean" / Path(*module.split(".")).with_suffix(".ilean")
        if not artifact.is_file() or artifact.is_symlink():
            info[module] = {"error": "missing regular .ilean artifact"}
            lookups[module] = {}
            continue
        ilean = read_ilean(artifact)
        if ilean.get("version") != 5 or ilean.get("module") != module:
            info[module] = {"error": "unsupported .ilean version or module identity"}
            lookups[module] = {}
            continue
        # ModuleData includes implicit Init parts (sometimes twice), while
        # .ilean records explicit imports only. Preserve all other order/names.
        if [x[0] for x in ilean["directImports"] if x[0] != "Init"] != [
                name for name in row["imports"] if name != "Init"]:
            info[module] = {"error": ".ilean and retained compiled imports disagree"}
            lookups[module] = {}
            continue
        # .ilean can carry parent declaration ranges copied from an imported
        # definition when its equations are realized locally. Those coordinates
        # describe a different file. Anchor only constants actually defined in
        # this compiled module, then resolve imported helpers via global owners.
        local_names = {d["name"] for d in row["declarations"]
                       if d.get("canonical_module", module) == module}
        local_ilean = {**ilean, "decls": {name: loc for name, loc in ilean.get("decls", {}).items()
                                          if name in local_names}}
        groups, lookup, invalid, positions = module_ranges(sources[module], local_ilean,
            private_names=local_names if private_selectors_enabled else None)
        by_local = {}
        for i, group in enumerate(groups):
            key = (str(paths[module].relative_to(root)), group["start"], group["end"])
            cid = physical.get(key)
            if cid is None:
                cid = len(commands)
                physical[key] = cid
                raw = sources[module][group["start"]:group["end"]].decode()
                text = remove_lean_comments(raw, mask_strings=True)
                match = HEAD.match(text)
                kind = match.group(1) if match else "unknown"
                commands[cid] = {**group, "id": cid, "module": module, "path": key[0],
                    "kind": kind, "records": [], "cone_keys": [], "aliases": [module],
                    "attribute_or_wrapper": "@[" in text or bool(re.match(r"\s*(local|scoped)\b", text)),
                    "deriving": bool(re.search(r"\bderiving\b", text)),
                    "source_sha256": hashlib.sha256(sources[module]).hexdigest()}
            elif module not in commands[cid]["aliases"]:
                commands[cid]["aliases"].append(module)
            by_local[i] = cid
        lookups[module] = {name: by_local[i] for name, i in lookup.items()}
        if reference_definitions:
            reference_anchors.extend(reference_owned_anchors(ilean,lookups[module],commands,
                module,sources[module],local_names,positions))
        starts = [g["start"] for g in groups]
        # A reference outside all declaration extents may be an attribute,
        # export or environment registration. Retain its source family.
        for encoded, locations in ilean.get("references", {}).items():
            try:
                ident = json.loads(encoded).get("c")
                if not ident:
                    continue
                outside = []
                for loc in locations.get("usages", []):
                    pos = positions.byte(*loc[:2])
                    j = bisect_right(starts, pos) - 1
                    if j < 0 or pos >= groups[j]["end"]:
                        outside.append((module, pos))
                if outside:
                    refs.append((ident["m"], ident["n"], outside))
            except (ValueError, TypeError, KeyError):
                # Corrupt reference metadata makes the entire module ineligible.
                invalid["<reference>"] = "invalid reference metadata"
        info[module] = {"path": str(artifact), "sha256": sha(artifact), "wire_version": ilean["wire_version"],
                        "invalid_ranges": invalid, "mapped_anchors": len(lookup)}
        if invalid:
            for cid in by_local.values():
                commands[cid]["invalid_metadata"] = True
    global_lookup = defaultdict(set)
    for lookup in lookups.values():
        for name, cid in lookup.items():
            global_lookup[name].add(cid)
    def locate(module, name):
        cid = longest_ancestor(name, lookups.get(module, {}))
        if cid is not None:
            return cid
        # Lean stores some helpers under its private prefix even for a public
        # declaration, as in `_private.M.0.foo.match_1.eq_2` for `foo`.
        prefix = f"_private.{module}.0."
        if name.startswith(prefix):
            from .generated_inventory import FAMILY
            parts = name[len(prefix):].split(".")
            helper = next((i for i, part in enumerate(parts) if i and FAMILY.fullmatch(part)), None)
            return locate(module, ".".join(parts[:helper])) if helper else None
        # Imported equation/simp theorems can be realized and recorded in a
        # different module. Resolve only a unique longest source ancestor in
        # the entire root closure; ambiguity stays unmapped.
        while name:
            if name in global_lookup:
                ids = global_lookup[name]
                return next(iter(ids)) if len(ids) == 1 else None
            name = name.rsplit(".", 1)[0] if "." in name else ""
        return None
    for module, name, outside in refs:
        cid = locate(module, name)
        if cid is not None:
            commands[cid]["attribute_reference"] = True
            commands[cid].setdefault("outside_uses", []).extend(outside)
    records = []
    for row in index:
        module = row["module"]
        for decl in row["declarations"]:
            key = tuple(decl["key"])
            owner = decl.get("canonical_module", module)
            # Canonical owner resolves repeated generated theorem copies. Do
            # not invent a local source for a foreign cached realization.
            cid = locate(owner, decl["name"])
            record = {"module": module, "key": decl["key"], "name": decl["name"],
                      "canonical_module": owner, "command_id": cid,
                      "in_cone": key in live, "already_removed": (module, key) in fixed_records}
            records.append(record)
            if cid is not None:
                commands[cid]["records"].append(len(records) - 1)
                if key in live:
                    commands[cid]["cone_keys"].append(decl["key"])
    for cmd in commands.values():
        members = [records[i] for i in cmd["records"]]
        if cmd["cone_keys"]:
            bucket, reason = "generated_helper_of_in_cone_command", "source command owns a cone constant"
        elif cmd.get("invalid_metadata"):
            bucket, reason = "unmapped", "invalid range/reference metadata in module"
        elif cmd.get("private_selector") or cmd["attribute_or_wrapper"] or cmd.get("attribute_reference"):
            bucket, reason = "syntax_attribute_scoped_initialize", "decorated/wrapped or referenced outside declaration ranges"
        elif cmd["deriving"]:
            bucket, reason = "instance", "command includes deriving-generated instances; retained as a whole"
        elif cmd["kind"] == "instance":
            bucket, reason = "instance", "instance command; optional separate final pass"
        elif cmd["kind"] not in PLAIN:
            bucket, reason = "syntax_attribute_scoped_initialize", "non-ordinary or unrecognized source-command head"
        else:
            bucket, reason = "deletable", "all mapped compiled constants of this ordinary command are outside cone"
        # Partial prior cuts cannot be reinterpreted as a new whole command.
        if any(r["already_removed"] for r in members) and not all(r["already_removed"] for r in members):
            bucket, reason = "unmapped", "partially removed family in prior published edit"
        cmd.update(bucket=bucket, reason=reason)
        for r in members:
            if not r["in_cone"]:
                r.update(bucket=bucket, reason=reason)
    for r in records:
        if not r["in_cone"] and r["command_id"] is None:
            r.update(bucket="unmapped", reason="no unique .ilean ancestor in canonical root-package owner")
    edits, instance_edits = [], []
    for cmd in commands.values():
        members = [records[i] for i in cmd["records"]]
        if not members or all(r["already_removed"] for r in members):
            continue
        if cmd["bucket"] not in {"deletable", "instance"}:
            continue
        # Source aliases receive identical spans; source bytes are checked by
        # the caller and physical metrics count the file only once.
        selected = edits if cmd["bucket"] == "deletable" else instance_edits
        for alias in cmd["aliases"]:
            keys = tuple(sorted({tuple(r["key"]) for r in members}, key=repr))
            if keys:
                selected.append(Edit(alias, cmd["start"], cmd["end"], keys))
    outside = [r for r in records if not r["in_cone"]]
    current = [r for r in outside if not r["already_removed"]]
    buckets = {b: {"records": sum(r["bucket"] == b for r in current),
                    "examples": [r for r in current if r["bucket"] == b][:10],
                    "reasons": dict(Counter(r["reason"] for r in current if r["bucket"] == b))}
               for b in BUCKETS}
    def totals(active):
        by_path = {}
        for module in sources:
            by_path.setdefault(str(paths[module]), (module, []))
        for e in active:
            by_path[str(paths[e.module])][1].append(e)
        result = Counter()
        for module, es in by_path.values():
            # Repeated aliases have the same source span. Apply each only once.
            unique = {(e.start, e.end): e for e in es}
            result.update(metrics(overlay(sources[module], list(unique.values()))))
        return dict(result)
    before, previous, after = totals([]), totals(fixed), totals([*fixed, *edits])
    before["declarations"] = len(records)
    previous["declarations"] = len(records) - len(fixed_records)
    removed_keys = {k for e in edits for k in e.keys}
    after["declarations"] = previous["declarations"] - sum(tuple(r["key"]) in removed_keys for r in current)
    summary = {"unit": "root-package compiled records (module, Lean name)",
        "closure_original": before, "closure_current": previous,
        "cone_records": sum(r["in_cone"] for r in records),
        "outside_cone_current": len(current), "already_removed": len(fixed_records),
        "buckets": buckets, "deletable_commands": len({(e.module, e.start, e.end) for e in edits}),
        "deletable_physical_commands": len({(str(paths[e.module]), e.start, e.end) for e in edits}),
        "upper_bound_after": after,
        "upper_bound_removal": {k: previous[k] - after[k] for k in previous},
        "note": "Upper bound under conservative mapped-command retention; not an accepted proof result. "
                "Unmapped constants are excluded, not claimed unremovable. Generated copies are counted separately."}
    result = {"summary": summary, "records": records, "commands": list(commands.values()),
            "edits": [asdict(e) for e in edits], "instance_edits": [asdict(e) for e in instance_edits],
            "ilean_evidence": info}
    if reference_definitions:result['reference_definition_anchors']=reference_anchors
    return result


def validate_sample(classification, inventories, seed=12022026, size=200):
    commands = {c["id"]: c for c in classification["commands"]}
    lookup = {}
    for module, rows in inventories.items():
        for cmd in rows:
            for key in cmd["keys"]:
                lookup[module, tuple(key)] = cmd
    population = [r for r in classification["records"]
                  if (r["module"], tuple(r["key"])) in lookup]
    if len(population) < size:
        raise ValueError(f"only {len(population)} independently inventoried records; need {size}")
    rng = random.Random(seed)
    sample = rng.sample(population, size)
    # Small cached pilots inspected few dead declarations. In addition to the
    # requested uniform sample, check every available outside-cone record when
    # there are fewer than 200, otherwise a separate uniform 200.
    outside = [r for r in population if not r["in_cone"]]
    extra = rng.sample(outside, min(size, len(outside)))
    result = []
    for row in [*sample, *extra]:
        old = lookup[row["module"], tuple(row["key"])]
        new = commands.get(row["command_id"])
        # The .ilean range can include leading whitespace/doc comments omitted
        # from syntax getPos. Identical end + containing range means same command.
        agrees = new is not None and new["start"] <= old["start"] < old["end"] <= new["end"]
        result.append({"module": row["module"], "key": row["key"], "agrees": agrees,
                       "conservative_retention": row.get("bucket") != "deletable" or row["already_removed"],
                       "comparable_local_command": new is not None and row["module"] in new["aliases"],
                       "new_bucket": row.get("bucket", "in_cone"),
                       "old_span": [old["start"], old["end"]],
                       "new_span": [new["start"], new["end"]] if new else None,
                       "old_kind": old["kind"], "new_kind": new["kind"] if new else None})
    return {"seed": seed, "sample_size": size, "population": len(population),
            "sampling": "uniform seeded random 200 from records with cached inventories, plus up to 200 outside-cone records; no new elaboration",
            "outside_population": len(outside), "outside_checked": len(extra),
            "agreed": sum(r["agrees"] for r in result[:size]),
            "outside_agreed": sum(r["agrees"] for r in result[size:]), "examples": result,
            "complete_agreement": all(r["agrees"] for r in result),
            "passed": all(r["agrees"] or r["conservative_retention"] or not r["comparable_local_command"] for r in result),
            "safety_rule": "A mismatching proposed local-source deletion blocks the sweep. Imported helper realizations use their defining command, not cached coordinates in the realizing module; retained/unmapped differences remain explicit."}


def write_classification(out, data):
    out.mkdir(parents=True, exist_ok=True)
    atomic(out / "summary.json", data["summary"])
    with gzip.open(out / "classification.json.gz", "wt") as stream:
        json.dump(data, stream, sort_keys=True)

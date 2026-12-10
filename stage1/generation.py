"""Conservative source creators of retained lazy generated declarations.

An equation/congruence helper can be created by a source caller in a different
module from its defining command. Keeping the definition alone does not freeze
that helper's realization or canonical owner. This pass never claims individual
necessity: it retains eligible callers using only frozen compiled and .ilean data.
"""

from bisect import bisect_right
from collections import defaultdict
import json
import re

from .ilean import read as read_ilean

from .fastmap import Positions
from .runtime import sha


def potential_realizers(mapping, root, eligible, absent=(), runner=None):
    commands = {c["id"]: c for c in mapping["commands"]}
    footprints, by_module = defaultdict(lambda: defaultdict(dict)), defaultdict(list)
    for c in commands.values():
        for module in c["aliases"]:
            by_module[module].append(c)
    for r in mapping["records"]:
        c = commands.get(r.get("command_id"))
        if not c or r["name"] in c["anchors"]:
            continue
        lazy = bool(re.fullmatch(r"eq_\d+", str(r["key"][-1]))) or r["key"][-1] in {
            "congr_simp",
            "splitter",
        }
        canonical = r.get("canonical_module") or r["module"]
        foreign = canonical != c["module"]
        if not lazy and not foreign:
            continue
        anchors = [a for a in c["anchors"] if r["name"].startswith(a + ".")]
        if not anchors:
            continue
        base = max(anchors, key=len)
        footprints[canonical][base][tuple(r["key"])] = dict(
            key=r["key"],
            in_cone=r["in_cone"],
            source_owner_command=c["id"],
            foreign=foreign,
        )
    edges, absent, seen = [], set(absent), set()
    for module, names in sorted(footprints.items()):
        if module not in mapping["ilean_evidence"] or module not in by_module:
            continue
        if runner:
            runner.check(root)
        rows = sorted(by_module[module], key=lambda c: c["start"])
        starts = [c["start"] for c in rows]
        data = (root / rows[0]["path"]).read_bytes()
        positions = Positions(data)
        path = root / ".lake/build/lib/lean" / (module.replace(".", "/") + ".ilean")
        expected = mapping["ilean_evidence"][module]["sha256"]
        if sha(path) != expected:
            raise ValueError("generated-family source reference artifact changed")
        ilean = read_ilean(path,module)
        for encoded, reference in ilean.get("references", {}).items():
            ident = json.loads(encoded).get("c")
            if not ident or ident["n"] not in names:
                continue
            for loc in reference.get("usages", []):
                start, end = positions.byte(*loc[:2]), positions.byte(*loc[2:4])
                i = bisect_right(starts, start) - 1
                if i < 0 or end > rows[i]["end"]:
                    continue
                c = rows[i]
                token = (c["id"], ident["n"], module)
                if c["id"] not in eligible or c["id"] in absent or token in seen:
                    continue
                seen.add(token)
                edges.append(
                    dict(
                        producer=c["id"],
                        consumer=next(iter(names[ident["n"]].values()))[
                            "source_owner_command"
                        ],
                        module=module,
                        path=rows[i]["path"],
                        line=loc[0] + 1,
                        kind="other:potential_generated_realization",
                        strippable=False,
                        evidence=dict(
                            base_name=ident["n"],
                            reference_start=start,
                            reference_end=end,
                            column_utf16=loc[1],
                            ilean_path=str(path),
                            ilean_sha256=expected,
                            retained_helpers=list(names[ident["n"]].values()),
                            reason="possible source creator of a retained generated family in its frozen canonical module; potential dependency, not individual necessity",
                        ),
                    )
                )
    return edges

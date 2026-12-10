"""Exact source accounting with explicit missing compiled inventory."""

from collections import Counter

from .core import metrics, overlay


def size_scopes(index, sources, closure, module_edits, declaration_edits, *, whole_before=None,
                source_paths=None, global_families=False):
    # Lake can expose a single file through several library module names.
    # Source metrics count physical paths; compiled inventories count modules.
    paths = {name: str(source_paths.get(name, name)) if source_paths is not None else name
             for name in sources}
    if source_paths is not None and whole_before is not None and whole_before["files"] != len(set(paths.values())):
        whole_before = None
    counts = {row["module"]: len(row["declarations"]) for row in index}
    gone = {k for e in declaration_edits for k in e.keys}
    remaining = {row["module"]: sum(tuple(d["key"]) not in gone for d in row["declarations"])
                 for row in index} if global_families else {}
    removed = {e.module for e in module_edits}
    edits = {}
    for edit in declaration_edits:
        edits.setdefault(edit.module, []).append(edit)
    stages = {name: {"closure": Counter(), "whole_package": Counter()}
              for name in ("before", "after_module_pass", "after_declaration_pass")}
    unknown = {name: {"closure": 0, "whole_package": 0} for name in stages}
    seen = {name: {"closure": set(), "whole_package": set()} for name in stages}
    # Tokenize each unchanged source once, even when it belongs to both scopes.
    for module, source in sources.items():
        if whole_before is not None and not module_edits and module not in closure and module not in edits:
            for stage in stages:
                unknown[stage]["whole_package"] += module not in counts
            continue
        if whole_before is not None and module not in closure and module in removed:
            # A resumed run already has exact whole-package source totals under
            # this same counter hash. Avoid tokenizing 186,000 discarded files.
            unknown["before"]["whole_package"] += module not in counts
            continue
        initial = metrics(source)
        initial["declarations"] = counts.get(module, 0)
        after_module = initial if module not in removed else metrics(None)
        final = after_module
        if module not in removed and module in edits:
            active = edits[module]
            final = metrics(None if any(e.whole for e in active) else overlay(source, active))
            final["declarations"] = counts.get(module, 0) - sum(len(e.keys) for e in active)
        if global_families and module not in removed:
            final = {**final, "declarations": remaining.get(module, 0)}
        for stage, values, exists in (
            ("before", initial, True),
            ("after_module_pass", after_module, module not in removed),
            ("after_declaration_pass", final, module not in removed and not
             any(e.whole for e in edits.get(module, ()))),
        ):
            for scope in ("whole_package", "closure") if module in closure else ("whole_package",):
                physical = paths[module]
                stages[stage][scope]["declarations"] += values.get("declarations", 0)
                if physical not in seen[stage][scope]:
                    stages[stage][scope].update({key: values[key] for key in ("files", "lines", "leanlean_tokens")})
                    seen[stage][scope].add(physical)
                unknown[stage][scope] += exists and module not in counts
    result = {}
    if whole_before is not None:
        if not module_edits:
            initial = stages["before"]["whole_package"].copy()
            for stage in ("after_module_pass", "after_declaration_pass"):
                for key in ("files", "lines", "leanlean_tokens"):
                    stages[stage]["whole_package"][key] += whole_before[key] - initial[key]
                stages[stage]["whole_package"]["declarations"] += sum(
                    counts.get(module, 0) for module in sources) - initial["declarations"]
        stages["before"]["whole_package"].update({
            key: whole_before[key] - stages["before"]["whole_package"][key]
            for key in ("files", "lines", "leanlean_tokens")
        })
        stages["before"]["whole_package"]["declarations"] = sum(
            counts.get(module, 0) for module in sources)
    for scope in ("closure", "whole_package"):
        values = {stage: {key: stages[stage][scope][key] for key in
                          ("files", "lines", "declarations", "leanlean_tokens")} for stage in stages}
        for stage, value in values.items():
            value["known_compiled_declarations"] = value["declarations"]
            value["modules_without_compiled_inventory"] = unknown[stage][scope]
            if unknown[stage][scope]:
                value["declarations"] = None
        values["after"] = values["after_declaration_pass"]
        reductions = {}
        for name, first, last in (("module_pass", "before", "after_module_pass"),
                                  ("declaration_pass", "after_module_pass", "after_declaration_pass")):
            reductions[name] = {key: (values[first][key] - values[last][key]
                                      if values[first][key] is not None and values[last][key] is not None
                                      else None)
                                for key in ("files", "lines", "declarations", "leanlean_tokens")}
        result[scope] = {**values, "reductions": reductions}
    return result

"""Opt-in generated-realization relaxation; source and kernel guards stay fixed."""

from collections import Counter
from copy import copy

from .references import fixed_point


GENERATED_GUARDS = frozenset({
    "other:potential_generated_realization",
    "other:observed_generated_realization",
    "other:unresolved_generated_inventory_group",
})


def relax(ref, mapping, fixed, *, retry_retained_a=False, allowed_ids=None, retry_lexical=False,
          all_relaxed_a=False):
    """Discard conditional compiled-realization edges, never source references.

    All ordinary retention anchors remain surviving consumers. New A trials keep
    withdrawn old A commands as anchors; a separate retry keeps the other live
    commands as anchors. The exact compiled inventory still checks every generated
    copy, including canonical ownership and cone records, after every rebuild.
    """
    commands = {c["id"]: c for c in mapping["commands"]}
    rows = {r["command_id"]: r for r in ref["commands"]}
    absent = {c["id"] for c in commands.values() if any(
        e.module in c["aliases"] and e.start <= c["start"] and c["end"] <= e.end
        for e in fixed)}
    absent.update(cid for cid, r in rows.items() if r["already_removed"])
    live = set(rows) - absent
    previous_a = {cid for cid in live if rows[cid]["classification"] == "A"}
    if all_relaxed_a and (retry_retained_a or retry_lexical):
        raise ValueError("all relaxed A requires a separate cohort")
    cohort = live if all_relaxed_a else previous_a if retry_retained_a else live - previous_a
    if retry_lexical and allowed_ids is None:
        raise ValueError("lexical retry requires an explicit bound proposal subset")
    if allowed_ids is not None:
        if (not isinstance(allowed_ids, list)
                or any(type(cid) is not int for cid in allowed_ids)
                or len(set(allowed_ids)) != len(allowed_ids)
                or not set(allowed_ids) <= cohort):
            raise ValueError("proposal IDs must be unique live command IDs in this cohort")
        cohort &= set(allowed_ids)
    # An untrusted or broadened eligible mapping must not remove a source owner
    # of a frozen-cone helper, even if none of its public names is in the cone.
    for cid in live:
        if commands[cid]["bucket"] != "deletable" or commands[cid]["cone_keys"]:
            raise ValueError("generated relaxation cannot broaden source eligibility or the frozen cone")
        if any(mapping["records"][i]["in_cone"] for i in commands[cid]["records"]):
            raise ValueError("generated relaxation cannot remove cone family records")
    def relaxed_edge(edge):
        return edge["kind"] in GENERATED_GUARDS or (
            retry_lexical and edge["kind"] == "unresolved_lexical_reference"
            and edge["producer"] in cohort)
    dropped = [(i, e) for i, e in enumerate(ref["references"]) if relaxed_edge(e)]
    edges = [e for e in ref["references"] if not relaxed_edge(e)]
    canonical = fixed_point(live, edges, absent)
    scoped = fixed_point(cohort, edges, absent)
    selected = {cid for cid in cohort if scoped[cid] == "A"}

    def totals(ids):
        return dict(commands=len(ids),
                    lines=sum(rows[c]["lines"] for c in ids),
                    leanlean_tokens=sum(rows[c]["leanlean_tokens"] for c in ids),
                    assigned_compiled_records=sum(rows[c]["compiled_records"] for c in ids))

    result = copy(ref)
    result["references"] = edges
    result["commands"] = [dict(r, classification=canonical.get(r["command_id"], r["classification"]))
                          for r in ref["commands"]]
    result["classes"] = {cl: totals({cid for cid in live if canonical[cid] == cl})
                         for cl in "ABC"}
    receipt = dict(schema=1, rule="generated-family-source-reference-v1",
                   cohort="all-A" if all_relaxed_a else "retained-A" if retry_retained_a else "new-A",
                   absent_commands=len(set(rows) & absent),
                   canonical_live_classes=result["classes"],
                   cohort_live_classes={cl: totals({cid for cid in cohort if scoped[cid] == cl}) for cl in "ABC"},
                   retained_previous_A=totals(previous_a),
                   proposed=totals(selected), proposed_command_ids=sorted(selected),
                   kept_cohort_anchor_ids=sorted(live - cohort),
                   dropped_edge_kinds=dict(Counter(e["kind"] for _, e in dropped)),
                   dropped_edges=[dict(frozen_edge_index=i, edge=e) for i, e in dropped],
                   note="classification only; no generated constant is exempted from the unchanged inventory/kernel gate")
    if allowed_ids is not None:
        receipt["proposal_filter_command_ids"] = sorted(allowed_ids)
    if retry_lexical:
        receipt["lexical_retry_command_ids"] = sorted(cohort)
        receipt["rule"] += "+bounded-lexical-probe-v1"
    return result, selected, receipt

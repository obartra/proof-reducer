"""Parser-authorized source positions; uncertainty is explicitly named other."""

from collections import Counter


HINT_TACTICS = {
    "simp",
    "simp_all",
    "simp?",
    "simpa",
    "simp_rw",
    "dsimp",
    "linarith",
    "nlinarith",
    "positivity",
    "polyrith",
    "aesop",
    "omega",
    "decide",
    "native_decide",
    "norm_num",
    "field_simp",
    "rw",
    "erw",
}


def annotate_roles(edges, commands, hints, syntax):
    hints = {h["id"]: h for h in hints}
    cache, counts = {}, Counter()
    for e in edges:
        token = (
            e["kind"] if e["consumer"] is None else None,
            e.get("hint_id"),
            e.get("consumer"),
            e.get("start"),
            e.get("end"),
            e["module"],
        )
        if token not in cache:
            h = hints.get(e.get("hint_id"))
            row = (syntax or {}).get(e["consumer"])
            if h:
                result = (
                    "tactic_hint",
                    h["tactic"] + (" only" if h.get("only") else ""),
                )
            elif "start" not in e:
                result = ("other", e["kind"])
            elif e["consumer"] is None:
                result = (
                    "other",
                    e["kind"]
                    if "start" not in e
                    else "source outside mapped declaration",
                )
            elif row is None:
                result = (
                    "other",
                    "parser role unavailable for a possible lexical-only binding",
                )
            elif not row["parsed"]:
                result = ("other", "source command grammar parse failed")
            else:
                c = commands[e["consumer"]]
                a, b = e["start"] - c["start"], e["end"] - c["start"]
                nodes = [n for n in row["nodes"] if n["start"] <= a and b <= n["end"]]
                attrs = [
                    n
                    for n in nodes
                    if ".attr" in n["kind"].lower()
                    or n["kind"].startswith("Lean.Parser.Attr.")
                ]
                tactics = [
                    n
                    for n in nodes
                    if ".Tactic." in n["kind"] or n["kind"].startswith("Aesop.")
                ]
                tactic = (
                    min(
                        tactics,
                        key=lambda n: ("tacticSeq" in n["kind"], n["end"] - n["start"]),
                    )
                    if tactics
                    else None
                )
                if attrs:
                    result = ("attribute", "parsed attribute argument")
                elif any(n.get("in_signature") for n in nodes):
                    result = ("term", "declaration signature")
                elif tactic and tactic["atom"] in HINT_TACTICS:
                    result = (
                        "other",
                        "tactic argument outside supported safe hint grammar: "
                        + tactic["atom"],
                    )
                elif any(n.get("in_value") for n in nodes):
                    result = ("term", "non-hint value/proof term")
                else:
                    result = ("other", "parsed position outside declaration term/hint")
            cache[token] = result
        e["where"], e["where_detail"] = cache[token]
        binding = (
            "ilean"
            if e.get("evidence") == "ilean"
            else "possible_lexical"
            if e.get("evidence") == "lexical safety backstop"
            else "compiled_environment"
        )
        counts[binding + ":" + e["where"]] += 1
    return dict(counts)

"""Source-name selection, independent of proof validation."""
from collections import Counter, defaultdict
import re
from pathlib import Path
from .references import closed_removals

MIN_FAMILY = 20
KEEP_FILE = ".proof-reducer-keep"


def project_keep(root, explicit):
    from .review import read_keep
    path = root / KEEP_FILE
    if path.is_symlink():
        raise ValueError(f"{KEEP_FILE} must be a regular project file")
    return sorted(set(explicit).union(read_keep(path if path.exists() else None)))


def family(name):
    # Tuple keys avoid collisions with literal placeholder characters.
    parts = re.split(r"\d+", name)
    return tuple(parts) if len(parts) > 1 else None


STATEMENT_WORDS = frozenset({
    "theorem", "thm", "lemma", "lem", "proposition", "prop", "corollary", "cor",
    "claim", "clm", "definition", "def",
})


def words(leaf):
    """Split a name at underscores, digits, symbols and capital letters."""
    out = []
    for run in re.findall(r"[^\W\d_]+", leaf):
        start = 0
        for i in range(1, len(run)):
            # Break before a capital that follows a lower-case letter or starts a word.
            if run[i].isupper() and (not run[i-1].isupper() or run[i+1:i+2].islower()):
                out.append(run[start:i])
                start = i
        out.append(run[start:])
    return [w.casefold() for w in out]


def review_name(name):
    leaf = name.rsplit(".", 1)[-1]
    if any(w.removesuffix("proof") in STATEMENT_WORDS or w in STATEMENT_WORDS for w in words(leaf)):
        return "numbered statement"
    if sum(c.isalpha() for c in leaf) <= 2:
        return "short name"
    return None


def select(mapping, eligible, edges, profile, include=(), *, documentation=None):
    """Count distinct source anchors, including used names. Never count helpers."""
    commands = mapping["commands"]
    names = {n for c in commands for n in c["anchors"]}
    sizes = Counter(key for n in names if (key := family(n)))
    include = set(include)
    unknown = include - names - {c["module"] for c in commands}
    if unknown:
        raise ValueError("Unknown --include name or module: " + ", ".join(sorted(unknown)))
    proposals = set()
    rows = []
    candidates = [c for c in commands if c["id"] in eligible]
    labels = {}
    if documentation is not None:
        root, files, modules = documentation
        witnesses = [dict(module=c["module"], names=c["anchors"]) for c in candidates]
        mentions(root, files, witnesses, modules)
        labels = {c["id"]: r["mentions"] for c, r in zip(candidates, witnesses, strict=True)}
    for c in candidates:
        anchors = c["anchors"]
        counts = [sizes[family(n)] for n in anchors]
        generated = bool(counts) and min(counts) >= MIN_FAMILY
        citations = labels.get(c["id"], [])
        reasons = [review_name(n) if size >= MIN_FAMILY else "outside numbered family"
                   for n, size in zip(anchors, counts)]
        if citations:
            reasons = ["documented declaration or module"] * len(anchors)
        # A command is indivisible. Opting in one name cannot delete an
        # unrelated, unselected sibling from the same command.
        opted = c["module"] in include or (bool(anchors) and all(
            n in include or reason is None for n, reason in zip(anchors, reasons)
        ) and bool(include.intersection(anchors)))
        if profile == "extract" or (generated and not any(reasons)) or opted:
            proposals.add(c["id"])
        rows.append(dict(command_id=c["id"], names=anchors, module=c["module"],
                         file=c["path"], start=c["start"], end=c["end"],
                         group="generated" if generated else "other",
                         family_sizes=counts, included=opted, mentions=citations,
                         cleanup_reasons=sorted({r for r in reasons if r})))
    selected = (set(eligible) if profile == "extract" else
                closed_removals(proposals, eligible, edges))
    for row in rows:
        cid = row["command_id"]
        row["selected"] = cid in selected
        row["reason"] = ("candidate" if cid in selected else
                         "required by a retained command" if cid in proposals else
                         "maintainer's choice")
    return selected, rows


def group_counts(rows):
    return {group: dict(commands=len(items), names=sum(len(r["names"]) for r in items),
                        selected=sum(r["selected"] for r in items))
            for group in ("generated", "other")
            for items in [[r for r in rows if r["group"] == group]]}


def module_comments(text):
    """Find Lean module documentation outside strings and ordinary comments."""
    depth = 0
    doc = False
    closing = None
    for number, line in enumerate(text.splitlines(), 1):
        start = i = 0
        while i < len(line):
            if depth:
                if line.startswith("/-", i):
                    depth += 1
                    i += 2
                elif line.startswith("-/", i):
                    depth -= 1
                    if not depth and doc:
                        yield number, line[start:i]
                        doc = False
                    i += 2
                else:
                    i += 1
            elif closing:
                if line.startswith(closing, i):
                    i += len(closing)
                    closing = None
                else:
                    i += 2 if closing == '"' and line[i] == "\\" else 1
            elif line.startswith("--", i):
                break
            elif line.startswith("/-", i):
                doc = line.startswith("/-!", i)
                depth = 1
                i += 3 if doc else 2
                start = i
            elif line[i] == '"':
                closing = '"'
                i += 1
            elif line[i] == "r" and (match := re.match('r(#+)"', line[i:])):
                closing = '"' + match[1]
                i += len(match[0])
            else:
                i += 1
        if doc:
            yield number, line[start:]


def mentions(root, files, rows, project_modules=()):
    """Resolve labels against the entire project, including retained modules."""
    if not rows:
        return
    suffixes = defaultdict(set)
    for module in set(project_modules) | {r["module"] for r in rows}:
        parts = module.split(".")
        for i in range(len(parts)):
            suffixes[".".join(parts[i:])].add(module)
    bare = defaultdict(set)
    quoted = defaultdict(set)
    for suffix, owners in suffixes.items():
        if len(owners) == 1:
            quoted[suffix].add(("module", next(iter(owners))))
    for row in rows:
        module = row["module"]
        bare[module].add(("module", module))
        for name in row["names"]:
            if "." in name:
                bare[name].add(("name", name))
            quoted[name.rsplit(".", 1)[-1]].add(("name", name))
    hits = {}
    docs, modules = [], []
    for rel in sorted(files):
        path = Path(rel)
        if (path.name.lower().split(".")[0] == "readme" or
                path.parts[0].lower() in ("docs", "doc")):
            docs.append(rel)
        elif path.suffix == ".lean":
            modules.append(rel)
    from .references import IDENT
    token = re.compile(IDENT + r"(?:\." + IDENT + r")*")
    doc_paths = set(docs)
    for rel in docs + modules:
        path = root / rel
        if not path.is_file() or path.is_symlink():
            continue
        try:
            data = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        if rel not in doc_paths and "/-!" not in data:
            continue
        lines = (enumerate(data.splitlines(), 1) if rel in doc_paths else module_comments(data))
        for number, text in lines:
            for match in token.finditer(text):
                word = match.group()
                keys = bare.get(word, set())
                if match.start() and text[match.start()-1] == "\x60" and text[match.end():match.end()+1] == "\x60":
                    keys = keys.union(quoted.get(word, ()))
                for key in keys:
                    if key not in hits:
                        hits[key] = dict(match=word, file=rel, line=number, quote=text.strip())
    for row in rows:
        keys = [("module", row["module"])] + [("name", n) for n in row["names"]]
        row["mentions"] = [hits[k] for k in dict.fromkeys(keys) if k in hits]


def markdown(rows, profile):
    from html import escape
    text = [f"## Profile \x60{profile}\x60", "",
            "Generated means at least 20 distinct source names share a numbered pattern. "
            "Cleanup leaves documented items, numbered statements and short names for review.", ""]
    for decision, heading in (("candidate", "Candidates"), ("maintainer's choice", "Maintainer's choice"),
                              ("required by a retained command", "Required by retained commands")):
        for group in ("generated", "other"):
            items = [r for r in rows if r["reason"] == decision and r["group"] == group]
            if not items:
                continue
            text.extend([f"### {heading} · {group} ({len(items)} commands)", ""])
            for r in items:
                names = ", ".join(r["names"]) or "(unnamed)"
                text.append(f"- <code>{escape(names)}</code> in <code>{escape(r['file'])}</code>")
                if decision == "maintainer's choice" and r.get("cleanup_reasons"):
                    text.append("  - Kept for review — " + ", ".join(r["cleanup_reasons"]))
                for m in r.get("mentions", []):
                    text.append(f"  - {escape(m['file'])} line {m['line']} — <code>{escape(m['quote'])}</code>")
            text.append("")
    return text


def result_warning(mapping, selected, edges, profile):
    """Count distinct theorem names with no other recorded caller, even among deletions."""
    if profile != "extract":
        return {}
    used = {e["producer"] for e in edges if e["consumer"] != e["producer"]}
    names = sorted({name for c in mapping["commands"]
                    if c["id"] in selected and c["id"] not in used
                    and c["kind"] in ("theorem", "lemma")
                    for name in c["anchors"]})
    if not names:
        return {}
    count = len(names)
    noun = "theorem" if count == 1 else "theorems"
    return {"unused_theorems": names, "unused_theorem_count": count,
            "result_warning": f"Extract would remove {count} {noun} with no recorded callers. "
                              "These may be results in their own right. Add them as targets if you want to keep them."}

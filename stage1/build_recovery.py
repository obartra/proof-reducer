"""Use source diagnostics to narrow a failed build, without changing certification."""
from collections import defaultdict
from pathlib import Path
import re
import time

from .runtime import BudgetExceeded, sha

_LOCATION = re.compile(r"^error:\s+(.+?\.lean):(\d+):(\d+):")
_GENERATED_PART = re.compile(r"_|eq_|match_\d|congr_|splitter$|proof_")
_COLOR = re.compile(r"\x1b\[[0-9;]*m")


def build_errors(evidence, receipt, candidate, paths, places=None):
    """Only exact project paths from the current build log can guide a retry.

    `places` receives the line and column of every error in each file.
    """
    log = evidence / receipt['log']
    if sha(log) != receipt['log_sha256']:
        raise ValueError('build log hash mismatch')
    known = set(paths)
    failed = {}
    first = None
    with log.open(errors='replace') as lines:
        for line in lines:
            text = _COLOR.sub('', line).strip()
            if first is None and text.startswith('error:'):
                first = text
            match = _LOCATION.match(text)
            if not match:
                continue
            path = Path(match[1])
            if path.is_absolute():
                try:
                    path = path.relative_to(candidate)
                except ValueError:
                    continue
            if path.as_posix() in known:
                failed.setdefault(path.as_posix(), text)
                if places is not None:
                    places.setdefault(path.as_posix(), []).append((int(match[2]), int(match[3])))
    return failed or ({'': first} if first else {})


def behind_helpers(keys, mapping, ids, lines, text, database=None, created=None):
    """Removed commands that made Lean create these hidden declarations.

    Lean stores some helpers without saying which command they came from. The
    name can say so, as in `foo._sparseCasesOn_1`. Otherwise it is a command in
    the same module that uses the helper, and putting back one is enough. If no
    compiled term uses it, `created(module)` asks Lean. Without an answer, look
    for source that mentions what it unfolds.

    Returns the commands found, and the rest of a module where nothing was.
    """
    import json, sqlite3, zlib
    from contextlib import closing
    owners, found, unclear, homes = defaultdict(set), set(), {}, defaultdict(set)
    for record in mapping['records']:
        homes[tuple(record['key'])].add(record['module'])
        if record.get('command_id') in ids:
            owners[tuple(record['key'])].add(record['command_id'])
    for command in mapping['commands']:
        if command['id'] in ids:
            for name in command['anchors']:
                owners[tuple(name.split('.'))].add(command['id'])
    for module, names in keys.items():
        for key in names:
            marker = next((i for i, part in enumerate(key) if type(part) is int), None) if key[0] == '_private' else None
            spellings = [key] if marker is None else [key, key[marker + 1:]]
            named = next((owners[s[:n]] for n in range(len(key) - 1, 0, -1) for s in spellings if s[:n] in owners), None)
            if named:
                found |= named
            else:
                unclear[module, key] = set()
    modules = {module for module, _ in unclear}
    if database and unclear:
        with closing(sqlite3.connect(f'file:{database}?mode=ro', uri=True)) as db:
            for module in modules:
                uses = {}
                for name, raw in db.execute('SELECT id, edges FROM declarations WHERE owner=?', (module,)):
                    if isinstance(raw, bytes): raw = zlib.decompress(raw)
                    uses[tuple(json.loads(name))] = {tuple(e) for e in json.loads(raw)}
                for (m, key), users in unclear.items():
                    # A helper can be used through another helper.
                    todo, seen = [key], set()
                    while m == module and todo:
                        wanted = todo.pop()
                        for name, edges in uses.items():
                            if wanted in edges and name not in seen:
                                seen.add(name)
                                users.update(owners.get(name, ()))
                                if name not in owners: todo.append(name)
    unknown, made = set(), {}
    for (module, key), users in unclear.items():
        if users:
            continue
        # A file makes its own copy if the file that it got the helper from no longer has it.
        makers = set()
        for home in [module, *sorted(homes[key] - {module})] if created else ():
            if home not in made:
                made[home] = created(home)
            # A helper's own helpers, such as `foo.splitter._sparseCasesOn_2`, can get other numbers.
            makers = next((made[home][key[:n]] for n in range(len(key), 1, -1) if key[:n] in made[home]), set()) & ids
            if makers:
                break
        if makers:
            found |= makers
            continue
        here = {c['id'] for c in mapping['commands'] if c['id'] in ids and c['module'] == module}
        words = [p for p in key[1 if key[0] == '_private' else 0:] if isinstance(p, str)]
        words = [w for w in words if not _GENERATED_PART.match(w)][-1:]
        mentions = {i for i in here for w in words
                    if re.search(rf"(?<![\w'?!]){re.escape(w)}(?![\w'?!])", text(i))}
        (found if mentions else unknown).update(mentions or here)
    left = [users for users in unclear.values() if users and not users & found]
    while left:
        best = min(set().union(*left), key=lambda i: (-sum(i in users for users in left), lines[i], i))
        found.add(best)
        left = [users for users in left if best not in users]
    return found, unknown - found


def import_graph(index, paths):
    graph = defaultdict(set)
    for row in index:
        if row['module'] in paths:
            graph[paths[row['module']]].update(paths[n] for n in row['imports'] if n in paths)
    return graph


def nearest(path, graph, by_file, current):
    """Prefer local edits, then the nearest edited project import layer."""
    frontier, seen = {path}, set()
    while frontier:
        found = {i for f in frontier for i in by_file.get(f, ()) if i in current}
        if found:
            return found
        seen.update(frontier)
        frontier = {dep for f in frontier for dep in graph.get(f, ())} - seen
    return set()


def diagnostic(row):
    messages = row.get('errors', {})
    text = '; '.join(dict.fromkeys(messages.values())) or row.get('reason', 'source build failed')
    return f"Build {row['number']} — {text}"


def refine_with_budget(runner, trials, gate_seconds, imports, build):
    """None means stop refining and return to the last passing selection."""
    if len(trials) >= 47 - int(imports):
        return None
    # Use the slowest observed rebuild, including source preparation. Protect
    # a rebuild, any import trial, child shutdown and the complete gate.
    estimate = max(30., max((t['wall_seconds'] for t in trials), default=0) * 1.25)
    remaining = min(runner.deadline, runner.phase_deadline) - time.monotonic()
    shutdown = getattr(runner, 'shutdown_grace_seconds', 45)
    window = remaining - gate_seconds - (1 + int(imports)) * estimate - shutdown - 30
    if window < estimate:
        return None
    phase = 'optional source refinement'
    try:
        with runner.phase(phase, window):
            return build()
    except BudgetExceeded as exc:
        # Never convert an interruption, global deadline or resource guard
        # into an optional failure.
        if str(exc) != phase + ' time budget exhausted':
            raise
        return None


def refine(units, accepted, normalize, trials, build, graph, by_file, used=None):
    """Try the restored edits again, and learn from every file that fails.

    One build can fail in several files at once. Each points at its own edits,
    so one build can rule out an edit in every one of them. A file depends only
    on itself and the files it imports. If those have the same edits as in an
    earlier build where the file failed, it would fail again.

    `used(build, file, edits)` can name the edits behind each error. Without an
    answer, look at the nearest edits.
    """
    reach = {}
    def imports(path):
        if path not in reach:
            found, todo = set(), [path]
            while todo:
                f = todo.pop()
                if f not in found:
                    found.add(f)
                    todo.extend(graph.get(f, ()))
            reach[path] = {i for f in found for i in by_file.get(f, ())}
        return reach[path]
    edits = set().union(*by_file.values())
    reasons, waiting = {}, [list(units)]
    while waiting:
        group = waiting.pop()
        while group:
            trial = normalize(accepted | set().union(*group))
            if not accepted < trial:
                break
            row = next((t for t in trials if not t['passed'] and set(t['command_ids']) == trial), None)
            failed = {}
            if row is None:
                for old in trials:
                    if not old['passed'] and edits.issuperset(old['command_ids']):
                        for f in old.get('failed_files', ()):
                            if f not in failed and imports(f) & trial == imports(f) & set(old['command_ids']):
                                failed[f] = old
            if row is None and not failed:
                result = build(trial)
                if result is None:
                    return accepted, reasons
                if result:
                    accepted = trial
                    break
                row = trials[-1]
            if row:
                failed = dict.fromkeys(row.get('failed_files', ()), row)
            tried = trial - accepted
            group = [unit for unit in group if unit & tried]
            needed, held = [], []
            named = {f: used(failed[f], f, tried) if used else [] for f in failed}
            for ids in sorted((ids for sets in named.values() for ids in sets), key=len):
                suspects = [unit for unit in group if unit & ids]
                if len(suspects) == 1:
                    needed += suspects
                    reasons.update((i, 'a proof uses it without naming it') for i in suspects[0] & tried)
                elif not any(unit in needed for unit in suspects):
                    held += suspects[len(suspects) // 2:]
            for f in sorted(f for f in failed if not named[f]):
                near = nearest(f, graph, by_file, tried)
                suspects = [unit for unit in group if unit & near]
                if len(suspects) > 1:
                    held += suspects[len(suspects) // 2:]
                elif suspects and tried & imports(f) <= suspects[0]:
                    needed += suspects
                    message = failed[f].get('errors', {}).get(f)
                    reasons.update((i, f"Build {failed[f]['number']} — {message}" if message else diagnostic(failed[f]))
                                   for i in suspects[0] & tried)
                else:
                    held += suspects  # An edit in a file it imports may be the cause.
            if not needed and not held:
                # The failure names no edited file, so halve the group.
                if len(group) == 1:
                    reasons.update((i, diagnostic(row or next(iter(failed.values())))) for i in tried)
                    break
                held = group[len(group) // 2:]
            held = [unit for unit in group if unit in held and unit not in needed]
            if held:
                waiting.append(held)
            group = [unit for unit in group if unit not in needed and unit not in held]
    return accepted, reasons


def recover(commands, universe, normalize, trials, attempt, graph, lines, split, clusters, *, refine_attempt=None):
    """Narrow by location. Split unresolved edits separately from restored edits."""
    by_file = defaultdict(set)
    for c in commands:
        if c['id'] in universe:
            by_file[c['path']].add(c['id'])
    current, seen, reasons = set(universe), set(), {}
    stats = dict(file_guided_rebuilds=0, refinement_builds=0, guided_stop='eight builds')
    passed = False
    settled = set()  # The check named these, so trying them again would fail again.
    for _ in range(8):
        row = trials[-1]
        behind = set(row.get('restore', ())) & current
        if behind:
            narrowed = normalize(current - behind)
            settled |= current - normalize(current - set(row.get('certain', ())))
            for i in current - narrowed:
                reasons[i] = f"Build {row['number']} — Lean keeps a hidden declaration for it"
            current = narrowed
            stats['helper_restores'] = stats.get('helper_restores', 0) + 1
            if attempt(current):
                stats['guided_stop'] = 'passed'
                passed = True
                break
            continue
        files = set(row.get('failed_files', ()))
        if not files or files <= seen:
            stats['guided_stop'] = 'repeated files' if files else 'no project location'
            break
        seen.update(files)
        restore = set()
        for f in sorted(files):
            ids = nearest(f, graph, by_file, current)
            restore.update(ids)
            for i in ids:
                reasons[i] = (f"Build {row['number']} — {row['errors'][f]}"
                              if f in row.get('errors', {}) else diagnostic(row))
        if not restore:
            stats['guided_stop'] = 'no nearby edits'
            break
        narrowed = normalize(current - restore)
        for i in current - narrowed - restore:
            reasons[i] = diagnostic(row) + ' (dependency or module export)'
        current = narrowed
        stats['file_guided_rebuilds'] += 1
        if attempt(current):
            stats['guided_stop'] = 'passed'
            passed = True
            break

    restored = universe - current
    if passed:
        accepted = current
    else:
        accepted, counts = split(current)
        stats.update(counts)
        for i in current - accepted:
            reasons[i] = last_failure(trials, i)

    total = sum(lines[i] for i in universe)
    weight = sum(lines[i] for i in restored)
    stats.update(proposed_lines=total, guided_restored_lines=weight,
                 guided_restored_commands=len(restored))
    if restored and weight * 100 >= total:
        # The passing selection is a floor. A trial may only add removals.
        units = [group & restored - settled for group in clusters if group & restored - settled]
        def build(trial):
            previous = len(trials)
            result = (refine_attempt or attempt)(trial)
            stats['refinement_builds'] += len(trials) - previous
            if result is None:
                last = trials[-1] if len(trials) > previous else {}
                stats['refinement_stop'] = last.get('reason', 'insufficient refinement budget')
                stats['refinement_budget_exhausted'] = not stats['refinement_stop'].startswith('inventory rejected:')
            return result
        accepted, kept = refine(units, accepted, normalize, trials, build, graph, by_file)
        reasons.update(kept)
    stats['recovered_commands'] = len(restored & accepted)
    return accepted, stats, reasons


def last_failure(trials, i):
    return next(diagnostic(t) for t in reversed(trials)
                if not t['passed'] and i in t['command_ids'])


def put_back_used(everything, normalize, trials, attempt, used):
    """Remove everything but what the failing proofs used, if Lean can say what that is.

    The last build tried to remove everything. Returns the smallest selection
    that this reached, and whether it builds. It stops at an error without a
    known cause, or if there is no time for a build.
    """
    removed = set(everything)
    for _ in range(12):
        row = trials[-1]
        # The check of the build's declarations can also say what it misses.
        put_back = set(row.get('restore', ())) & removed
        unclear = not put_back and not row.get('failed_files')
        for f in row.get('failed_files', ()):
            found = used(row, f, removed)
            unclear |= not found
            put_back |= set().union(*found)
        smaller = normalize(removed - put_back)
        if not smaller < removed:
            break
        removed = smaller
        if unclear:
            break
        passed = attempt(removed)
        if passed is not False:
            return removed, bool(passed)
    return removed, False


def try_optional(commands, optional, accepted, normalize, trials, attempt, *, seconds, gate_seconds, runner, graph, used=None):
    """Try removals that nothing can confirm, and put back what the build misses.

    Stop when the builds have taken `seconds` in all, because each finds only a
    few lines.
    """
    from .merged import ensure_final_build
    order = [c['id'] for c in sorted(commands, key=lambda c: (c['path'], c['start'])) if c['id'] in optional]
    by_file = defaultdict(set)
    for c in commands:
        by_file[c['path']].add(c['id'])
    stats = dict(tried=len(order), builds=0, removed=0, wall_seconds=0)
    slowest = max(t['wall_seconds'] for t in trials if t['passed'])
    def build(trial):
        if stats['wall_seconds'] + slowest > seconds:
            return None
        stats['builds'] += 1
        result = refine_with_budget(runner, trials, gate_seconds, False, lambda: attempt(trial, optional=True))
        stats['wall_seconds'] += trials[-1]['wall_seconds']
        return result
    accepted, _ = refine([{i} for i in order], accepted, normalize, trials, build, graph, by_file, used)
    stats['removed'] = len(accepted & set(order))
    ensure_final_build(trials, accepted, attempt)
    return accepted, stats


def restoration_rows(commands, accepted, reasons):
    return [dict(command_id=c['id'], path=c['path'], names=c['anchors'],
                 status='removed after retry' if c['id'] in accepted else 'kept',
                 reason=reasons[c['id']])
            for c in commands if c['id'] in reasons]


def restoration_markdown(items):
    if not items:
        return []
    rows = ['', '## Restored after source build failures', '']
    for item in items:
        names = ', '.join(item['names']) or f"command {item['command_id']}"
        rows.append(f"- {item['status']} — `{item['path']}` `{names}` — {item['reason']}")
    return rows


def module_guards(mapping, sources):
    """Record source owners, excluding generated constants and non-module files."""
    from .leanlean_tokens import remove_lean_comments
    owners = defaultdict(lambda: [set(), set()])
    for c in mapping['commands']:
        if not c['records']:
            continue
        mod = c['module']
        local = {mapping['records'][i]['name'] for i in c['records']
                 if mapping['records'][i]['canonical_module'] == mod}
        names = local.intersection(c['anchors'])
        if not names:
            continue
        public, private = owners[mod]
        if any(not n.startswith('_private.') for n in names):
            public.add(c['id'])
        else:
            private.add(c['id'])
    result = []
    for mod, (public, private) in owners.items():
        if not public or not private:
            continue
        header = remove_lean_comments(sources[mod].decode(), mask_strings=True)
        if re.match(r'\s*module\b', header):
            result.append(dict(module=mod, public=sorted(public), private=sorted(private)))
    return result


def preserve_exports(proposed, universe, edges, guards):
    """Never add a removal. Keep one public owner if private code must stay."""
    from .references import closed_removals
    selected = closed_removals(proposed, universe, edges)
    while True:
        restore = {g['public'][0] for g in guards
                   if selected.issuperset(g['public']) and not selected.issuperset(g['private'])}
        if not restore:
            return selected
        selected = closed_removals(selected - restore, universe, edges)

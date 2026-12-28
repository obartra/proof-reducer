"""Use source diagnostics to narrow a failed build, without changing certification."""
from collections import defaultdict
from pathlib import Path
import re
import time

from .runtime import BudgetExceeded, sha

_LOCATION = re.compile(r"^error:\s+(.+?\.lean):\d+:\d+:")
_COLOR = re.compile(r"\x1b\[[0-9;]*m")


def build_errors(evidence, receipt, candidate, paths):
    """Only exact project paths from the current build log can guide a retry."""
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
    return failed or ({'': first} if first else {})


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
    estimate = max(30., max(t['wall_seconds'] for t in trials) * 1.25)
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


def recover(commands, universe, normalize, trials, attempt, graph, lines, split, clusters, *, refine_attempt=None):
    """Narrow by location. Split unresolved edits separately from restored edits."""
    by_file = defaultdict(set)
    for c in commands:
        if c['id'] in universe:
            by_file[c['path']].add(c['id'])
    current, seen, reasons = set(universe), set(), {}
    stats = dict(file_guided_rebuilds=0, refinement_builds=0, guided_stop='eight builds')
    passed = False
    for _ in range(8):
        row = trials[-1]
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
        units = [group & restored for group in clusters if group & restored]
        def visit(groups):
            nonlocal accepted
            if not groups or 'refinement_stop' in stats:
                return
            additions = set().union(*groups)
            trial = normalize(accepted | additions)
            if not accepted < trial:
                return
            if trial != universe:  # the initial full batch already failed
                previous = len(trials)
                result = (refine_attempt or attempt)(trial)
                stats['refinement_builds'] += len(trials) - previous
                if result is None:
                    last = trials[-1] if len(trials) > previous else {}
                    stats['refinement_stop'] = last.get('reason', 'insufficient refinement budget')
                    stats['refinement_budget_exhausted'] = not stats['refinement_stop'].startswith('inventory rejected:')
                    return
                if result:
                    accepted = trial
                    return
                if len(groups) == 1:
                    for i in trial - accepted:
                        reasons[i] = diagnostic(trials[-1])
            if len(groups) > 1:
                mid = len(groups) // 2
                visit(groups[:mid])
                visit(groups[mid:])
        visit(units)
    stats['recovered_commands'] = len(restored & accepted)
    return accepted, stats, reasons


def last_failure(trials, i):
    return next(diagnostic(t) for t in reversed(trials)
                if not t['passed'] and i in t['command_ids'])


def try_optional(commands, optional, accepted, normalize, trials, attempt, *, seconds, gate_seconds, runner):
    """Try removals that nothing can confirm, and put back what the build misses.

    Halve a group that fails until the needed ones are alone. Stop when the
    builds have taken `seconds` in all, because each finds only a few lines.
    """
    from .merged import ensure_final_build
    order = [c['id'] for c in sorted(commands, key=lambda c: (c['path'], c['start'])) if c['id'] in optional]
    failed = [set(t['command_ids']) for t in trials if not t['passed']]
    stats = dict(tried=len(order), builds=0, removed=0, wall_seconds=0)
    slowest = max(t['wall_seconds'] for t in trials if t['passed'])
    groups, stopped = [order], False
    while groups and not stopped:
        group = groups.pop()
        trial = normalize(accepted | set(group))
        if not accepted < trial:
            continue
        if trial not in failed:
            if stats['wall_seconds'] + slowest > seconds:
                break
            stats['builds'] += 1
            result = refine_with_budget(runner, trials, gate_seconds, False, lambda: attempt(trial, optional=True))
            stats['wall_seconds'] += trials[-1]['wall_seconds']
            if result:
                accepted = trial
                continue
            stopped = result is None
            failed.append(trial)
        if len(group) > 1:
            middle = len(group) // 2
            groups += [group[middle:], group[:middle]]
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

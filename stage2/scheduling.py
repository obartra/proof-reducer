"""Whole-transaction time admission and module-grouped scaling batches."""
import collections, datetime, os, time


def run_deadline(now=None):
    now = time.time() if now is None else now
    value = os.environ.get('STAGE2_DEADLINE_UTC')
    if value:
        stamp = datetime.datetime.fromisoformat(value.replace('Z', '+00:00'))
        if stamp.tzinfo is None:
            raise ValueError('deadline must include a timezone')
        return stamp.timestamp()
    return now + 8 * 3600


def reserves(project):
    return dict(copy=600, source=180, inventory=600,
                gate=1900 if project == 'grh' else 1500, publish=180)


def pipeline(project, available, build_seconds):
    if build_seconds <= 0:
        raise ValueError('positive rebuild budget required')
    parts = reserves(project)
    required = sum(parts.values()) + build_seconds
    return dict(parts=parts, build_seconds=build_seconds,
                required_seconds=required, available_seconds=available,
                admitted=available > required,
                shortfall_seconds=max(0, required - available))


def remaining_build_budget(project, available, cap, minimum=120):
    """Spend only the build window left after every other phase is reserved.

    Returning the minimum when it cannot fit makes pipeline admission refuse
    before the copy, rather than starting an unrealistically short rebuild.
    """
    if not 0 < minimum <= cap:
        raise ValueError('invalid build budget bounds')
    return max(minimum, min(cap, available-sum(reserves(project).values())-10))


def build_after_preparation(project, available, cap):
    """Recycle only completed preparation time; retain the entire future tail."""
    tail=sum(reserves(project)[k]for k in ('inventory','gate','publish'))
    return max(0, min(cap, available-tail-10))


def module_batches(plans, minimum=100, maximum=200):
    """Low fan-out first, minimize module splits, and rebalance the final batch.

    Dynamic programming chooses boundaries on the grouped list. A small final
    cohort is held rather than silently making many one-command rebuilds.
    """
    if not 0 < minimum <= maximum:
        raise ValueError('invalid batch bounds')
    groups = collections.defaultdict(list)
    for p in plans:
        groups[p['module']].append(p)
    ordered = sorted(groups, key=lambda m: (min(p['fanout'] for p in groups[m]), m))
    flat = [p for m in ordered for p in sorted(groups[m], key=lambda p: p['lemma'])]
    n = len(flat)
    if n < minimum:
        return [], flat
    # Prefer fewer rebuilds after minimizing splits of a module. Deterministic
    # larger early batches break ties; all output batches satisfy both bounds.
    best = {0: (0, 0, [])}
    for end in range(minimum, n + 1):
        for width in range(maximum, minimum - 1, -1):
            start = end - width
            if start not in best:
                continue
            split = int(end < n and flat[end - 1]['module'] == flat[end]['module'])
            old = best[start]
            option = (old[0] + split, old[1] + 1, old[2] + [end])
            if end not in best or option[:2] < best[end][:2]:
                best[end] = option
    if n not in best:
        end = max(best)
    else:
        end = n
    result = []; start = 0
    for stop in best[end][2]:
        result.append(flat[start:stop]); start = stop
    return result, flat[end:]


def scaling_minimum(project, plans):
    """Keep NN's 100-fold floor; admit GRH's complete smaller remainder."""
    if project == 'nonvanishing':
        return 100
    if project != 'grh':
        raise ValueError('unknown scaling project')
    return min(100, max(1, len(plans)))


def edit_intervals(plans):
    edits = collections.defaultdict(list)
    for p in plans:
        edits[p['path']].append((p['deletion_start'], p['deletion_end'], 0))
        refs = p.get('references')
        if refs is None:
            refs = [dict(path=p['path'], start=p['use_start'], end=p['use_end'], replacement=p['replacement'])]
        for r in refs:
            edits[r['path']].append((r['start'], r['end'], len(r['replacement'].encode())))
    return edits


def admission_prefixes(batch, minimum=100):
    """Try whole module boundaries before a bounded split at the minimum size."""
    stops = [len(batch)]
    stops += [i for i in range(len(batch)-1, minimum-1, -1)
              if batch[i-1]['module'] != batch[i]['module']]
    if len(batch) > minimum and minimum not in stops: stops.append(minimum)
    return stops


def mapped_span(edits, path, start, end):
    rows = edits.get(path, [])
    if any(start < b and a < end for a, b, _ in rows):
        raise ValueError('span overlaps a published source edit')
    delta = sum(size - (b - a) for a, b, size in rows if b <= start)
    return start + delta, end + delta

"""Use source diagnostics to narrow a failed build, without changing certification."""
from collections import defaultdict
from pathlib import Path
import re

from .runtime import sha

_LOCATION = re.compile(r"^error:\s+(.+?\.lean):\d+:\d+:")
_COLOR = re.compile(r"\x1b\[[0-9;]*m")


def failed_files(evidence, receipt, candidate, paths):
    """Only exact project paths from the current build log can guide a retry."""
    log = evidence / receipt['log']
    if sha(log) != receipt['log_sha256']:
        raise ValueError('build log hash mismatch')
    known = set(paths)
    failed = set()
    with log.open(errors='replace') as lines:
        for line in lines:
            match = _LOCATION.match(_COLOR.sub('', line))
            if not match:
                continue
            path = Path(match[1])
            if path.is_absolute():
                try:
                    path = path.relative_to(candidate)
                except ValueError:
                    continue
            if path.as_posix() in known:
                failed.add(path.as_posix())
    return sorted(failed)


def retry_files(commands, universe, normalize, trials, attempt):
    """Return a passing selection or None to invoke normal batch splitting."""
    by_file = defaultdict(set)
    for c in commands:
        if c['id'] in universe:
            by_file[c['path']].add(c['id'])
    current = set(universe)
    for _ in range(2):
        files = trials[-1].get('failed_files', ())
        restore = {i for f in files for i in by_file.get(f, ())}
        if not current.intersection(restore):
            break
        current = normalize(current - restore)
        if attempt(current):
            return current
    return None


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

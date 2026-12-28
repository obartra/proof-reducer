"""Delete a file once nothing is left in it, and pass its imports on.

A file counts as empty when every command in it is removed and only its header,
comments and an opening `section` line remain. Each file that imported it gets
the imports that it could see through it. The build and the final checks decide.
"""
import re

from .core import Edit
from .references import masked

POLICY = 'delete-empty-files-v1'
SHELL = re.compile(rb'\s*(?:(?:@\[expose\]\s*)?(?:public\s+|noncomputable\s+|meta\s+)*section\b\s*)?')


def roots(config):
    """Modules that the Lake configuration names. Deleting their files would break a target."""
    names = set()
    for lib in config.get('lean_lib', []):
        names.update(lib.get('roots', [lib['name']]))
        names.update(g for g in lib.get('globs', []) if isinstance(g, str))
    names.update(exe.get('root', exe['name']) for exe in config.get('lean_exe', []))
    return names


def candidates(mapping, modules):
    """Modules whose commands are all known, and those commands."""
    commands, shared = {}, set()
    for c in mapping['commands']:
        if c['aliases'] != [c['module']]:
            shared.update(c['aliases'])
        commands.setdefault(c['module'], []).append(c)
    return {m: commands[m] for m in modules if m in commands and m not in shared}


def simple(headers):
    """Modules whose imports can move without a change of meaning."""
    fixed = {m for m, h in headers.items() if h['prelude'] or any(e['meta'] or e['all'] for e in h['imports'])}
    named = {e['name'] for h in headers.values() for e in h['imports'] if e['meta'] or e['all']}
    return headers.keys() - fixed - named


def empty(commands, ids, sources, headers):
    """Modules with nothing left after these removals."""
    result = set()
    for module, rows in commands.items():
        if not all(c['id'] in ids for c in rows):
            continue
        text = bytearray(masked(sources[module]))
        for c in rows:
            text[c['start']:c['end']] = b' ' * (c['end'] - c['start'])
        end = max((e['end'] for e in headers[module]['imports']), default=0)
        start = end or len(re.match(rb'\s*(?:module\b)?', text)[0])
        if SHELL.fullmatch(bytes(text[start:])):
            result.add(module)
    return result


def reconnect(gone, headers):
    """Replace each import of a deleted file with the imports that it passed on."""
    from .adapter import quote_module
    edits = []
    def behind(module, importer, seen):
        for e in headers[module]['imports']:
            # A module hides its private imports. An ordinary file sees them all.
            if headers[module]['module'] and headers[importer]['module'] and not e['exported']:
                continue
            if e['name'] not in gone:
                yield e['name']
            elif e['name'] not in seen:
                yield from behind(e['name'], importer, seen | {e['name']})
    for importer, header in headers.items():
        if importer in gone:
            continue
        have = {e['name'] for e in header['imports'] if e['name'] not in gone and (e['exported'] or not header['module'])}
        weak = {e['name'] for e in header['imports'] if e['name'] not in gone} - have
        for e in header['imports']:
            if e['name'] not in gone:
                continue
            public = e['exported'] and header['module']
            names = []
            for name in behind(e['name'], importer, {e['name']}):
                if name in have or name in weak and not public:
                    continue
                (have if public or not header['module'] else weak).add(name)
                names.append(name)
            text = '\n'.join(('public ' if public else '') + 'import ' + quote_module(n) for n in names)
            edits.append(Edit(importer, e['start'], e['end'], (), text=text))
    return edits


def plan(commands, ids, sources, headers, index):
    """Return whole-file edits and import edits for these removals."""
    gone = empty(commands, ids, sources, headers) if commands else set()
    keys = {r['module']: tuple(tuple(d['key']) for d in r['declarations']) for r in index if r['module'] in gone}
    whole = [Edit(m, 0, len(sources[m]), keys.get(m, ()), True) for m in sorted(gone)]
    return whole, reconnect(gone, headers) if gone else []

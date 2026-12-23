"""Conservative source-command categories; labels never establish gate authority."""
from collections import Counter
import hashlib
import re
from .leanlean_tokens import remove_lean_comments
from .references import closed_removals

POLICY = 'source-command-categories-v1'
CATEGORIES = ('internal', 'public_lemma', 'public_definition', 'example', 'scratch', 'unknown')
_HEAD = re.compile(r'^\s*(?P<modifiers>(?:(?:private|protected|noncomputable|unsafe|partial|public)\s+)*)'
                   r'(?P<kind>theorem|lemma|def|abbrev|opaque|inductive|structure|class|instance|example)\b')
_SCRATCH = re.compile(r'^\s*#(?:check|eval|reduce|print)\b')


def source_category(source):
    """Only an explicit private source modifier makes a removable command internal.

    A public owner's generated/private helpers do not make that whole owner
    internal. Unknown wrappers and unresolved source extents stay unknown.
    """
    text = remove_lean_comments(source.decode('utf-8'), mask_strings=True)
    match = _HEAD.match(text)
    if not match:
        return ('scratch', 'explicit diagnostic command') if _SCRATCH.match(text) else (
            'unknown', 'no ordinary declaration head; no name-pattern inference')
    modifiers = match['modifiers'].split()
    if 'private' in modifiers and 'public' not in modifiers:
        return 'internal', 'explicit private modifier on the authenticated source command'
    kind = match['kind']
    if kind == 'example':
        return 'example', 'anonymous example command'
    if kind in {'lemma', 'theorem'}:
        return 'public_lemma', 'non-private theorem or lemma command'
    return 'public_definition', 'non-private definition, instance, inductive or structure command'


def annotate(mapping, sources):
    digests = {module: hashlib.sha256(source).hexdigest() for module, source in sources.items()}
    for command in mapping['commands']:
        module = command['module']
        if command.get('source_sha256') != digests.get(module):
            raise ValueError('category source differs from authenticated command mapping')
        source = sources[module]
        start, end = command.get('member_range', (command['start'], command['end']))
        if not 0 <= start < end <= len(source):
            raise ValueError('category source-command extent is invalid')
        category, reason = source_category(source[start:end])
        command.update(category=category, category_reason=reason)
    return mapping


def counts(mapping, ids=None):
    selected = None if ids is None else set(ids)
    found = Counter(c.get('category', 'unknown') for c in mapping['commands']
                    if selected is None or c['id'] in selected)
    return {category: found[category] for category in CATEGORIES}


def limit_ids(mapping, ids, edges, only):
    if only not in {None, 'internal'}:
        raise ValueError('unsupported source-command category filter')
    ids = set(ids)
    if only is None:
        return ids
    internal = {c['id'] for c in mapping['commands'] if c.get('category') == 'internal'}
    # A filtered public caller remains kept and must restore any dependency.
    return closed_removals(ids & internal, ids, edges)


def validate_selection(mapping, ids, only, module_edits=()):
    if only not in {None, 'internal'}:
        raise ValueError('unsupported source-command category filter')
    if only is None:
        return
    if module_edits:
        raise ValueError('internal-only scope forbids whole-module removals')
    internal = {c['id'] for c in mapping['commands'] if c.get('category') == 'internal'}
    if not set(ids) <= internal:
        raise ValueError('internal-only scope contains a non-private source command')

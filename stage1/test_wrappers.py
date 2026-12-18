"""Check native command boundaries against Lean's own compiled ranges."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from . import wrappers
from .fastmap import classify
from .ilean import read
from .merged import candidate_ids
from .reference_syntax import HELPER


@unittest.skipUnless(os.getenv('PROOF_REDUCER_TEST_NATIVE') == '1', 'requires pinned Lean')
class NativeWrappers(unittest.TestCase):
    def test_context_and_ownership(self):
        text = """section
variable (x : Nat)
include x
open Nat in
omit x in
set_option pp.all true in
/-- Unicode λ -/
theorem wrapped : True := by trivial
omit x in
theorem supporting : True := wrapped
omit x in
@[simp] theorem registered : True := by trivial
omit x in
local instance localNat : Inhabited Nat := ⟨0⟩
end
"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / 'Fixture.lean'
            src.write_text(text)
            artifact = root / '.lake/build/lib/lean/Fixture.ilean'
            artifact.parent.mkdir(parents=True)
            subprocess.run(['lean', '-i', str(artifact), src.name], cwd=root, check=True)
            data = read(artifact, 'Fixture')
            index = [dict(module='Fixture', imports=[x[0] for x in data['directImports']],
                          declarations=[dict(name=n, key=n.split('.')) for n in data['decls']])]
            sources = {'Fixture': src.read_bytes()}
            mapping = classify(index, [], sources, {'Fixture': src}, root)
            commands = {c['anchors'][0]: c for c in mapping['commands']}
            wanted = wrappers.potential(mapping, sources)
            request = [dict(id=c['id'], text=src.read_bytes()[c['start']:c['end']].decode())
                       for c in commands.values() if c['id'] in wanted]
            request.append(dict(id=10000, text='include x in theorem other : True := by trivial'))
            (root / 'input.json').write_text(json.dumps(dict(modules=['Init'], commands=request)))
            subprocess.run(['lean', '--run', str(HELPER.resolve()), 'input.json', 'out.json'],
                           cwd=root, check=True)
            rows = {r['id']: r for r in json.loads((root / 'out.json').read_text())}
            self.assertEqual(rows[10000]['wrapper_chain'], [])
            c = commands['wrapped']
            row = rows[c['id']]
            self.assertEqual([n['kind'].split('.')[-1] for n in row['wrapper_chain']],
                             ['open', 'omit', 'set_option', 'declaration'])
            for change in [dict(anchors=['wrong']), dict(selection_start=0),
                           dict(declaration_start=0)]:
                self.assertIsNone(wrappers.certify({**c, **change}, src.read_bytes(), row))
            result = wrappers.promote(mapping, sources, rows, wanted)
            a, b = c['id'], commands['supporting']['id']
            self.assertEqual(set(result['parser_certified']), {a, b})
            self.assertEqual(text.encode()[c['start']:c['end']],
                             text[text.index('open Nat'):text.index('\nomit x in\ntheorem supporting')].encode())
            edges = [dict(consumer=b, producer=a, kind='compiled_term', strippable=False)]
            self.assertEqual(candidate_ids(mapping, dict(references=edges))[0], {a, b})
            edges.append(dict(consumer=None, producer=b, kind='compiled_term', strippable=False))
            self.assertEqual(candidate_ids(mapping, dict(references=edges))[0], set())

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
    def test_private_selector_and_wrapped_private_proof(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            src = root/'Fixture.lean'
            src.write_text('private theorem helper : True := trivial\n'
                           'set_option pp.all true in\nprivate theorem nested : True := helper\n'
                           'theorem target : True := trivial\n')
            artifact = root/'.lake/build/lib/lean/Fixture.ilean'
            artifact.parent.mkdir(parents=True)
            subprocess.run(['lean','-i',str(artifact),src.name],cwd=root,check=True)
            il = read(artifact,'Fixture')
            local = {json.loads(k)['c']['n'] for k in il['references']
                     if json.loads(k).get('c',{}).get('m')=='Fixture'}
            names = {n for n in local.union(il['decls']) if n.split('.')[-1] in ('helper','nested','target')}
            self.assertEqual(len(names),3)
            for n in names:
                if n.endswith('.helper'):
                    il['decls'].pop(n,None)
            from unittest.mock import patch
            index = [dict(module='Fixture',imports=[i[0] for i in il['directImports']],
                          declarations=[dict(name=n,key=n.split('.')) for n in names])]
            sources={'Fixture':src.read_bytes()}
            with patch('stage1.fastmap.read_ilean',return_value=il):
                m=classify(index,[],sources,{'Fixture':src},root,private_selectors_enabled=True)
            wanted=wrappers.potential(m,sources)
            commands=[c for c in m['commands'] if c['id'] in wanted]
            self.assertEqual(len(commands),2, m["commands"])
            request=[dict(id=c['id'],text=sources['Fixture'][c['start']:c['end']].decode())
                     for c in commands]
            (root/'request').write_text(json.dumps(dict(modules=['Init'],commands=request)))
            subprocess.run(['lean','--run',str(HELPER.resolve()),'request','response'],cwd=root,check=True)
            rows={r['id']:r for r in json.loads((root/'response').read_text())}
            for c in commands:
                self.assertIsNone(wrappers.certify(c,sources['Fixture'],{}))
                self.assertIsNone(wrappers.certify(dict(c,selection_start=0),sources['Fixture'],rows[c['id']]))
            self.assertEqual(set(wrappers.promote(m,sources,rows,wanted)['parser_certified']),wanted)
            self.assertTrue(all(c['category']=='internal' for c in commands))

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
            request.append(dict(id=10000, text='attribute [local simp] x in theorem other : True := by trivial'))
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

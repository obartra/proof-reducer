"""`variable` and `attribute` lines leave only with the code that needs them."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from .leftovers import add, binders, masked, together
from .references import fixed_point
from .shared_replay import V01

SOURCE = b'''namespace N
structure Net (S : Type) where
  n : S
section
variable {S : Type} [Inhabited S] (q : Net S)
-- variable (x : Nat)
def gone : S := q.n
end
variable (k : Nat)
include k
def kept (S : Type) : Nat := k
attribute [simp] gone
end N
'''


class LeftoverTests(unittest.TestCase):
    def test_names_in_binders(self):
        self.assertEqual(binders(b'variable {a b : Type*} [Fintype a] (h : a = b)'), ({'a', 'b', 'h'}, {'Fintype', 'a'}, False))
        self.assertEqual(binders(b'variable [inst : Fintype a] (c)'), ({'inst', 'c'}, {'Fintype', 'a'}, False))
        self.assertIsNone(binders(b'variable {a : Type'))

    def test_offsets_survive_masking(self):
        raw = '/- é∀ -/ def α := "variable" -- ⟨\nend'.encode()
        self.assertEqual(len(masked(raw)), len(raw))
        self.assertNotIn(b'variable', masked(raw))

    def test_lines_become_commands_with_the_code_that_needs_them(self):
        digest = hashlib.sha256(SOURCE).hexdigest()
        spans = [(SOURCE.index(b'structure'), SOURCE.index(b'section')), (SOURCE.index(b'def gone'), SOURCE.index(b'end\n')),
                 (SOURCE.index(b'def kept'), SOURCE.index(b'attribute'))]
        mapping = dict(edits=[], records=[], commands=[dict(id=i, module='M', aliases=['M'], path='M.lean', start=a, end=b, records=[],
                       cone_keys=[], source_sha256=digest) for i, (a, b) in enumerate(spans)])
        edges, lines = add(mapping, {'M': SOURCE})
        text = {c['id']: SOURCE[c['start']:c['end']] for c in mapping['commands'] if c['id'] in lines}
        # `Net` and `gone` are unused. `kept` is used.
        gone = {i for i, value in fixed_point({0, 1} | lines, edges).items() if value == 'A'}
        self.assertEqual([text[i] for i in sorted(gone & lines)], [b'variable {S : Type} [Inhabited S] (q : Net S)',
                                                                  b'attribute [simp] gone', b'section', b'end'])
        self.assertEqual({text[i] for i in lines - gone}, {b'variable (k : Nat)', b'include k', b'namespace N', b'end N'})
        # Text that belongs to no command keeps its scope.
        mapping['commands'] = mapping['commands'][:3]
        source = SOURCE.replace(b'-- variable (x : Nat)', b'#eval (1 : Nat)      ')
        _, lines = add(mapping, {'M': source})
        self.assertNotIn(b'section', {source[c['start']:c['end']] for c in mapping['commands'] if c['id'] in lines})

    def test_message_lines_go_and_keep_nothing(self):
        source = (b'theorem gone : True := trivial\n#print axioms gone\ntheorem kept : True := trivial\n#check kept\n'
                  b'/-- info: x -/\n#guard_msgs in\n#print axioms kept\n#eval 1\n')
        spans = [(source.index(b'theorem gone'), source.index(b'#print')), (source.index(b'theorem kept'), source.index(b'#check'))]
        mapping = dict(edits=[], records=[], commands=[dict(id=i, module='M', aliases=['M'], path='M.lean', start=a, end=b, records=[],
                       cone_keys=[], source_sha256='') for i, (a, b) in enumerate(spans)])
        edges, lines = add(mapping, {'M': source})
        self.assertEqual([source[c['start']:c['end']] for c in mapping['commands'] if c['id'] in lines],
                         [b'#print axioms gone', b'#check kept'])
        self.assertEqual({i for i, value in fixed_point({0} | lines, edges).items() if value == 'A'}, {0} | lines)

    def test_a_namespace_stays_while_kept_code_opens_it(self):
        source = b'namespace A.B\ndef x := 1\nend A.B\nopen A in\ndef y := 2\n'
        spans = [(source.index(b'def x'), source.index(b'end')), (source.index(b'open'), len(source))]
        mapping = dict(edits=[], records=[], commands=[dict(id=i, module='M', aliases=['M'], path='M.lean', start=a, end=b, records=[],
                       cone_keys=[], source_sha256='') for i, (a, b) in enumerate(spans)])
        edges, lines = add(mapping, {'M': source})
        self.assertEqual(len(lines), 2)
        removed = lambda eligible: {i for i, value in fixed_point(eligible | lines, edges).items() if value == 'A'}
        self.assertEqual(removed({0}), {0})
        self.assertEqual(removed({0, 1}), {0, 1} | lines)

    def test_an_attribute_line_needs_all_its_names_gone(self):
        edges = [dict(producer=0, consumer=9, kind='term'), dict(producer=1, consumer=9, kind='term'), dict(producer=5, consumer=9, kind='open')]
        self.assertEqual(together({0, 9}, edges, {9}), {9})
        self.assertEqual(together({0, 1, 9}, edges, {9}), set())
        self.assertEqual(together({9}, [], {9}), {9})


@unittest.skipUnless(os.getenv('PROOF_REDUCER_TEST_NATIVE') == '1', 'opt-in native pipeline')
class NativeLeftoverTests(unittest.TestCase):
    def test_lines_go_with_the_code_they_mention(self):
        from .adapter import PIN
        root = Path(tempfile.mkdtemp(prefix='leftovers-')).resolve(); source = root/'input'; source.mkdir()
        (source/'lean-toolchain').write_text(os.getenv('STAGE1_FIXTURE_PIN', PIN) + '\n')
        (source/'lakefile.toml').write_text('name = "Fixture"\ndefaultTargets = ["Fixture"]\n[[lean_lib]]\nname = "Fixture"\n')
        (source/'Fixture.lean').write_text('''universe u
structure Gone (S : Type) where
  n : S
section
variable {S : Type} (g : Gone S)
def goneUse : S := g.n
end
def goneFact : 1 + 1 = 2 := rfl
#print axioms goneFact
theorem printed : 2 + 2 = 4 := rfl
#print axioms printed
attribute [simp] goneFact
def useful (n : Nat) : Nat := n + 1
theorem useful_eq (n : Nat) : useful n = n + 1 := rfl
attribute [simp] useful_eq
namespace Spare
def spare : Nat := 3
end Spare
namespace Opened
def spare : Nat := 3
end Opened
section
variable (n : Nat) [Inhabited Nat]
open Opened in
theorem main : useful n = n + 1 := by simp
end
''')
        run = subprocess.run([sys.executable, '-B', '-m', V01, 'trim', str(source), '--target', 'main', '--out', str(root/'out'),
                              '--jobs', '1', '--memory-gib', '6', '--max-seconds', '900'], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        text = (root/'out/Fixture.lean').read_text()
        for name in ('one', 'pare', 'universe', 'printed', '#print'):
            self.assertNotIn(name, text)
        self.assertEqual((text.count('section'), text.count('namespace Opened')), (1, 1))
        for line in ('attribute [simp] useful_eq', 'variable (n : Nat) [Inhabited Nat]'):
            self.assertIn(line, text)


if __name__ == '__main__':
    unittest.main()

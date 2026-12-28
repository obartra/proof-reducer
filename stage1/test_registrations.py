"""Attributes and instances leave only with the code they are about."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from .references import opened_namespaces
from .registrations import certify, removable


def command(text, nodes=()):
    raw = text.encode()
    whole = dict(kind='Lean.Parser.Command.declaration', start=0, end=len(raw))
    start = raw.find(b'@[')
    attributes = [] if start < 0 else [dict(kind='Lean.Parser.Term.attributes', start=start, end=raw.index(b']') + 1)]
    return (dict(id=0, start=0, end=len(raw), source_sha256=hashlib.sha256(raw).hexdigest()), raw,
            dict(id=0, parsed=True, nodes=[whole, *attributes, *nodes]))


class RegistrationTests(unittest.TestCase):
    def test_only_known_attributes_on_one_declaration(self):
        for text, kind in (('@[simp] theorem a : True := .intro', 'theorem'), ('@[simp, grind =] lemma a : True := .intro', 'lemma'),
                           ('instance : Inhabited T := .mk x', 'instance'), ('structure T where\n  n : Nat\n  deriving Repr', 'structure'),
                           ('@[deprecated foo (since := "2026-01-01")] def a := 1', 'def'),
                           ('@[simp, csimp] theorem a : True := .intro', None), ('@[export f] def a := 1', None),
                           ('@[my_attribute] theorem a : True := .intro', None)):
            with self.subTest(text=text):
                self.assertEqual(certify(*command(text)), kind)
        self.assertIsNone(certify(*command('def a := 1', [dict(kind='Lean.Parser.Command.declaration', start=3, end=9)])))

    def test_a_lemma_needs_a_removable_subject(self):
        mapping = dict(commands=[dict(id=0, kind='structure'), dict(id=1, kind='theorem'), dict(id=2, kind='def'),
                                 dict(id=3, kind='theorem'), dict(id=4, kind='theorem'), dict(id=5, kind='instance')])
        edges = [dict(producer=0, consumer=1), dict(producer=2, consumer=3), dict(producer=0, consumer=5), dict(producer=2, consumer=99)]
        # 1 and 5 are about the unused structure 0. 3 is about 2, which kept code
        # uses. 4 is about nothing in the project, so any proof could rely on it.
        self.assertEqual(removable(mapping, range(6), edges, {1, 3, 4, 5}), {0, 1, 5})
        # Kept code that uses the instance keeps the structure too.
        self.assertEqual(removable(mapping, range(6), [*edges, dict(producer=5, consumer=99)], {1, 3, 4, 5}), set())

    def test_namespaces_that_a_file_opens(self):
        opened, exported = opened_namespaces(b'namespace A.B\nopen C (x)\n-- open D\ntheorem t : True := by\n  open E in trivial\nexport F (y)\n')
        self.assertTrue({'A', 'B', 'C', 'E', 'F'} <= opened)
        self.assertNotIn('D', opened)
        self.assertTrue('F' in exported and 'A' not in exported)


@unittest.skipUnless(os.getenv('PROOF_REDUCER_TEST_NATIVE') == '1', 'opt-in native pipeline')
class NativeRegistrationTests(unittest.TestCase):
    def test_unused_types_go_with_their_lemmas_and_instances(self):
        from .adapter import PIN
        root = Path(tempfile.mkdtemp(prefix='registrations-')).resolve(); source = root/'input'; source.mkdir()
        (source/'lean-toolchain').write_text(os.getenv('STAGE1_FIXTURE_PIN', PIN) + '\n')
        (source/'lakefile.toml').write_text('name = "Fixture"\ndefaultTargets = ["Fixture"]\n[[lean_lib]]\nname = "Fixture"\n')
        (source/'Fixture.lean').write_text('''structure Used where
  n : Nat
structure Tau where
  n : Nat
  deriving DecidableEq, Repr
def foo (t : Tau) : Nat := t.n
@[simp] theorem foo_eq (t : Tau) : foo t = t.n := rfl
instance : Inhabited Tau := ⟨⟨0⟩⟩
def used (u : Used) : Nat := u.n + 1
@[simp] theorem used_eq (u : Used) : used u = u.n + 1 := rfl
@[simp] theorem nat_fact (n : Nat) : n - n = 0 := by omega
theorem main (u : Used) : used u = u.n + 1 := by simp
''')
        run = subprocess.run([sys.executable, '-B', '-m', 'stage1.v01', 'trim', str(source), '--target', 'main', '--out', str(root/'out'),
                              '--jobs', '1', '--memory-gib', '6', '--max-seconds', '900'], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        text = (root/'out/Fixture.lean').read_text()
        for name in ('Tau', 'foo'):
            self.assertNotIn(name, text)
        for name in ('Used', 'used_eq', 'nat_fact', 'main'):
            self.assertIn(name, text)


if __name__ == '__main__':
    unittest.main()

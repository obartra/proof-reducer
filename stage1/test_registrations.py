"""Attributes and instances leave only with the code they are about."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from .core import original_offsets
from .references import opened_namespaces, tokens, typed_name
from .registrations import certify, removable, traceless
from .shared_replay import V01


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

    def test_declarations_that_leave_no_trace_in_a_proof(self):
        for kind, text, expected in (('theorem', 'theorem a (h : x = y := rfl) : p := by simp [h]', False), ('theorem', '@[simp] theorem a : f 0 = 1 := rfl', True),
                                     ('lemma', 'lemma a : p ↔ q := Iff.rfl', True), ('theorem', 'theorem a : p := by\n  intro x; rfl', True),
                                     ('theorem', 'theorem a : p := b', True), ('theorem', 'theorem a : p := by omega', False), ('theorem', 'theorem a : Nat → p\n  | 0 => h', True),
                                     ('instance', 'instance : Inhabited T := ⟨x⟩', False), ('instance', 'instance : CoeFun T F := ⟨x⟩', True),
                                     ('def', '@[simp] def a := f x y', True)):
            with self.subTest(text=text):
                self.assertEqual(traceless(kind, text.encode()), expected)

    def test_a_lemma_needs_a_removable_subject(self):
        mapping = dict(commands=[dict(id=0, kind='structure'), dict(id=1, kind='theorem'), dict(id=2, kind='def'),
                                 dict(id=3, kind='theorem'), dict(id=4, kind='theorem'), dict(id=5, kind='instance')])
        edges = [dict(producer=0, consumer=1), dict(producer=2, consumer=3), dict(producer=0, consumer=5), dict(producer=2, consumer=99)]
        # 1 and 5 are about the unused structure 0. 3 is about 2, which kept code
        # uses. 4 is about nothing in the project, so any proof could rely on it.
        self.assertEqual(removable(mapping, range(6), edges, {1, 3, 4, 5}), {0, 1, 5})
        # Kept code that uses the instance keeps the structure too.
        self.assertEqual(removable(mapping, range(6), [*edges, dict(producer=5, consumer=99)], {1, 3, 4, 5}), set())

    def test_names_whose_namespace_comes_from_a_type(self):
        for text, expected in ((b'(f x).y', True), (b'{ y := 0 }', True), (b'{ a with y := 0 }', True), (b'where\n  x := 1\n  y := 0', True),
                               (b'{ x := 1, y := 0 }', True), (b'let y := 0', False), (b'f (y := 0)', False),
                               (b'have h : 0 < 2 * y := by', False), (b'theorem t : y := h', False), (b'f y', False)):
            with self.subTest(text=text):
                found = tokens(text)
                k = max(i for i, t in enumerate(found) if t[0] == 'y')
                self.assertEqual(typed_name(text, found, k), expected)

    def test_parser_offsets_with_windows_line_endings(self):
        raw = 'omit [T] in\r\ntheorem é :\r\n  P := h\r\n-- end'.encode()
        lean = raw.replace(b'\r\n', b'\n')
        for word in (b'omit', b'theorem', b'P', b'h\r'):
            found = lean.index(word.strip(b'\r')) if word != b'h\r' else lean.index(b'h\n')
            row = original_offsets(dict(id=7, nodes=[dict(kind='x', start=found, end=found + 1)], mutual_members=[[0, len(lean)]]), raw)
            self.assertEqual(row['nodes'][0]['start'], raw.index(word))
            self.assertEqual((row['id'], row['mutual_members']), (7, [[0, len(raw)]]))
        self.assertEqual(original_offsets(dict(start=3), b'a\nbcd'), dict(start=3))

    def test_namespaces_that_a_file_opens(self):
        text = b"""namespace A.B
open C (x)
-- open D
theorem t : True := by
  open E in trivial
end A.B
export F (y)
section S
open G
end S
namespace H
end H
"""
        opened, exported = opened_namespaces(text)
        at = lambda word: opened(text.index(word))
        self.assertEqual(at(b'trivial'), {'A', 'B', 'C', 'E', 'x', 'in', 'trivial'})
        self.assertFalse({'A', 'B', 'C', 'E'} & at(b'section'))
        self.assertTrue('G' in at(b'\nend S') and 'G' not in at(b'namespace H'))
        self.assertIn('F', at(b'\nend H'))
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
variable (z : Nat) in
@[simp] theorem foo_eq (t : Tau) : foo t = t.n := rfl
instance : Inhabited Tau := ⟨⟨0⟩⟩
namespace Tau
theorem small : True := .intro
end Tau
def used (u : Used) : Nat := u.n + 1
@[simp] theorem used_eq (u : Used) : used u = u.n + 1 := rfl
@[simp] theorem nat_fact (n : Nat) : n - n = 0 := by omega
theorem main (u : Used) : used u = u.n + 1 := by simp
''')
        run = subprocess.run([sys.executable, '-B', '-m', V01, 'trim', str(source), '--target', 'main', '--out', str(root/'out'),
                              '--jobs', '1', '--memory-gib', '6', '--max-seconds', '900'], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        text = (root/'out/Fixture.lean').read_text()
        for name in ('Tau', 'foo'):
            self.assertNotIn(name, text)
        # `simp` would name `nat_fact` in the proof. It can use `used_eq` silently.
        self.assertNotIn('nat_fact', text)
        for name in ('Used', 'used_eq', 'main'):
            self.assertIn(name, text)


if __name__ == '__main__':
    unittest.main()

"""Boundary cases affecting measured proof size; alpha samples are checked by finish.py."""
import unittest
from stage2.analyze import bodypart
class Boundaries(unittest.TestCase):
 def test_default_argument(self):
  self.assertEqual(bodypart('theorem foo (x : Nat := 3) : x = x := by rfl')[0],' by rfl')
 def test_let_in_statement(self):
  self.assertEqual(bodypart('theorem foo : let x := 3; x = x := by rfl')[0],' by rfl')
 def test_unicode(self):
  self.assertEqual(bodypart('theorem α : True := by trivial')[0],' by trivial')
 def test_proof_local_let(self):
  self.assertEqual(bodypart('def foo : Nat := by let x := 3; exact x')[0],' by let x := 3; exact x')
if __name__=='__main__':unittest.main()

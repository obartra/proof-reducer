import unittest
from .archive_namespaces import open_names,declared_namespaces,retain_namespace_providers

class NamespaceFixtures(unittest.TestCase):
    def test_multiline_open_from_aborted_B_is_not_dropped(self):
        self.assertEqual(open_names(b'open GlobalTheory.DZero\n  GlobalTheory.DZeroHecke\n\nnamespace Other\n'),['GlobalTheory.DZero','GlobalTheory.DZeroHecke'])
    def test_namespace_open_missing_from_ilean_requires_owner(self):
        self.assertEqual(open_names(b'open NumberField GlobalTheory.LocalDivisor\n'),['GlobalTheory.LocalDivisor','NumberField'])
        self.assertEqual(retain_namespace_providers({'OrdNonnegOfIsIntegral'},{'OrdNonnegOfIsIntegral'}),'OrdNonnegOfIsIntegral')
    def test_surviving_provider_avoids_unnecessary_restore(self):
        self.assertIsNone(retain_namespace_providers({'A'},{'A','B'}))
    def test_comments_strings_and_scoped_do_not_invent_namespace_refs(self):
        self.assertEqual(open_names(b'-- open Missing\nopen scoped Classical\ndef s := "open Fake"\nopen Real in\n'),['Real'])
    def test_nested_namespace_and_section(self):
        self.assertEqual(declared_namespaces(b'namespace GlobalTheory\nsection S\nnamespace LocalDivisor\nend\nend\nend\n'),{'GlobalTheory','GlobalTheory.LocalDivisor'})

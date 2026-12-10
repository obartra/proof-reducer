import json
import unittest
import tempfile
from pathlib import Path
from .runtime import sha
from .archive_source_refs import reference_edges, safe_cut

class SourceReferenceFixtures(unittest.TestCase):
    def test_direct_term_and_tactic_references_share_compiled_identity(self):
        data=json.dumps(dict(module='Kept',references={json.dumps(dict(c=dict(m='Drop',n='foo'))):dict(usages=[[1,0,1,3,'kept']])})).encode()
        self.assertEqual(set(reference_edges(data,'Kept')),{'Drop'})
        self.assertEqual(safe_cut({'Kept','Drop'},{'Drop'},{'Kept':{'Drop'}})[0],set())

    def test_transitive_retention_and_deletable_cycle(self):
        modules={'K','A','B','C','D'}
        cut,reasons=safe_cut(modules,modules-{'K'},{'K':{'A'},'A':{'B'},'C':{'D'},'D':{'C'}})
        self.assertEqual(cut,{'C','D'})
        self.assertEqual(reasons,{'A':'K','B':'A'})

    def test_definition_without_usage_is_not_a_reference(self):
        data=json.dumps(dict(module='M',references={json.dumps(dict(c=dict(m='N',n='x'))):dict(usages=[])})).encode()
        self.assertEqual(reference_edges(data,'M'),{})

    def test_wrong_identity_fails(self):
        with self.assertRaises(ValueError):reference_edges(b'{"module":"Other"}','M')

    def test_publication_requires_hash_bound_safe_reference_gate(self):
        from .archive_job import source_reference_admitted
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);(root/'plan.json').write_text('{}')
            gate=root/'gate.json';cfg=dict(records=str(root),source_reference_gate=str(gate))
            self.assertFalse(source_reference_admitted(cfg))
            for passed,digest,expected in [(False,sha(root/'plan.json'),False),(True,'wrong',False),(True,sha(root/'plan.json'),True)]:
                gate.write_text(json.dumps(dict(passed=passed,plan_sha256=digest)))
                self.assertEqual(source_reference_admitted(cfg),expected)

    def test_vnode_guard_reproduces_full_table_failure(self):
        from .archive_scheduler import vnode_admitted,vnode_capacity
        from unittest.mock import patch
        self.assertFalse(vnode_admitted(0,157676))
        self.assertFalse(vnode_admitted(200000,157676))
        self.assertTrue(vnode_admitted(400000,157676))
        with patch('stage1.archive_scheduler.subprocess.check_output',return_value='524288\n312061\n280364\n'):
            self.assertEqual(vnode_capacity()['free'],492591)

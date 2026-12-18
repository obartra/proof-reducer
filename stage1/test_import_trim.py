import unittest

from .import_trim import propose


class ImportPlanner(unittest.TestCase):
    def setUp(self):
        self.headers, self.index, self.sources = {}, [], {}
        for m, children in [('A', []), ('B', ['A']), ('C', ['B', 'A']),
                            ('D', ['C', 'B', 'A']), ('E', ['A', 'B'])]:
            data = b''
            entries = []
            for child in children:
                start = len(data)
                data += b'import ' + child.encode() + b'\n'
                entries.append(dict(name=child, start=start, end=len(data)-1,
                                    exported=True, meta=False, all=False))
            self.sources[m] = data
            self.headers[m] = dict(module=False, prelude=False, imports=entries)
            self.index.append(dict(module=m, imports=['Init', 'Init', *children]))

    def plan(self):
        return {(x['module'], x['name']): x['witness']
                for x in propose(self.headers, self.index, self.sources)}

    def test_transitive_witness_uses_only_retained_edges(self):
        self.assertEqual(self.plan(), {('C', 'A'): ['C', 'B', 'A'],
                                      ('D', 'B'): ['D', 'C', 'B'],
                                      ('D', 'A'): ['D', 'C', 'B', 'A']})

    def test_visibility_and_modes(self):
        edge = self.headers['B']['imports'][0]
        for key in ['meta', 'all', 'exported']:
            edge[key] = not edge[key]
            self.assertNotIn(('C', 'A'), self.plan())
            edge[key] = not edge[key]
        self.headers['B']['module'] = True
        self.assertNotIn(('C', 'A'), self.plan())

    def test_mismatch_or_unknown_dependency(self):
        self.index[1]['imports'].append('Extra')
        self.assertNotIn(('C', 'A'), self.plan())
        self.index[1]['imports'].pop()
        del self.headers['A']
        self.assertNotIn(('C', 'A'), self.plan())

    def test_comment_and_prelude(self):
        self.sources['C'] = self.sources['C'].rstrip() + b' -- keep\n'
        self.assertNotIn(('C', 'A'), self.plan())
        self.headers['D']['prelude'] = True
        self.assertNotIn(('D', 'A'), self.plan())

    def test_public_imports(self):
        for m, h in self.headers.items():
            h['module'] = True
            self.sources[m] = self.sources[m].replace(b'import', b'public import')
            for i, edge in enumerate(h['imports']):
                edge['start'] += 7*i
                edge['end'] += 7*(i+1)
        self.assertEqual(len(self.plan()), 3)

    def test_batch_surviving_order_and_coverage(self):
        from .import_trim import plan_batch, verify_batch
        batch = plan_batch(self.headers, self.index, self.sources)
        self.assertEqual((batch['explicit_before'], batch['explicit_after']), (8, 5))
        actual = [dict(module=m, imports=list(edges)) for m, edges in batch['expected'].items()]
        self.assertEqual(actual[3]['imports'], ['Init', 'Init', 'C'])
        verify_batch(batch, actual)
        for invalid in (self.index, actual[:-1], actual + actual[:1]):
            with self.assertRaises(ValueError):
                verify_batch(batch, invalid)
        actual[4]['imports'][-2:] = ['B', 'A']
        with self.assertRaises(ValueError):
            verify_batch(batch, actual)

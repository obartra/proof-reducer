"""A complete block can be deleted only as a single selection."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from . import mutual
from .core import overlay
from .merged import edits_for
from .reference_syntax import HELPER
from .references import closed_removals
from .shared_replay import V01


def fixture():
    members = [b'theorem leftUnused : True := trivial', b'theorem rightUnused : True := trivial']
    source = b'-- mutual in a comment\nmutual\n  ' + b'\n  '.join(members) + b'\nend\ntheorem target : True := trivial\n'
    commands, edits = [], []
    for i, member in enumerate(members):
        start = source.index(member)
        span = dict(module='Fixture', start=start, end=start+len(member))
        commands.append(dict(span, id=i, aliases=['Fixture']))
        edits.append(dict(span, keys=[[str(i)]], whole=False))
    mapping = dict(commands=commands, edits=edits)
    blocks, queries = mutual.requests(mapping, {'Fixture': source})
    return source, mapping, blocks, queries


class MutualTests(unittest.TestCase):
    def test_unverified_block_restores_dependencies(self):
        _, _, blocks, _ = fixture()
        self.assertEqual(mutual.protect(blocks, {}, {0, 1, 2},
                         [dict(consumer=1, producer=2)]), (set(), []))

    def test_partial_profile_keeps_both(self):
        _, mapping, blocks, _ = fixture()
        group = next(iter(blocks.values()))[:3]
        ids, _ = mutual.bind(mapping, [group], {0}, [])
        self.assertEqual(ids, set())

    def test_restore_together_after_failed_build(self):
        _, mapping, blocks, _ = fixture()
        ids, edges = mutual.bind(mapping, [next(iter(blocks.values()))[:3]], {0, 1}, [])
        self.assertEqual(closed_removals({0}, ids, edges), set())

    @unittest.skipUnless(os.getenv('PROOF_REDUCER_TEST_NATIVE') == '1', 'requires pinned Lean')
    def test_native_all_unused_and_protected_member(self):
        source, mapping, blocks, queries = fixture()
        self.assertEqual(len(queries), 1)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            def build(raw):
                (root/'Fixture.lean').write_bytes(raw)
                subprocess.run(['lean', '-j1', 'Fixture.lean'], cwd=root, check=True)
            build(source)
            (root/'request').write_text(json.dumps(dict(modules=['Init'], commands=queries)))
            subprocess.run(['lean', '-j1', '--run', str(HELPER.resolve()), 'request', 'output'],
                           cwd=root, check=True)
            syntax = {r['id']:r for r in json.loads((root/'output').read_text())}
            held, _ = mutual.protect(blocks, syntax, {0}, [])
            self.assertFalse(held)
            self.assertEqual(overlay(source, edits_for(mapping, held)), source)
            chosen, groups = mutual.protect(blocks, syntax, {0, 1}, [])
            chosen, _ = mutual.bind(mapping, groups, chosen, [])
            reduced = overlay(source, edits_for(mapping, chosen))
            self.assertEqual(reduced, b'-- mutual in a comment\ntheorem target : True := trivial\n')
            build(reduced)

    @unittest.skipUnless(os.getenv('PROOF_REDUCER_TEST_NATIVE') == '1', 'requires pinned Lean')
    def test_report_and_trim_agree_on_whole_blocks(self):
        import sys
        from .adapter import PIN
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root/'input'
            source.mkdir()
            (source/'lean-toolchain').write_text(os.getenv('STAGE1_FIXTURE_PIN', PIN)+'\n')
            (source/'lakefile.toml').write_text(
                'name="Fixture"\ndefaultTargets=["Fixture"]\n[[lean_lib]]\nname="Fixture"\n')
            unused = 'mutual\n  theorem goneA : True := trivial\n  theorem goneB : True := trivial\nend\n'
            kept = 'mutual\n  theorem keptA : True := trivial\n  theorem keptB : True := trivial\nend\n'
            (source/'Fixture.lean').write_text(unused+kept+'theorem target : True := keptA\n')
            for action in ['update', 'build']:
                subprocess.run(['lake', action], cwd=source, check=True)
            for mode, flag in [('report', '--fast'), ('trim', '--merged')]:
                dest = root/mode
                subprocess.run([sys.executable, '-B', '-m', V01, mode, str(source),
                                '--target', 'target', '--out', str(dest), flag, '--jobs', '1',
                                '--memory-gib', '8', '--max-seconds', '900'], check=True)
                result = json.loads((dest/'report.json').read_text())
                if mode == 'report':
                    names = {n for row in result['removable_declarations'] for n in row['names']}
                    self.assertEqual(names, {'goneA', 'goneB'})
                else:
                    self.assertEqual(result['gate_tier'], 'kernel')
                    reduced = (dest/'Fixture.lean').read_text()
                    self.assertIn(kept, reduced)
                    self.assertEqual(reduced.count('mutual'), 1)
                    self.assertNotIn('gone', reduced)

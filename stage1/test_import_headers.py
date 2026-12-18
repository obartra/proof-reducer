"""Import boundaries come from Lean's parser, including import modifiers."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


@unittest.skipUnless(os.getenv('PROOF_REDUCER_TEST_NATIVE') == '1', 'requires pinned Lean')
class NativeImportHeaders(unittest.TestCase):
    def test_headers(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            examples = [
                '/- λ -/\nmodule\npublic import A\nmeta import B\nimport all C\n'
                '-- import Ignored\ntheorem t : True := by trivial\n',
                'import X.Y\nimport A -- keep this comment\n',
                'prelude\nimport Init.Prelude\n',
                'def empty := "import Foo"\n',
            ]
            files = []
            for i, text in enumerate(examples):
                src = root / f'Fixture{i}.lean'
                src.write_bytes(text.encode())
                files.append(src.name)
            (root / 'request.json').write_text(json.dumps(files))
            helper = Path(__file__).with_name('ImportHeaders.lean').resolve()
            subprocess.run(['lean', '--run', str(helper), 'request.json', 'output.json'],
                           cwd=root, check=True)
            rows = json.loads((root / 'output.json').read_text())
            self.assertEqual([r['file'] for r in rows], files)
            self.assertEqual([r['module'] for r in rows], [True, False, False, False])
            self.assertEqual([r['prelude'] for r in rows], [False, False, True, False])
            self.assertEqual([[text.encode()[i['start']:i['end']].decode()
                               for i in row['imports']] for text, row in zip(examples, rows)],
                             [['public import A', 'meta import B', 'import all C'],
                              ['import X.Y', 'import A'], ['import Init.Prelude'], []])
            self.assertEqual([(i['name'], i['exported'], i['meta'], i['all'])
                              for i in rows[0]['imports']],
                             [('A', True, False, False), ('B', False, True, False),
                              ('C', False, False, True)])

import gzip
import importlib.util
from pathlib import Path
import unittest

spec=importlib.util.spec_from_file_location('release_export',Path(__file__).parent.parent/'scripts/export_release.py')
release=importlib.util.module_from_spec(spec);spec.loader.exec_module(release)

class ReleaseExportFixtures(unittest.TestCase):
    def test_nested_compressed_evidence_is_scanned_as_text(self):
        import json
        fixture=json.dumps(dict(path='/'+ 'Users/'+ 'example/run',token='ghp_'+ 'abcdefghijklmnopqrstuvwxyz012345')).encode()
        raw=gzip.compress(gzip.compress(fixture))
        text,layers=release.unpack(raw);self.assertEqual(layers,2)
        clean,counts=release.sanitize(text.decode(),[])
        self.assertNotIn('/Users/',clean);self.assertNotIn('ghp_',clean)
        self.assertEqual(counts['secret'],1);self.assertEqual(counts['personal_path'],1)

    def test_redaction_preserves_json_and_no_private_value_in_findings(self):
        import json
        text='{"email":"REDACTED_EMAIL","access_token":"REDACTED_CREDENTIAL","branch":"excluded-test-ref"}'
        clean,counts=release.sanitize(text,['excluded-test-ref']);data=json.loads(clean)
        self.assertEqual(data['access_token'],'REDACTED_CREDENTIAL');self.assertEqual(data['email'],'REDACTED_EMAIL')
        self.assertNotIn('excluded-test-ref',clean);self.assertEqual(counts['excluded_reference'],1)

    def test_readme_uses_published_s2_and_separates_archive_tiers(self):
        files={'docs/STAGE1-RESULTS.md':b'| Project | Lines |\n|---|---|\n| P | 2 |\n',
               'docs/STAGE2-MEASURE.md':b'| Old | Estimate |\n|---|---|\n| P | 99 |\n\n| Cumulative published S2 | Commands |\n|---|---|\n| P | 3 |\n',
               'docs/STAGE1-RH-ARCHIVE-2026-12-10.md':b'| Tier | Modules removed |\n|---|---|\n| rebuilt-kernel | 5 |\n'}
        text=release.readme(files,dict(checked_modules=7244,required_modules=146440,observed_utc='2026-12-09T15:36:24Z'))
        self.assertIn('| P | 3 |',text);self.assertNotIn('| P | 99 |',text)
        self.assertIn('rebuilt-kernel | 5',text);self.assertIn('not accepted kernel assurance',text)
        self.assertIn('7244/146440',text);self.assertIn('pinned upstream build',text)
        self.assertIn('Nonvanishing and readable GRH results are at the accepted kernel tier',text)
        files['README.md']=b'# proof-reducer v0.1\n\nproof-reducer trim PROJECT --target Name --out DIR\n'
        self.assertTrue(release.readme(files).startswith('# proof-reducer v0.1'))
        self.assertIn('proof-reducer trim PROJECT',release.readme(files))

    def test_scanner_does_not_rewrite_its_own_patterns(self):
        import ast
        source=Path(release.__file__).read_text();clean,_=release.sanitize(source,[])
        ast.parse(clean)
        self.assertIn("/Users/[A-Za-z0-9._-]+",clean)

    def test_portable_code_keeps_absolute_external_alias_detection(self):
        import os
        from unittest.mock import patch
        volume='/'+ 'Volumes/'+ 'Example'
        source=f"from pathlib import Path\nexpected=Path({(volume+'/stage1-runs')!r})\nexternal={volume!r}\n"
        clean,count=release.portable_python(source);self.assertEqual(count,2)
        for env in ({},{'STAGE1_EXTERNAL_VOLUME':'/external/test-drive'}):
            with patch.dict(os.environ,env,clear=True):
                scope={};exec(clean,scope)
                self.assertTrue(scope['expected'].is_absolute());self.assertEqual(scope['expected'].parent,Path(scope['external']))

    def test_job_identifiers_are_not_api_keys_and_approval_text_is_not_auth(self):
        text='task-'+('archive-'*5)
        clean,counts=release.sanitize(text,[]);self.assertEqual(clean,text);self.assertNotIn('secret',counts)
        approval='{"authorization":"approved stopped scratch cleanup"}'
        self.assertEqual(release.sanitize(approval,[])[0],approval)

    def test_embedded_receipt_paths_remain_resolvable_and_fstrings_compile(self):
        import os
        from unittest.mock import patch
        volume='/'+ 'Volumes/'+ 'Example'
        source=f"receipt='Built {volume}/cache/X.lean'\nprefix={volume!r}\nname='X'\nformatted=f'{volume}/{{name}}'\n"
        clean,_=release.portable_python(source)
        with patch.dict(os.environ,STAGE1_EXTERNAL_VOLUME='/external/test'):
            scope={};exec(clean,scope)
        self.assertEqual(scope['receipt'],'Built /external/test/cache/X.lean')
        self.assertEqual(scope['prefix'],'/external/test');self.assertEqual(scope['formatted'],'/external/test/X')

if __name__=='__main__':unittest.main()

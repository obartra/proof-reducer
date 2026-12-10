"""Portable native reader/folding controls; run serially with each pinned Lean."""
import json,os,pathlib,shutil,tempfile,unittest
from stage1.runtime import Runner,MIN_FREE,atomic,CommandFailed
from stage2.context_controls import BEFORE,AFTER,expected
from stage2.alias_controls import BEFORE as ALIAS_BEFORE,AFTER as ALIAS_AFTER
from stage2.test_folding import fixture
R=pathlib.Path(__file__).resolve().parents[1]

@unittest.skipUnless(os.environ.get('STAGE2_TEST_NATIVE')=='1','native controls need an explicitly selected pinned Lean')
class NativeFixtures(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.previous=dict(os.environ);cls.root=pathlib.Path(tempfile.mkdtemp(prefix='stage2-native-',dir=os.environ.get('STAGE2_NATIVE_OUT'))).resolve();(cls.root/'evidence').mkdir();cls.runner=Runner(cls.root/'evidence',600,minimum_free=MIN_FREE)
  lean=shutil.which('lean');assert lean,'select pinned Lean on PATH'
  cls.bin=pathlib.Path(lean).resolve().parent;cls.tool=cls.bin.parent
  os.environ['LEAN_SYSROOT']=str(cls.tool);os.environ['LEAN_NUM_THREADS']='2';os.environ.pop('ELAN_TOOLCHAIN',None)
  cache=cls.root/'helper';cache.mkdir();(cache/'ProofReducer').mkdir();os.environ['LEAN_PATH']=str(cache)+':'+str(cls.tool/'lib/lean')
  cls.runner.admit('native-controls-growth',cls.root,512*1024**2,basis='standalone helper and Init-only fixtures')
  version=cls.root/'version.txt';cls.runner.run('version',[str(cls.bin/'lean'),'--version'],R,output=version)
  assert any(v in version.read_text()for v in('4.34.1','4.35.0')),version.read_text()
  supplied=os.environ.get('STAGE2_NATIVE_READER')
  if supplied:cls.reader=pathlib.Path(supplied)
  else:
   cls.runner.run('compile-normalize',[str(cls.bin/'lean'),'--root=stage2/vendor','-o',str(cache/'ProofReducer/Normalize.olean'),'-c',str(cache/'Normalize.c'),'stage2/vendor/ProofReducer/Normalize.lean'],R)
   cls.runner.run('compile-reader',[str(cls.bin/'lean'),'--root=stage2','-o',str(cache/'Reader.olean'),'-c',str(cache/'Reader.c'),'stage2/Reader.lean'],R)
   cls.reader=cache/'reader';cls.runner.run('link-reader',[str(cls.bin/'leanc'),'-O2',str(cache/'Reader.c'),str(cache/'Normalize.c'),'-o',str(cls.reader)],R)
  print('Native S2 receipts retained:',cls.root,flush=True)
 @classmethod
 def tearDownClass(cls):os.environ.clear();os.environ.update(cls.previous)
 def compile(self,label,text):
  folder=self.root/label;folder.mkdir();source=folder/'F.lean';source.write_text(text)
  self.runner.run('compile-fixture',[str(self.bin/'lean'),'--root='+str(folder),'-o',str(folder/'F.olean'),str(source)],folder)
  old=os.environ['LEAN_PATH'];os.environ['LEAN_PATH']=str(folder)+':'+old
  try:self.runner.run('fresh-fixture-kernel',[str(self.bin/'leanchecker'),'--fresh','F'],folder)
  finally:os.environ['LEAN_PATH']=old
  return folder/'F.olean'
 def request(self,label,before,after,names,aliases=()):
  request=self.root/(label+'-request.json');atomic(request,dict(modules=[dict(module='F',olean=str(after),other_olean=str(before),names=names)],raw=False,selected_only=True,metadata_only=True,alias_bindings=aliases))
  output=self.root/(label+'.jsonl');self.runner.run('reader-control',[str(self.reader),str(request)],self.root,output=output)
  return {r['name']:r for r in map(json.loads,output.read_text().splitlines())if'name'in r}
 def test_binder_annotations_alpha_names_statements_and_universe_order(self):
  before=self.compile('contexts-before',BEFORE);after=self.compile('contexts-after',AFTER)
  rows=self.request('contexts',before,after,['ContextFixture.'+n for n in expected])
  self.assertEqual(set(rows),{'ContextFixture.'+n for n in expected})
  for name,wanted in expected.items():
   row=rows['ContextFixture.'+name];self.assertEqual(row['context_policy'],'structural-alpha-binder-annotations-v1');self.assertEqual(row['context_equal'],wanted,name)
 def test_identity_alias_and_body_binder_universe_rejections(self):
  before=self.compile('aliases-before',ALIAS_BEFORE);after=self.compile('aliases-after',ALIAS_AFTER)
  for name,target,valid in [('alias','target',True),('badBody','target',False),('badBinder','target',False),('polyAlias','polyTarget',False)]:
   binding=dict(name='AliasFixture.'+name,target='AliasFixture.'+target,olean=str(before),target_olean=str(before))
   if valid:
    rows=self.request(name,before,after,['AliasFixture.user'],[binding]);self.assertTrue(rows['AliasFixture.user']['context_equal'])
   else:
    with self.assertRaises(CommandFailed)as failure:self.request(name,before,after,['AliasFixture.user'],[binding])
    log=(self.root/'evidence'/failure.exception.receipt['log']).read_text();self.assertIn('uncertified computational alias body'if name=='badBody'else'uncertified computational alias interface',log)
 def test_rendered_folds_stock_kernel(self):
  folder=self.root/'folds';folder.mkdir();fixture(folder)
  old=os.environ['LEAN_PATH'];os.environ['LEAN_PATH']=str(folder)+':'+old
  try:
   for source in sorted(folder.glob('*.lean')):
    self.runner.run('compile-fold',[str(self.bin/'lean'),'--root='+str(folder),'-o',str(source.with_suffix('.olean')),str(source)],folder)
    self.runner.run('fresh-fold-kernel',[str(self.bin/'leanchecker'),'--fresh',source.stem],folder)
  finally:os.environ['LEAN_PATH']=old
if __name__=='__main__':unittest.main()

"""Portable native reader/folding controls; run serially with each pinned Lean."""
import json,os,pathlib,shutil,tempfile,unittest,gzip,copy,signal
from types import SimpleNamespace
from unittest.mock import patch
from stage1.runtime import Runner,MIN_FREE,atomic,CommandFailed
from stage2.context_controls import BEFORE,AFTER,expected
from stage2.alias_controls import BEFORE as ALIAS_BEFORE,AFTER as ALIAS_AFTER
from stage2.test_folding import fixture
R=pathlib.Path(__file__).resolve().parents[1]

@unittest.skipUnless(os.environ.get('STAGE2_TEST_NATIVE')=='1','native controls need an explicitly selected pinned Lean')
class NativeFixtures(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.previous=dict(os.environ);cls.root=pathlib.Path(tempfile.mkdtemp(prefix='stage2-native-',dir=os.environ.get('STAGE2_NATIVE_OUT'))).resolve();(cls.root/'evidence').mkdir();cls.runner=Runner(cls.root/'evidence',2400,minimum_free=MIN_FREE);cls.previous_signal=signal.getsignal(signal.SIGTERM);signal.signal(signal.SIGTERM,cls.runner.stop)
  lean=shutil.which('lean');assert lean,'select pinned Lean on PATH'
  cls.bin=pathlib.Path(lean).resolve().parent;cls.tool=cls.bin.parent
  os.environ['LEAN_SYSROOT']=str(cls.tool);os.environ['LEAN_NUM_THREADS']='2';os.environ.pop('ELAN_TOOLCHAIN',None)
  cache=cls.root/'helper';cache.mkdir();(cache/'ProofReducer').mkdir();os.environ['LEAN_PATH']=str(cache)+':'+str(cls.tool/'lib/lean')
  cls.runner.admit('native-controls-growth',cls.root,512*1024**2,basis='standalone helper and Init-only fixtures')
  version=cls.root/'version.txt';cls.runner.run('version',[str(cls.bin/'lean'),'--version'],cls.root,output=version)
  assert any(v in version.read_text()for v in('4.34.1','4.35.0')),version.read_text()
  supplied=os.environ.get('STAGE2_NATIVE_READER')
  if supplied:cls.reader=pathlib.Path(supplied)
  else:
   cls.runner.run('compile-normalize',[str(cls.bin/'lean'),'--root=stage2/vendor','-o',str(cache/'ProofReducer/Normalize.olean'),'-c',str(cache/'Normalize.c'),'stage2/vendor/ProofReducer/Normalize.lean'],R)
   cls.runner.run('compile-reader',[str(cls.bin/'lean'),'--root=stage2','-o',str(cache/'Reader.olean'),'-c',str(cache/'Reader.c'),'stage2/Reader.lean'],R)
   cls.reader=cache/'reader';cls.runner.run('link-reader',[str(cls.bin/'leanc'),'-O2',str(cache/'Reader.c'),str(cache/'Normalize.c'),'-o',str(cls.reader)],R)
  print('Native S2 receipts retained:',cls.root,flush=True)
  cls.before=cls.compile('before',BEFORE+'\n'+ALIAS_BEFORE.replace('import Init\n',''))
  cls.after=cls.compile('after',AFTER+'\n'+ALIAS_AFTER.replace('import Init\n',''))
 @classmethod
 def tearDownClass(cls):
  signal.signal(signal.SIGTERM,cls.previous_signal);os.environ.clear();os.environ.update(cls.previous)
 @classmethod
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
  before,after=self.before,self.after
  rows=self.request('contexts',before,after,['ContextFixture.'+n for n in expected])
  self.assertEqual(set(rows),{'ContextFixture.'+n for n in expected})
  for name,wanted in expected.items():
   row=rows['ContextFixture.'+name];self.assertEqual(row['context_policy'],'structural-alpha-binder-annotations-v1');self.assertEqual(row['context_equal'],wanted,name)
 def test_identity_alias_and_body_binder_universe_rejections(self):
  before,after=self.before,self.after
  for name,target,valid in [('alias','target',True),('badBody','target',False),('badBinder','target',False),('polyAlias','polyTarget',False)]:
   binding=dict(name='AliasFixture.'+name,target='AliasFixture.'+target,olean=str(before),target_olean=str(before))
   if valid:
    rows=self.request(name,before,after,['AliasFixture.user'],[binding]);self.assertTrue(rows['AliasFixture.user']['context_equal'])
   else:
    with self.assertRaises(CommandFailed)as failure:self.request(name,before,after,['AliasFixture.user'],[binding])
    log=(self.root/'evidence'/failure.exception.receipt['log']).read_text();self.assertIn('uncertified computational alias body'if name=='badBody'else'uncertified computational alias interface',log)
 def test_actual_wrapper_planner_binding_and_local_shadow(self):
  from stage2 import wrappers
  from stage2.folding import render
  from stage2.analyze import bodypart
  from stage1.fastmap import Positions
  from stage1.leanlean_tokens import count_lean_tokens_in_source
  from stage2.transaction import Transaction,WrapperBindingError
  text="""import Init
namespace AliasFixture
def target (n : Nat) : Nat := n
def alias (n : Nat) : Nat := target n
def other (n : Nat) : Nat := n
def user (n : Nat) (target : Nat) : Nat := alias n
theorem goal (n target : Nat) : user n target = n := rfl
end AliasFixture
"""
  before=self.root/'wrapper-before';after=self.root/'wrapper-after';build_receipts={}
  def compile_at(root,value):
   root.mkdir();(root/'F.lean').write_text(value);out=root/'.lake/build/lib/lean';out.mkdir(parents=True)
   build_receipts[root]=self.runner.run('compile-wrapper-fixture',[str(self.bin/'lean'),'--root='+str(root),'-o',str(out/'F.olean'),'-i',str(out/'F.ilean'),str(root/'F.lean')],root)
   return out
  old_artifacts=compile_at(before,text);info=json.loads((old_artifacts/'F.ilean').read_text());raw=text.encode();positions=Positions(raw);commands=[]
  names=['AliasFixture.'+n for n in('target','alias','other','user','goal')]
  for i,name in enumerate(names):
   loc=info['decls'][name];start,end=positions.byte(*loc[:2]),positions.byte(*loc[2:4]);source=raw[start:end].decode()
   commands.append(dict(id=i,name=name,module='F',path='F.lean',start=start,end=end,source=source,body_offset=bodypart(source)[1],command_tokens=count_lean_tokens_in_source(source),theorem=name.endswith('.goal'),decorated=False,compound=False,compiled_unmapped_users=0))
  references=[]
  for key,value in info['references'].items():
   constant=json.loads(key).get('c')
   if constant:
    for use in value.get('usages',[]):references.append(dict(target=constant['n'],module='F',start=positions.byte(*use[:2]),end=positions.byte(*use[2:4]),owner=use[4]if len(use)>4 else None))
  mock_m=self.root/'wrapper-input';mock_g=self.root/'wrapper-output';project='toy'
  for folder in(mock_m/project/'final',mock_g/project):folder.mkdir(parents=True)
  atomic(mock_m/project/'identity.json',dict(targets=['AliasFixture.goal']))
  atomic(mock_m/project/'input.json',dict(root=str(before),run=str(mock_m/project),modules=[dict(module='F',source=str(before/'F.lean'))],references=references))
  atomic(mock_m/project/'intermediate.json',dict(commands=commands))
  with gzip.open(mock_m/project/'final/wrappers.json.gz','wt')as f:json.dump([dict(id=1,name=names[1],target=names[0],module='F',statement_equality='identical',identity_eta=True,source_use_count=1,command_token_upper_bound=commands[1]['command_tokens'])],f)
  request=self.root/'wrapper-raw-request.json';atomic(request,dict(modules=[dict(module='F',olean=str(old_artifacts/'F.olean'),names=names)],raw=True,selected_only=True));output=self.root/'wrapper-raw.jsonl';self.runner.run('wrapper-raw',[str(self.reader),str(request)],before,output=output)
  interfaces={r['name']:dict(r,olean=str(old_artifacts/'F.olean'))for r in map(json.loads,output.read_text().splitlines())if'name'in r};atomic(mock_g/project/'wrapper-interfaces.json',interfaces)
  with patch.object(wrappers,'M',mock_m),patch.object(wrappers,'G',mock_g):proposal=wrappers.plan(project)
  self.assertEqual(len(proposal['plans']),1,proposal);plans=proposal['plans'];self.assertIn('_root_.AliasFixture.target',plans[0]['references'][0]['replacement'])
  rewritten=render({'F.lean':raw},plans)['F.lean'];new_artifacts=compile_at(after,rewritten.decode())
  from stage1.adapter import Lean435,Lean434
  adapter_class=Lean434 if '4.34.1'in(self.root/'version.txt').read_text()else Lean435
  adapter=adapter_class(self.runner,None,['AliasFixture.goal'],tier='kernel')
  if adapter_class is Lean434:adapter.fresh_kernel_replay=True;adapter.scope_module='F'
  lake_run=adapter.run
  if adapter_class is Lean434:
   (after/'lakefile.toml').write_text('name = "Wrapper"\n[[lean_lib]]\nname = "F"\n')
  def direct(root,label,*args,output=None):
   assert args[0]=='env'
   if args[1]=='leanchecker' and '--fresh' in args:
    return lake_run(root,label,*args,output=output)
   old_path=os.environ['LEAN_PATH'];os.environ['LEAN_PATH']=str(root/'.lake/build/lib/lean')+':'+old_path
   try:return self.runner.run(label,[str(self.bin/args[1]),*args[2:]],root,output=output)
   finally:os.environ['LEAN_PATH']=old_path
  adapter.run=direct;self.runner.space_estimates['export']=64*1024**2
  original,audit_receipt=adapter.inspect_targets(before,{'F'})
  baseline=dict(statements={r['name']:r for r in original['targets']})
  gate=adapter.gate(after,{'F':after/'F.lean'},{'AliasFixture.goal':'F'},dict(fixture=True),baseline=baseline,builds=[build_receipts[after]])
  self.assertTrue(gate['passed']);self.assertEqual(gate['exact_statement_diff'],'pass');self.assertEqual(gate['statements']['AliasFixture.goal']['axioms'],[]);atomic(self.root/'wrapper-full-kernel-gate.json',gate)
  fake=SimpleNamespace(ds=commands,original=before,reader=self.reader,runner=self.runner)
  audit=self.root/'wrapper-audit';audit.mkdir();Transaction.context_check(fake,after,plans,audit)
  wrong=copy.deepcopy(plans);wrong[0]['references'][0]['expected_callee']='AliasFixture.other';audit=self.root/'wrapper-wrong-binding';audit.mkdir()
  with self.assertRaises(WrapperBindingError):Transaction.context_check(fake,after,wrong,audit)
  self.assertEqual(set(json.loads((new_artifacts/'F.ilean').read_text())['decls'])&set(names),set(names)-{names[1]})
  target=self.request('wrapper-target',old_artifacts/'F.olean',new_artifacts/'F.olean',['AliasFixture.goal']);self.assertTrue(target['AliasFixture.goal']['context_equal'])
 def test_rendered_folds_stock_kernel(self):
  folder=self.root/'folds';folder.mkdir();cases=fixture(folder)
  before=self.compile('layout-before',cases[-1]['before']);after=self.compile('layout-after',cases[-1]['after'])
  rows=self.request('layout-statement',before,after,['target'])
  self.assertTrue(rows['target']['context_equal'])
  old=os.environ['LEAN_PATH'];os.environ['LEAN_PATH']=str(folder)+':'+old
  try:
   modules=[]
   for source in sorted(folder.glob('*.lean')):
    namespace='NativeFold'+source.stem
    source.write_text(source.read_text().replace('import Init\n','import Init\nnamespace '+namespace+'\n')+'\nend '+namespace+'\n')
    self.runner.run('compile-fold',[str(self.bin/'lean'),'--root='+str(folder),'-o',str(source.with_suffix('.olean')),str(source)],folder);modules.append(source.stem)
   aggregate=folder/'AllFolds.lean';aggregate.write_text(''.join('import '+m+'\n'for m in modules))
   self.runner.run('compile-fold-aggregate',[str(self.bin/'lean'),'--root='+str(folder),'-o',str(aggregate.with_suffix('.olean')),str(aggregate)],folder)
   self.runner.run('fresh-fold-kernel',[str(self.bin/'leanchecker'),'--fresh','AllFolds'],folder)
  finally:os.environ['LEAN_PATH']=old
 def test_computational_capture_can_preserve_types_but_change_values(self):
  from stage2.folding import beta_fold,Skip
  lemma='theorem helper : ∃ n : Nat, n = f := by exact ⟨f, rfl⟩'
  user='noncomputable def pick (f : Nat) : Nat := Classical.choose helper'
  common='theorem goal (x : Nat) : 0 ≤ pick x := Nat.zero_le _\n'
  before='import Init\nnamespace CaptureControl\nabbrev f : Nat := 1\n'+lemma+'\n'+user+'\n'+common+'''theorem valueCheck (x : Nat) : pick x = 1 := by
  unfold pick
  exact Classical.choose_spec (show ∃ n : Nat, n = 1 from ⟨1, rfl⟩)
end CaptureControl
'''
  after='import Init\nnamespace CaptureControl\nabbrev f : Nat := 1\n'+'''noncomputable def pick (f : Nat) : Nat := Classical.choose (
  have h : ∃ n : Nat, n = f := by exact ⟨f, rfl⟩
  h)
'''+common+'''theorem valueCheck (x : Nat) : pick x = x := by
  unfold pick
  exact Classical.choose_spec (show ∃ n : Nat, n = x from ⟨x, rfl⟩)
end CaptureControl
'''
  old=self.compile('capture-before',before);new=self.compile('capture-after',after)
  rows=self.request('capture-context',old,new,['CaptureControl.pick','CaptureControl.goal'])
  self.assertTrue(all(r['context_equal']for r in rows.values()))
  metadata=self.request('capture-original',old,old,['CaptureControl.helper','CaptureControl.pick'])
  a=dict(id=0,name='CaptureControl.helper',module='F',path='F.lean',source=lemma,start=0,end=len(lemma.encode()))
  start=len(lemma.encode())+2;position=len(user[:user.index('helper')].encode())
  u=dict(id=1,name='CaptureControl.pick',kind='def',source=user,start=start)
  with self.assertRaisesRegex(Skip,'value-preservation'):
   beta_fold(a,u,dict(start=start+position,end=start+position+6),metadata[a['name']],metadata[u['name']])
if __name__=='__main__':unittest.main()

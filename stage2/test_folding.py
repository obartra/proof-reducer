import json,pathlib,tempfile,unittest
from stage2.folding import signature,groups,call_arguments,render,beta_fold,Skip

class FoldingFixtures(unittest.TestCase):
 def test_global_capture_into_computational_caller_is_held(self):
  l='theorem helper : ∃ n : Nat, n = f := by exact ⟨f, rfl⟩'
  u='noncomputable def pick (f : Nat) : Nat := Classical.choose helper'
  a=dict(id=0,name='Capture.helper',module='F',path='F.lean',source=l,start=0,end=len(l.encode()))
  start=len(l.encode())+2;position=len(u[:u.index('helper')].encode())
  b=dict(id=1,name='Capture.pick',kind='def',source=u,start=start)
  with self.assertRaisesRegex(Skip,'value-preservation'):
   beta_fold(a,b,dict(start=start+position,end=start+position+6),dict(binders=[]),dict(theorem=False))

 def test_signature_context(self):
  p,n,s,b=signature('theorem h {α : Type} [inst : Inhabited α] (x y : α) : x = x := by rfl')
  self.assertEqual(n,['α','inst','x','y']);self.assertEqual([x['implicit']for x in groups(p)],[True,True,False,False]);self.assertEqual(s,'x = x')
 def test_complete_source_application(self):
  ps=[dict(name='α',implicit=True),dict(name='x',implicit=False),dict(name='h',implicit=False)]
  args,end=call_arguments(b' (\xce\xb1 := Real) n h\nnext',0,ps)
  self.assertEqual(args,{0:'Real',1:'n',2:'h'});self.assertEqual(b' (\xce\xb1 := Real) n h\nnext'[:end].decode(),' (α := Real) n h')
 def test_partial_and_tactic_argument_refused(self):
  for text in (b'\n intro n',b' (by exact h)',b' 3',b' _'):
   with self.assertRaises(Skip):call_arguments(text,0,[dict(name='x',implicit=False)])
 def test_overlap_refused(self):
  p=dict(path='F',deletion_start=0,deletion_end=4,use_start=2,use_end=3,replacement='x')
  with self.assertRaises(ValueError):render({'F':b'abcdefgh'},[p])
 def test_original_default_binder_not_a_proof_boundary(self):
  with self.assertRaisesRegex(Skip,'default'):signature('lemma h (x : Nat := 1) : x = x := by rfl')
 def test_identical_locals_and_inferred_have(self):
  l='theorem helper (n : Nat) (h : n = n) : n = n := by\n  exact h'
  u='theorem target (n : Nat) (h : n = n) : n = n := by\n  have t := helper n h\n  exact t'
  start=len(l.encode())+2;position=u.index('helper')
  a=dict(id=0,name='helper',module='F',path='F.lean',source=l,start=0,end=len(l.encode()))
  b=dict(id=1,name='target',source=u,start=start);use=dict(start=start+position,end=start+position+6)
  args=(a,b,use,dict(binders=['n','h']),dict(applications=dict(complete=True,calls=[dict(target='helper',arguments=[dict(local='n'),dict(local='h')])])))
  direct=beta_fold(*args);typed=beta_fold(*args,typed=True)
  self.assertNotIn('let n := n',direct['replacement'])
  self.assertNotIn('let h := h',direct['replacement'])
  self.assertFalse(typed['replacement'].startswith('(by'))
  self.assertIn('have __stage2_fold_0 : n = n := by',typed['replacement'])
  self.assertGreater(typed['saved_tokens'],0)
 def test_multiline_statement_keeps_let_chain_at_one_margin(self):
  _,_,statement,_=signature('theorem helper (n m : Nat) (h : n = m) :\n    let a := n\n    let b := m\n    a = b ∧ n = n := by\n  exact ⟨h, rfl⟩')
  self.assertEqual(statement,'let a := n\nlet b := m\na = b ∧ n = n')
 def test_private_generated_owner_preserves_source_guard(self):
  from stage1.generated_inventory import named_family
  owner=('_private','Module',0,'helper');generated=owner+('_proof_1',)
  self.assertEqual(named_family(generated,{owner:[7]})['source_key'],list(owner))
  self.assertIsNone(named_family(generated,{owner:[7],generated:[8]}))
  self.assertIsNone(named_family(owner+('ordinary',),{owner:[7]}))
 def test_pending_writes_do_not_count_replayed_modules_as_built(self):
  from stage2.write_budget import advance
  graph={'A':{'B'},'B':{'C'}}
  pending,_=advance({'A','B','C'},'✔ [1/3] Built A (1s)\nℹ [2/3] Replayed B\n',set(),graph)
  self.assertEqual(pending,{'B','C'})
  pending,_=advance(pending,'✔ [2/3] Built B (1s)\n',{'A'},graph)
  self.assertEqual(pending,{'A','B','C'})
 def test_disk_plan_uses_only_changes_relative_to_built_seed(self):
  from stage2.transaction import resource_changes
  old=dict(lemma=1,module='A',replacement='accepted');new=dict(lemma=2,module='B',replacement='new')
  self.assertEqual(resource_changes([old,new],{1:old}),[new])
  self.assertEqual(resource_changes([],{1:old}),[old])
  revised=dict(old,replacement='changed')
  self.assertEqual(resource_changes([revised],{1:old}),[revised,old])
 def test_kernel_failure_is_not_a_compiler_retry(self):
  from stage2.transaction import compiler_failure
  self.assertTrue(compiler_failure(dict(failure_type='CommandFailed',failure_phase='build')))
  for phase in('kernel axiom and exact statement gate','source inventory and caller contexts','copy',None):
   self.assertFalse(compiler_failure(dict(failure_type='CommandFailed',failure_phase=phase)))
 def test_wrapper_dot_desugaring(self):
  from stage2.wrappers import expand_dot
  raw=b'exact (h.property x).mul other'
  a=raw.index(b'mul');start,end,text=expand_dot(raw,a,a+3,'callee')
  self.assertEqual(raw[:start]+text.encode()+raw[end:],b'exact (callee (h.property x)) other')
  raw=b'exact .mul a b';a=raw.index(b'mul')
  start,end,text=expand_dot(raw,a,a+3,'callee')
  self.assertEqual(raw[:start]+text.encode()+raw[end:],b'exact callee a b')
  with self.assertRaises(Skip):expand_dot(b'h.mul',2,5,'callee')
 def test_setup_bound_accounts_for_each_relocated_import_path(self):
  from stage2.setup_budget import inspect,bound
  data=dict(plugins=[],package='P',options={},name='M',isModule=False,
   importArts={'X':[['/old/.lake/build/X.olean','/old/.lake/build/X.olean.private']]},dynlibs=[])
  raw=json.dumps(data).encode();row=inspect(raw,pathlib.Path('/tool'))
  self.assertEqual(bound(row,pathlib.Path('/longer-root')),len(raw)+2*(len('/longer-root')-len('/old'))+32768)
  data['plugins']=['unknown']
  with self.assertRaises(ValueError):inspect(json.dumps(data).encode(),pathlib.Path('/tool'))
 def test_active_workspace_restore_rewrites_original_bytes(self):
  from types import SimpleNamespace
  from unittest.mock import Mock
  from stage2.transaction import Transaction
  with tempfile.TemporaryDirectory()as tmp:
   root=pathlib.Path(tmp);original=root/'original';candidate=root/'candidate';trial=root/'trial'
   for folder in(original,candidate,trial):folder.mkdir()
   source=b'lemma a : True := by trivial\nlemma b : True := a\n'
   for folder in(original,candidate):(folder/'F.lean').write_bytes(source)
   deletion_end=source.index(b'lemma b');use=source.rindex(b'a')
   plan=dict(path='F.lean',deletion_start=0,deletion_end=deletion_end,use_start=use,use_end=use+1,replacement='by trivial')
   owner=SimpleNamespace(runner=Mock(),sources={'F.lean':source},original=original)
   Transaction.materialize(owner,candidate,[plan],trial)
   self.assertNotEqual((candidate/'F.lean').read_bytes(),source)
   Transaction.materialize(owner,candidate,[],trial)
   self.assertEqual((candidate/'F.lean').read_bytes(),source)


def fixture(out):
 """Generated term proof uses aliases, including Prop arguments and swapped names."""
 cases=[
  ('theorem helper (x y : Nat) (h : x = y) : (y = x) ∧ (x = x) := by\n  exact ⟨h.symm, rfl⟩',
   'theorem target (n m : Nat) (h : n = m) : (m = n) ∧ (n = n) := helper n m h',
   ['x','y','h'],['n','m','h']),
  ('theorem helper {α : Type} [Inhabited α] (x : α) : (x = x) ∧ (x = x) := by\n  exact ⟨rfl, rfl⟩',
   'theorem target {α : Type} [Inhabited α] (a : α) : (a = a) ∧ (a = a) := helper a',
   ['α','inst','x'],['α','inst','a']),
  ('theorem helper (x y : Nat) (h : x = y) : (y = x) ∧ (x = x) := by\n  exact ⟨h.symm, rfl⟩',
   'theorem target (x y : Nat) (h : y = x) : (x = y) ∧ (y = y) := helper y x h',
   ['x','y','h'],['y','x','h']),
  ('theorem helper (n m : Nat) (h : n = m) :\n    let a := n\n    let b := m\n    a = b ∧ n = n := by\n  exact ⟨h, rfl⟩',
   'theorem target (n m : Nat) (h : n = m) : n = m ∧ n = n := by\n  have t := helper n m h\n  exact t',
   ['n','m','h'],['n','m','h'])]
 result=[]
 for i,(l,u,binders,args)in enumerate(cases):
  start=len(l.encode())+2;position=u.rindex('helper');a=dict(id=0,name='helper',module='F',path='F.lean',source=l,start=0,end=len(l.encode()));b=dict(id=1,name='target',source=u,start=start)
  use=dict(start=start+len(u[:position].encode()),end=start+len(u[:position].encode())+6)
  plan=beta_fold(a,b,use,dict(binders=binders),dict(applications=dict(complete=True,calls=[dict(target='helper',arguments=[dict(local=x)for x in args])])) )
  text='import Init\n'+render({'F.lean':(l+'\n\n'+u).encode()},[plan])['F.lean'].decode()+'\n'
  (out/('Fixture'+str(i)+'.lean')).write_text(text)
  result.append(dict(before='import Init\n'+l+'\n\n'+u+'\n',after=text))
 return result
if __name__=='__main__':unittest.main()

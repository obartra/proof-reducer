"""Native controls for binder annotations, alpha names and universe order."""
import json,os,pathlib
from stage1.runtime import Runner,atomic
from stage2.transaction import G,environment

BEFORE='''import Init
namespace ContextFixture
def unchanged (n : Nat) : Nat := n
def implicit (n : Nat) : Nat := n
def instanceBinder {α : Type} (inst : Inhabited α) : α := @default α inst
def renamed (n : Nat) : Nat := n
def statement (n : Nat) : Nat := n
def levelOrder.{u,v} (α : Sort u) (β : Sort v) : α → α := fun x => x
end ContextFixture
'''
AFTER=BEFORE.replace('def implicit (n : Nat)','def implicit {n : Nat}').replace('(inst : Inhabited α)','[inst : Inhabited α]').replace('def renamed (n : Nat) : Nat := n','def renamed (x : Nat) : Nat := x').replace('def statement (n : Nat) : Nat := n','def statement (n : Nat) : Bool := true').replace('def levelOrder.{u,v}','def levelOrder.{v,u}')
expected=dict(unchanged=True,implicit=False,instanceBinder=False,renamed=True,statement=False,levelOrder=False)
def run():
 for version in('4.34.1','4.35.0'):
  base=G/'strict-context-controls'/version;base.mkdir(parents=True);evidence=base/'evidence';evidence.mkdir();runner=Runner(evidence,300,minimum_free=15_000_000_000)
  tool=environment(base,version)
  for name,text in(('before',BEFORE),('after',AFTER)):
   folder=base/name;folder.mkdir();source=folder/'F.lean';source.write_text(text)
   runner.run('compile-control',[str(tool/'bin/lean'),'--root='+str(folder),'-o',str(folder/'F.olean'),str(source)],folder)
  request=base/'request.json';atomic(request,dict(modules=[dict(module='F',olean=str(base/'after/F.olean'),other_olean=str(base/'before/F.olean'),names=['ContextFixture.'+n for n in expected])],raw=False,selected_only=True,metadata_only=True))
  output=base/'strict.jsonl';reader=G/('cache-'+version)/'reader';runner.run('strict-context-control',[str(reader),str(request)],base,output=output)
  actual={row['name'].rsplit('.',1)[-1]:row for row in map(json.loads,output.read_text().splitlines())if'name'in row}
  assert set(actual)==set(expected)
  for name,wanted in expected.items():
   assert actual[name]['context_policy']=='structural-alpha-binder-annotations-v1'
   assert actual[name]['context_equal']==wanted,(version,name,actual[name])
  former=G/'runtime-nonvanishing-pilot-0009/runtime-bin/reader-4.34.1'
  if version=='4.34.1'and former.exists():
   old=base/'former-policy.jsonl';runner.run('former-context-control',[str(former),str(request)],base,output=old)
   rows={row['name'].rsplit('.',1)[-1]:row for row in map(json.loads,old.read_text().splitlines())if'name'in row}
   assert rows['implicit']['context_equal']and rows['instanceBinder']['context_equal']
  atomic(base/'result.json',dict(passed=True,cases=expected,reader=str(reader),policy='binder names alpha-renamed; binder annotations retained; exact ordered universe parameters'))
  print(version,'six strict context controls passed',flush=True)

if __name__=='__main__':run()

"""Native positive/negative controls for planned computational alias expansion."""
import json,os
from stage1.runtime import Runner,atomic,CommandFailed
from stage2.transaction import G,environment
BEFORE='''import Init
namespace AliasFixture
def target (n : Nat) : Nat := n
def alias (n : Nat) : Nat := target n
def badBody (n : Nat) : Nat := n + 1
def badBinder (m : Nat) : Nat := target m
def polyTarget.{u} {α : Type u} (x : α) : α := x
def polyAlias.{u} {α : Type u} (x : α) : α := polyTarget x
def user (n : Nat) (x : Fin (alias n)) : Fin (alias n) := x
end AliasFixture
'''
AFTER=BEFORE.replace('def alias (n : Nat) : Nat := target n\n','').replace('Fin (alias n)','Fin (target n)')
def run():
 for version in('4.34.1','4.35.0'):
  base=G/'alias-context-controls'/version;base.mkdir(parents=True);(base/'evidence').mkdir();r=Runner(base/'evidence',300,minimum_free=15_000_000_000);tool=environment(base,version)
  for name,text in(('before',BEFORE),('after',AFTER)):
   folder=base/name;folder.mkdir();source=folder/'F.lean';source.write_text(text);r.run('compile-control',[str(tool/'bin/lean'),'--root='+str(folder),'-o',str(folder/'F.olean'),str(source)],folder)
   search=os.environ['LEAN_PATH'];os.environ['LEAN_PATH']=str(folder)+':'+search
   try:r.run('fresh-control-kernel',[str(tool/'bin/leanchecker'),'--fresh','F'],folder)
   finally:os.environ['LEAN_PATH']=search
  common=dict(module='F',olean=str(base/'after/F.olean'),other_olean=str(base/'before/F.olean'),names=['AliasFixture.user'])
  results={}
  for name,target,valid in [('alias','target',True),('badBody','target',False),('badBinder','target',False),('polyAlias','polyTarget',False)]:
   binding=dict(name='AliasFixture.'+name,target='AliasFixture.'+target,olean=str(base/'before/F.olean'),target_olean=str(base/'before/F.olean'));request=base/(name+'-request.json');atomic(request,dict(modules=[common],raw=False,selected_only=True,metadata_only=True,alias_bindings=[binding]));output=base/(name+'.jsonl')
   try:
    r.run('alias-control',[str(G/('cache-'+version)/'reader'),str(request)],base,output=output)
    if not valid:raise AssertionError('unsafe alias was certified: '+name)
    row=next(x for x in map(json.loads,output.read_text().splitlines())if'name'in x);assert row['context_equal'];results[name]='accepted'
   except CommandFailed as error:
    if valid:raise
    message=(base/'evidence'/error.receipt['log']).read_text()
    expected='uncertified computational alias body'if name=='badBody'else'uncertified computational alias interface'
    assert expected in message,(name,message)
    results[name]='rejected: '+expected
  atomic(base/'result.json',dict(passed=True,cases=results));print(version,'alias identity and three rejection controls passed',flush=True)

if __name__=='__main__':run()

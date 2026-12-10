"""Remaining writes in one fixed workspace, without changing space floors."""
import re,pathlib
from stage1.runtime import BudgetExceeded

def advance(pending,log,changed,reverse):
 completed=set(re.findall(r'^\s*✔\s+\[\d+/\d+\]\s+Built ([A-Za-z0-9_.]+) \(',log,re.M))
 remaining=set(pending)-completed;invalid=set(changed);todo=list(changed)
 while todo:
  for module in reverse.get(todo.pop(),set())-invalid:invalid.add(module);todo.append(module)
 return remaining|invalid,dict(completed=sorted(completed),reinvalidated=sorted(invalid))

def bound(pending,planner,candidate):
 logical=0;source_paths=set()
 for module in pending:
  measured=0
  for folder in('lib/lean','ir'):
   stem=candidate/'.lake/build'/folder/module.replace('.','/')
   for path in stem.parent.glob(stem.name+'.*'):
    if path.is_symlink():raise BudgetExceeded('unexpected linked root artifact in remaining-write budget')
    if path.is_file():measured+=path.stat().st_size
  initial=planner.footprints.get(module)
  if initial is None:raise BudgetExceeded('missing remaining-write footprint: '+module)
  logical+=max(initial,measured);source_paths.add(planner.paths[module])
 logical+=sum(max(path.stat().st_size,(candidate/path.relative_to(planner.root)).stat().st_size)for path in source_paths)
 return dict(pending_modules=sorted(pending),logical_bytes=logical,prospective_growth_bytes=logical*5//4+64*1024**2+len(pending)*65536,basis='max of retained-seed and current artifacts for unfinished or re-invalidated modules; 25% margin and metadata unchanged')

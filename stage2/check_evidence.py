"""Verify published measurement evidence without accessing project workspaces."""
import collections,gzip,hashlib,json,pathlib
from stage2.vendor.alpha import equivalent
R=pathlib.Path(__file__).resolve().parents[1]
E=R/'docs/evidence/stage2-measure-2026-12-05'
def load(p,n):
 f=E/(p+'-'+n);return json.load(gzip.open(f))if f.suffix=='.gz'else json.loads(f.read_text())
def main():
 for p in ('grh','nonvanishing'):
  s=load(p,'summary.json');d=load(p,'duplicates.json.gz');w=load(p,'wrappers.json.gz');u=load(p,'single-use.json.gz');o=load(p,'overlap.json.gz');commands=load(p,'commands.json.gz');raw={(x['module'],x['name']):x['raw']for x in load(p,'alpha-raw.json.gz')};checks=load(p,'alpha-checks.json.gz')
  assert len(d)==s['duplicate_clusters'];assert len(w)==s['wrappers'];assert len(u)==s['single_use_lemmas'];assert len(commands)==s['coverage']['source_commands']
  assert sum(x['proof_token_upper_bound']for x in d)==s['duplicate_proof_token_upper_bound']
  assert sum(x['fold_header_token_upper_bound']for x in u)==s['single_use_header_token_upper_bound']
  assert dict(collections.Counter(x['membership']for x in o))==s['overlap']
  budgets={x['id']:x['one_transform_budget']for x in o};groups=collections.defaultdict(list)
  for c in commands:groups[c['path'],c['start'],c['end']].append(c['id'])
  assert sum(max((budgets.get(i,0)for i in ids),default=0)for ids in groups.values())==s['one_transform_per_command_union_tokens']
  assert dict(collections.Counter(x['statement_equality']for x in w))==s['wrapper_classes']
  pairs=0
  for check in checks['checks']:
   cluster=d[check['cluster']];a=cluster['members'][0]
   for b in cluster['members'][1:]:assert equivalent(raw[a['module'],a['name']],raw[b['module'],b['name']]);pairs+=1
  assert pairs==s['alpha']['member_comparisons']
  seen=set()
  with gzip.open(E/(p+'-duplicate-normalized-statements.jsonl.gz'),'rt')as f:
   for line in f:
    x=json.loads(line);h=hashlib.sha256(json.dumps(x['normalized'],sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest();assert h==d[x['cluster']]['statement_hash'];seen.add((x['module'],x['name']))
  assert seen=={(m['module'],m['name'])for c in d for m in c['members']}
  print(p,len(d),'clusters;',len(checks['checks']),'alpha clusters;',pairs,'comparisons; evidence consistent')
if __name__=='__main__':main()

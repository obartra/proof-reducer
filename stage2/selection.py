"""Frozen cohort selection; retain learned fallback forms and final restores."""
import collections,json
from stage2.scheduling import edit_intervals

def load(p):return json.loads(p.read_text())

def fold_candidates(base,accepted):
 selected={p['lemma']for p in accepted};skipped=collections.Counter()
 # The original pilot cohort is never silently replaced after a failure.
 cohort={p['lemma']for p in load(base/'pilot-selected.json')}
 for frozen in base.glob('pilot-selected-*.json'):
  cohort.update(p['lemma']for p in load(frozen))
 for old in base.glob('pilot-*/source-plan.json'):
  cohort.update(p['lemma']for p in load(old)['changes'])
 pool=[];deleted={p['lemma']for p in accepted};users={p['user']for p in accepted if p['kind']=='fold'}
 patches=edit_intervals(accepted)
 known_restored={r['lemma']for f in base.glob('scale-*/status.json')for r in load(f).get('restored_commands',[])}
 learned={p['lemma']:p for f in sorted(base.glob('scale-*/source-plan.json'))for p in load(f)['changes']if p['kind']=='fold'}
 for original in load(base/'fold-plans.json')['plans']:
  p=learned.get(original['lemma'],original)
  why=None
  if p['lemma']in selected or p['lemma']in cohort:why='already accepted or frozen pilot cohort'
  elif p['lemma']in known_restored:why='ultimately restored after all fallback forms in prior scale attempt'
  elif p['lemma']in users or p['user']in deleted:why='fold chain needs fresh source inventory'
  elif any(a<y and x<b for a,b in [(p['deletion_start'],p['deletion_end']),(p['use_start'],p['use_end'])]for x,y,_ in patches[p['path']]):why='overlaps accepted source edit'
  if why:skipped[why]+=1;continue
  pool.append(p)
 return pool,skipped,known_restored

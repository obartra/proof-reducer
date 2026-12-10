import pathlib,json,os,time,hashlib,shutil
base=pathlib.Path(__file__).parent
roots=json.loads((base/'retained-result-roots.json').read_text())
needles=[b'nonvanishing-expected-A-resume1/A/candidate',b'nonvanishing-expected-A-recovery2/A/candidate',b'nonvanishing-generated-A3/A/candidate']
report={'started_at':time.time(),'roots':[],'hits':[],'links':[],'free_before':shutil.disk_usage(base).free}
for r in roots:
 root=pathlib.Path(r); files=sorted((root/'.lake/build').rglob('*.setup.json'));count=0;total=0
 for f in files:
  assert not f.is_symlink()
  found=set();over=b''
  with f.open('rb') as h:
   while chunk:=h.read(4*1024*1024):
    data=over+chunk;total+=len(chunk)
    for i,n in enumerate(needles):
     if n in data:found.add(i)
    over=data[-200:]
  if found:report['hits'].append({'file':str(f),'needles':[needles[i].decode() for i in sorted(found)]})
  count+=1
 for p,ds,fs in os.walk(root,followlinks=False):
  parent=pathlib.Path(p)
  for n in ds+fs:
   q=parent/n
   if q.is_symlink():
    target=str(q.resolve())
    if any(n.decode() in target for n in needles):report['links'].append({'file':str(q),'target':os.readlink(q),'resolved':target})
  ds[:]=[d for d in ds if d not in {'.git','packages'} and not (parent/d).is_symlink()]
 row={'root':r,'setup_files':count,'bytes_scanned':total};report['roots'].append(row)
 print(json.dumps(row),flush=True)
report['ended_at']=time.time();report['free_after']=shutil.disk_usage(base).free
report['failed_workspace_references']=[h for h in report['hits'] if any('expected-A-' in n for n in h['needles'])]+[h for h in report['links'] if 'expected-A-' in h['resolved']]
(base/'retained-setup-reference-scan.json').write_text(json.dumps(report,indent=2)+'\n')
print('DONE',json.dumps({'roots':len(roots),'hits':report['hits'],'links':report['links'],'failed_workspace_references':len(report['failed_workspace_references'])}),flush=True)

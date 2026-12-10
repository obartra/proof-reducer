import json,pathlib,os,shutil,time,hashlib,sys
base=pathlib.Path(__file__).parent
scan=json.loads((base/'retained-setup-reference-scan.json').read_text());active=json.loads((base/'active-setup-reference-scan.json').read_text())
assert not scan['failed_workspace_references'] and not active['failed_workspace_references']
n=sys.argv[1]
assert n in ('nonvanishing-expected-A-resume1','nonvanishing-expected-A-recovery2')
m=json.loads((base/(n+'-manifest.json')).read_text());workspace=pathlib.Path(m['workspace']);run=workspace.parent.parent
assert not workspace.is_symlink() and workspace.resolve()==workspace
assert json.loads((run/'checkpoint.json').read_text())['complete']
assert json.loads((run/'reference-results.json').read_text())['phases']['A']['accepted_commands']==0
assert not (workspace.parent/'published-workspace.json').exists()
assert not (workspace.parent/'active-retry-receipt.json').exists()
for row in json.loads((base/'links-before.json').read_text())['links']:
 q=pathlib.Path(row['path']);assert not q.resolve().is_relative_to(workspace)
for row in m['keep_run_records']+m['keep_build_traces']:
 q=pathlib.Path(row['path']);assert q.stat().st_size==row['size'] and hashlib.sha256(q.read_bytes()).hexdigest()==row['sha256']
for row in m['erase_exact_files']:
 q=pathlib.Path(row['path']);st=q.lstat()
 assert not q.is_symlink() and q.is_relative_to(workspace/'.lake/build/ir') and q.name.endswith('.setup.json')
 assert (st.st_size,st.st_mtime_ns,st.st_ino)==(row['size'],row['mtime_ns'],row['inode'])
out=base/(n+'-erase-receipt.json');assert not out.exists()
receipt={'name':n,'workspace':str(workspace),'manifest':str(base/(n+'-manifest.json')),'status':'erasing','started_at':time.time(),'free_before':shutil.disk_usage(base).free,'erased_files':0,'erased_logical_bytes':0,'kept_records':len(m['keep_run_records']),'kept_trace_files':len(m['keep_build_traces']),'kept_cache_trees':m['keep_entire_trees'],'authority':m['authority']}
out.write_text(json.dumps(receipt,indent=2)+'\n')
print('BEFORE',n,receipt['free_before'],flush=True)
for row in m['erase_exact_files']:
 pathlib.Path(row['path']).unlink();receipt['erased_files']+=1;receipt['erased_logical_bytes']+=row['size']
for row in m['keep_run_records']+m['keep_build_traces']:
 q=pathlib.Path(row['path']);assert q.stat().st_size==row['size'] and hashlib.sha256(q.read_bytes()).hexdigest()==row['sha256']
receipt.update(status='complete',ended_at=time.time(),free_after=shutil.disk_usage(base).free)
receipt['host_free_change_bytes']=receipt['free_after']-receipt['free_before']
receipt['measurement_note']='Observed host delta while other authorized jobs continue; APFS shared blocks and concurrent writes mean logical bytes do not equal recovered space.'
out.write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt),flush=True)

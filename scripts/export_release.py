#!/usr/bin/env python3
"""Export only a selected revision into an unpushed, one-commit release tree.

The policy file supplies excluded identifiers without embedding local private
branch names in this tool. No other ref, worktree, remote or history is read.
"""
import argparse
import ast
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

EMAIL=re.compile(r'(?<![\w.+-])[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}(?![\w.-])')
PERSONAL=re.compile(r'(?:/Users/[A-Za-z0-9._-]+|/home/[A-Za-z0-9._-]+|/Volumes/[A-Za-z0-9._-]+|/private/var/folders/[A-Za-z0-9._/-]+|/var/folders/[A-Za-z0-9._/-]+)')
SECRET=re.compile(r'(?<![A-Za-z0-9_-])(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{30,}|sk-(?:proj-)?[A-Za-z0-9_-]{24,}|AKIA[A-Z0-9]{16}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----)')
SECRET_FIELD=re.compile(r'''(?i)((?:api[_-]?key|access[_-]?token|password)["']?\s*[:=]\s*["'])([^"'\n]{8,})(["'])''')

def sha(data):return hashlib.sha256(data).hexdigest()

def unpack(data):
    layers=0
    while data.startswith(b'\x1f\x8b'):
        # Bound expansion before the redaction/scanner materializes strings.
        import io
        with gzip.GzipFile(fileobj=io.BytesIO(data))as f:data=f.read(256*1024**2+1)
        if len(data)>256*1024**2:raise ValueError('compressed evidence exceeds 256 MiB expansion limit')
        layers+=1
        if layers>4:raise ValueError('too many gzip layers')
    return data,layers

def sanitize(text,blocked):
    counts={}
    def replace(kind,pattern,value):
        nonlocal text
        text,n=pattern.subn(value,text)
        if n:counts[kind]=counts.get(kind,0)+n
    for token in blocked:
        if token:
            n=text.count(token)
            if n:text=text.replace(token,'REDACTED_EXCLUDED_REFERENCE');counts['excluded_reference']=counts.get('excluded_reference',0)+n
    replace('secret',SECRET,'REDACTED_SECRET')
    replace('credential_field',SECRET_FIELD,lambda m:m[1]+'REDACTED_CREDENTIAL'+m[3])
    replace('email',EMAIL,'REDACTED_EMAIL')
    def location(match):
        value=match[0]
        if value.startswith('/Volumes/'):return '${RUN_VOLUME}'
        if value.startswith(('/private/var/folders/','/var/folders/')):return '${TMPDIR}'
        return '${HOME}'
    replace('personal_path',PERSONAL,location)
    # Home-relative locations are portable but private workflow names should
    # not appear as host-specific receipts in the exported evidence.
    return text,counts

def portable_python(text):
    """Keep absolute-path behavior while removing machine-specific defaults.

    Text-only ${...} substitutions make Path.resolve comparisons relative and
    can disable external-volume detection. Python location constants instead
    become real home/environment expressions; evidence still uses placeholders.
    """
    count=0;tree=ast.parse(text);docstrings=set()
    for parent in ast.walk(tree):
        body=getattr(parent,'body',None)
        if isinstance(body,list)and body and isinstance(body[0],ast.Expr)and isinstance(body[0].value,ast.Constant)and isinstance(body[0].value.value,str):docstrings.add(id(body[0].value))
    class Locations(ast.NodeTransformer):
        def visit_Constant(self,node):
            nonlocal count
            value=node.value
            if id(node)in docstrings:return node
            binary=isinstance(value,bytes)
            if binary:
                try:value=value.decode('utf-8')
                except UnicodeError:return node
            if not isinstance(value,str):return node
            matches=list(PERSONAL.finditer(value))
            if not matches:return node
            parts=[];position=0
            for match in matches:
                if match.start()>position:parts.append(repr(value[position:match.start()]))
                if match[0].startswith('/Volumes/'):
                    parts.append("str(__import__('os').environ.get('STAGE1_EXTERNAL_VOLUME', '/__RUN_VOLUME__'))")
                elif match[0].startswith(('/private/var/folders/','/var/folders/')):
                    parts.append("str(__import__('pathlib').Path(__import__('tempfile').gettempdir()) / "+repr(Path(match[0]).name)+')')
                else:parts.append("str(__import__('pathlib').Path.home())")
                position=match.end();count+=1
            if position<len(value):parts.append(repr(value[position:]))
            expression=' + '.join(parts)
            if binary:expression='('+expression+').encode()'
            return ast.copy_location(ast.parse(expression,mode='eval').body,node)
        def visit_JoinedStr(self,node):
            values=[]
            for item in node.values:
                changed=self.visit(item)
                if isinstance(item,ast.Constant)and not isinstance(changed,ast.Constant):changed=ast.FormattedValue(value=changed,conversion=-1)
                values.append(changed)
            node.values=values;return node
    tree=Locations().visit(tree)
    if not count:return text,0
    ast.fix_missing_locations(tree)
    notices=[line for line in text.splitlines()if line.startswith('#')and any(x in line.lower()for x in ('copyright','spdx-license','license:'))]
    notice='# Release export: machine-specific locations replaced with home/environment expressions.\n'
    return '\n'.join(notices)+('\n'if notices else'')+notice+ast.unparse(tree)+'\n',count

def markdown_tables(text,heading=None):
    lines=text.splitlines();blocks=[];current=[]
    for line in lines+['']:
        if line.startswith('|'):current.append(line)
        elif current:blocks.append('\n'.join(current));current=[]
    if heading:
        pos=text.index(heading);return markdown_tables(text[pos:])[0]
    return blocks

def readme(files,replay_progress=None):
    # The organized public tree already has a complete front page. Legacy
    # exports still render the historical tables from their original layout.
    if 'docs/RESULTS.md' in files:
        front=files['README.md'].decode().rstrip()+'\n'
        if replay_progress:
            front+='\nExport replay snapshot: '+str(replay_progress['checked_modules'])+'/'+str(replay_progress['required_modules'])+' proof-owner modules, observed '+replay_progress['observed_utc']+'. Full archive baseline replay remains pending.\n'
        return front
    stage1=files['docs/STAGE1-RESULTS.md'].decode();stage2=files['docs/STAGE2-MEASURE.md'].decode()
    archive_paths=sorted(p for p in files if re.fullmatch(r'docs/STAGE1-RH-ARCHIVE-\d{4}-\d{2}-\d{2}\.md',p))
    archive=files[archive_paths[-1]].decode()
    archive_tables=markdown_tables(archive)
    rows=[t for t in archive_tables if 'Tier' in t and 'Modules removed' in t]
    if not rows:raise ValueError('latest archive report has no tiered savings table')
    front=files.get('README.md',b'# Proof Reducer\n\nTools for measuring and reducing Lean proof projects with kernel gates.\n').decode()
    return (front.rstrip()+'\n\n'
      '## Stage 1\n\n'+markdown_tables(stage1)[0]+'\n\n'
      '[Stage 1 results and reproduction pins](docs/STAGE1-RESULTS.md).\n\n'
      '## Stage 2\n\n'+markdown_tables(stage2,'| Cumulative published S2')+'\n\n'
      '[Stage 2 measurements, pilots and limits](docs/STAGE2-MEASURE.md).\n\n'
      '## Verification policy\n\n'
      'The openai/math Nonvanishing and readable GRH results are at the accepted kernel tier. '
      'RH archive results are at the rebuilt-kernel tier: every rebuilt module is built and kernel-replayed, '
      'axioms are audited and target statements are compared exactly. Unchanged modules come from the pinned upstream build; '
      'full baseline replay is pending. This is not accepted kernel assurance for the archive.\n\n'
      +(f"Baseline replay at export time: {replay_progress['checked_modules']}/{replay_progress['required_modules']} proof-owner modules, observed {replay_progress['observed_utc']}.\n\n"if replay_progress else'Baseline replay at export time: not captured; this preview is not a release receipt.\n\n')+
      '## RH archive\n\n'+rows[0]+'\n\n'
      '[Archive report]('+archive_paths[-1]+'). Accepted, rebuilt-kernel and projected savings are separate tiers; pending baseline replay is not accepted kernel assurance.\n\n'
      '## Use and verification\n\n'
      'See [Stage 1](stage1/README.md), [Stage 2](stage2/README.md), and the [archive gate specification](docs/STAGE1-ARCHIVE-GATE.md). Compiler and input revisions are pinned in the reports. Use bounded standard Ubuntu runners only in the public release repository; keep private hosting disabled.\n\n'
      'This fresh-history source distribution excludes project archives, compiled baselines, caches and raw credentials. Evidence locations use portable placeholders. Sanitized evidence is a rendering: original hashes remain historical provenance, and EXPORT-MANIFEST.json maps original bytes to exported bytes. Re-run gates against the pinned inputs for independent validation.\n\n'
      'Apache License 2.0; see [LICENSE](LICENSE) and [NOTICE](NOTICE).\n')

def export(repo,revision,out,policy,report,replay_progress=None,public_ci=False):
    sys.path.insert(0,str(repo))
    from stage1.volume_guard import active
    guard=active()
    if guard is None:raise ValueError('external volume required for release scratch')
    guard.check(out.parent,need=3*1024**3);guard.check(report.parent,need=128*1024**2)
    if out.exists():raise ValueError('never replace an earlier export')
    blocked=json.loads(policy.read_text())['excluded_identifiers'];start=time.monotonic()
    if replay_progress:
        if not (type(replay_progress['checked_modules'])is int and type(replay_progress['required_modules'])is int and
                0<=replay_progress['checked_modules']<=replay_progress['required_modules'] and
                re.fullmatch(r'[0-9T:.+Z-]+',replay_progress['observed_utc'])):raise ValueError('invalid export replay progress')
        replay_progress={key:replay_progress[key]for key in ('checked_modules','required_modules','observed_utc')}
    ref=subprocess.check_output(['git','rev-parse','--verify',revision+'^{commit}'],cwd=repo,text=True).strip()
    entries=subprocess.check_output(['git','ls-tree','-r','-z',ref],cwd=repo).split(b'\0');out.mkdir()
    process=subprocess.Popen(['git','cat-file','--batch'],cwd=repo,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    manifest=[];omitted=[];files={};flags=[];counts={};total=0
    try:
        for i,entry in enumerate(entries):
            if not entry:continue
            meta,encoded=entry.split(b'\t',1);mode,kind,oid=meta.decode().split();rel=encoded.decode()
            if mode not in ('100644','100755')or kind!='blob':raise ValueError('nonregular export input: '+rel)
            if not rel.startswith(('stage1/','stage2/','docs/','scripts/','.github/'))and rel not in ('.gitignore','.gitattributes','LICENSE','NOTICE','README.md','proof-reducer','pyproject.toml','CITATION.cff','CHANGELOG.md','CONTRIBUTING.md','EXPORT-MANIFEST.json','ARCHIVE-REPLAY-PROGRESS.json'):raise ValueError('unreviewed export path: '+rel)
            if rel in ('EXPORT-MANIFEST.json','ARCHIVE-REPLAY-PROGRESS.json'):
                omitted.append(dict(path=rel,reason='regenerated export metadata'));continue
            if any(x in rel for x in blocked):omitted.append(dict(path_sha256=sha(rel.encode()),reason='excluded identifier in path'));continue
            if i%64==0:
                guard.check(out,need=256*1024**2)
                report.with_suffix('.progress.json').write_text(json.dumps(dict(processed=i,total=len(entries)-1,exported_files=len(manifest),wall_seconds=time.monotonic()-start))+'\n')
            process.stdin.write(oid.encode()+b'\n');process.stdin.flush();header=process.stdout.readline().decode().split();size=int(header[2]);raw=process.stdout.read(size)
            if process.stdout.read(1)!=b'\n'or len(raw)!=size:raise ValueError('incomplete source blob')
            try:expanded,layers=unpack(raw);text=expanded.decode('utf-8')
            except(UnicodeError,ValueError,OSError)as exc:
                omitted.append(dict(path=rel,bytes=size,sha256=sha(raw),reason='binary or unsupported evidence: '+type(exc).__name__));continue
            if b'\0'in expanded:
                omitted.append(dict(path=rel,bytes=size,sha256=sha(raw),reason='binary NUL'));continue
            portable=0
            if rel.endswith('.py'):text,portable=portable_python(text)
            clean,changes=sanitize(text,blocked)
            if public_ci and rel=='.github/workflows/stage1-fixtures.yml':
                if 'on:\n  workflow_dispatch:' not in clean:raise ValueError('unexpected manual workflow shape')
                clean=clean.replace('on:\n  workflow_dispatch:', 'on:\n  push:\n    branches: [main]\n  pull_request:\n  workflow_dispatch:',1)
                clean=clean.replace('# Hosted minutes require Os\'s explicit OK. Manual dispatch only.', '# Public release: bounded standard Ubuntu CI; private hosting remains disabled.')
            if portable:changes['portable_code_paths']=portable
            for k,n in changes.items():counts[k]=counts.get(k,0)+n
            data=clean.encode()
            for _ in range(layers):data=gzip.compress(data,compresslevel=6,mtime=0)
            dest=out/rel;dest.parent.mkdir(exist_ok=True,parents=True);dest.write_bytes(data);dest.chmod(int(mode,8)&0o777)
            manifest.append(dict(path=rel,source_git_blob=oid,source_sha256=sha(raw),export_sha256=sha(data),source_bytes=size,export_bytes=len(data),gzip_layers=layers,redactions=changes))
            if rel in ('README.md','docs/RESULTS.md','docs/STAGE1-RESULTS.md','docs/STAGE2-MEASURE.md')or re.fullmatch(r'docs/STAGE1-RH-ARCHIVE-\d{4}-\d{2}-\d{2}\.md',rel):files[rel]=clean.encode()
            if len(data)>5*1024**2:flags.append(dict(path=rel,kind='large compressed evidence'if layers else'large text',bytes=len(data),binary=False))
            total+=len(data)
    finally:process.stdin.close();process.stdout.close();process.wait()
    if process.returncode:raise ValueError('source blob reader failed')
    for required in ('LICENSE','NOTICE'):
        if not(out/required).is_file():raise ValueError('release requires '+required)
    (out/'README.md').write_text(readme(files,replay_progress))
    if replay_progress:(out/'ARCHIVE-REPLAY-PROGRESS.json').write_text(json.dumps(replay_progress,indent=2)+'\n')
    (out/'EXPORT-MANIFEST.json').write_text(json.dumps(dict(source_commit=ref,files=manifest,omitted=omitted,policy='sanitized copies; original source hashes retained as provenance'),indent=2)+'\n')
    remaining=[]
    for dest in sorted(out.rglob('*')):
        if not dest.is_file():continue
        expanded,_=unpack(dest.read_bytes());text=expanded.decode()
        for kind,pattern in [('secret',SECRET),('email',EMAIL),('personal_path',PERSONAL)]:
            for match in pattern.finditer(text):remaining.append(dict(path=str(dest.relative_to(out)),kind=kind,line=text.count('\n',0,match.start())+1,value_sha256=sha(match[0].encode())))
        if any(x in text for x in blocked):remaining.append(dict(path=str(dest.relative_to(out)),kind='excluded reference'))
    if remaining:raise ValueError('residual release findings: '+json.dumps(remaining[:20]))
    guard.check(out,need=256*1024**2)
    git_env=dict(os.environ,GIT_CONFIG_GLOBAL='/dev/null',GIT_CONFIG_NOSYSTEM='1',GIT_AUTHOR_NAME='Proof Reducer',GIT_AUTHOR_EMAIL='',GIT_COMMITTER_NAME='Proof Reducer',GIT_COMMITTER_EMAIL='')
    subprocess.run(['git','-c','init.templateDir=','init','-q','--initial-branch=main'],cwd=out,env=git_env,check=True)
    subprocess.run(['git','add','--all'],cwd=out,env=git_env,check=True)
    subprocess.run(['git','-c','core.hooksPath=/dev/null','commit','-qm','Initial tool and measurement release'],cwd=out,env=git_env,check=True)
    commits=int(subprocess.check_output(['git','rev-list','--count','HEAD'],cwd=out));remotes=subprocess.check_output(['git','remote'],cwd=out,text=True).splitlines()
    if commits!=1 or remotes:raise ValueError('export is not isolated fresh history')
    import resource
    result=dict(source_commit=ref,export_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=out,text=True).strip(),files=len(manifest)+2+bool(replay_progress),export_bytes=total,redactions=counts,remaining_findings=remaining,large_file_flags=flags,omitted=omitted,commits=commits,remotes=remotes,unpublished=True,replay_progress=replay_progress,wall_seconds=time.monotonic()-start,peak_self_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin'else 1024),internal_free=shutil.disk_usage(Path.home()).free,external_free=shutil.disk_usage(out).free)
    report.write_text(json.dumps(result,indent=2)+'\n');return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('repo','out','policy','report'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--revision',default='HEAD');p.add_argument('--replay-progress',type=Path,required=True)
    p.add_argument('--public-ci',action='store_true',help='enable push/PR triggers only in the isolated public export')
    a=p.parse_args();print(json.dumps(export(a.repo,a.revision,a.out,a.policy,a.report,json.loads(a.replay_progress.read_text()),a.public_ci)),flush=True)

if __name__=='__main__':main()

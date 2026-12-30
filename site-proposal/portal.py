"""Publish under the GitHub Pages project prefix. See PUBLISHING.md."""
import json
import os
import re
import shlex
import shutil
import subprocess
from html import escape as esc
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from lxml import html
import build as b
from content import MOVED,groups,labels,routes,make
from contract import contracts,specification

SITE='https://obartra.github.io/proof-reducer/'
PUBLIC=Path('public')
LAYOUT=b.template('header')
BRAND=LAYOUT.split('</a>')[0]+'</a>'
THEME=LAYOUT.split('<button id="theme"')[1].rstrip()
SECTIONS={k:name for name,items in groups.items() for k,_,_ in items}


def dump(file,obj):
    file.parent.mkdir(parents=True,exist_ok=True)
    file.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')


def plain(node):
    return ' '.join(node.text_content().split())


def markdown(el,url):
    tag=el.tag
    cls=el.get('class','')
    if tag in ['svg','button'] or cls in ['bar','num','track','columns','check']: return ''
    if cls=='tag':return ''
    if tag=='pre':
        code=el.text_content().strip()
        lang='json' if code.startswith('{') else 'lean' if code.startswith('import ') else 'sh' if code.startswith(('git ','python','proof-','lake ','uv ')) else 'text'
        return '\n\n```'+lang+'\n'+code+'\n```\n\n'
    if tag=='table':
        rows=[]
        for i,row in enumerate(el.iter('tr')):
            cells=[markdown(c,url).strip().replace('|','\\|') for c in row]
            rows.append('| '+' | '.join(cells)+' |')
            if not i:rows.append('| '+' | '.join(['---']*len(cells))+' |')
        return '\n\n'+'\n'.join(rows)+'\n\n'
    if cls=='tasks':return '\n\n'+'\n'.join('- '+markdown(node,url) for node in el)+'\n\n'
    if tag=='br':return ' '
    def clean(t):return re.sub(r'\s+',' ',t or '')
    value=clean(el.text)+''.join(markdown(child,url)+clean(child.tail) for child in el)
    if tag=='a':return '['+value.strip()+']('+urljoin(url,el.get('href'))+')'
    if tag=='code':return '`'+value+'`'
    if cls=='value':return '`'+value+'`'
    if cls=='name':return '\n\n'+value.strip()+'\n\n'
    if tag in ['h1','h2','h3','summary']:
        return '\n\n'+'#'*(int(tag[1]) if tag!='summary' else 3)+' '+value.strip()+'\n\n'
    if tag in ['p','li','aside','div','dt','dd','blockquote','figcaption','section']:
        return '\n\n'+value.strip()+'\n\n' if value.strip() else ''
    if tag in ['span','strong','b']:return value+' '
    return value


def link(url,title,current=False):
    return b.link(url,title,current)


def decorate(key,body,base,version,choices):
    path=urlsplit(base).path
    def href(k):return path+routes[k]
    def resolve(m):return 'href="'+href(m[1])
    body=re.sub(r'href="([a-z]+)\.html',resolve,body)
    body=body.replace('href=\'trim.html','href=\''+href('trim'))
    if version=='dev':
        body=body.replace('--branch v'+b.version,'--branch main')
    headings=[]
    # Preserve grid children and give template sections stable link targets.
    def heading(m):
        title=plain(html.fragment_fromstring(m[3],create_parent=True))
        target=m[1] or re.sub('[^a-z0-9]+','-',title.lower()).strip('-')
        headings.append((target,title))
        return f'<section id="{target}">{m[2]}<h2>{m[3]}</h2>'
    if key!='index':
        body=re.sub(r'<section(?: id="([^"]+)")?>(.*?)<h2>(.*?)</h2>',heading,body,flags=re.S)
    doc=html.fragment_fromstring(body,create_parent='main')
    title=plain(doc.find('.//h1')) if key!='index' else 'proof-reducer'
    summary=plain(doc.find('.//p[@class="lead"]'))
    group=SECTIONS.get(key)
    entries=[dict(title=labels[key],text=summary,url=href(key),group=group or 'Home')]
    for sec in doc.iter('section'):
        h=sec.find('.//h2')
        if h is None:continue
        name=plain(h)
        text=' '.join(plain(n) for n in sec.iter('p'))
        entries.append(dict(title=name,text=text[:400],url=href(key)+'#'+sec.get('id'),group=labels[key]))
    for row in doc.xpath('.//div[@class="option"]'):
        entries.append(dict(title=plain(row.find('.//h3')),text=plain(row.find('.//p')),url=href(key)+'#'+row.get('id'),group=labels[key]))
    md=markdown(doc,base+routes[key])
    md=re.sub(r'\n[ \t]*(?:\n[ \t]*)+','\n\n',md).strip()+'\n'
    if key=='index':md=md.replace(')[',')\n\n[')
    primary=''.join(link(href(items[0][0]),'Docs' if name=='Documentation' else name,group==name) for name,items in groups.items() if name!='Project')
    if key not in [items[0][0] for items in groups.values()]:
        primary=primary.replace('aria-current="page"','aria-current="location"')
    top=f'''<header>{BRAND.replace('index.html',href("index"))}
<nav class="primary" aria-label="Main">{primary}</nav>
<a href="{b.REPO}" class="repo">GitHub ↗</a>
<button id="open-search" aria-label="Search documentation" aria-haspopup="dialog"><svg width="17" height="17" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2"><circle cx="10" cy="10" r="7"/><path d="M15 15l7 7"/></svg><span>Search</span><kbd>/</kbd></button>
<button id="theme"{THEME}</header>'''
    if key!='index':
        siblings=''.join(link(href(k),label,k==key) for k,_,label in groups[group])
        outline=''.join(link('#'+ident,t) for ident,t in headings)
        if len(headings)>12:
            outline='<details><summary>All '+str(len(headings))+' sections</summary>'+outline+'</details>'
        rail=f'<div class="rail" data-pagefind-ignore><nav class="siblings" aria-label="{group}">{siblings}</nav><details class="section-menu"><summary>{group}</summary><nav aria-label="{group}">{siblings}</nav></details><nav class="outline" aria-label="On this page"><strong>On this page</strong>{outline}</nav></div>'
        intro,rest=body.split('</p></div>',1)
        ids=[k for k,_,_ in groups[group]]
        pos=ids.index(key)
        prev=link(href(ids[pos-1]),'← '+labels[ids[pos-1]]) if pos else '<span></span>'
        nxt=link(href(ids[pos+1]),labels[ids[pos+1]]+' →') if pos+1<len(ids) else ''
        for ident,t in headings:
            rest=rest.replace('</h2>',f'<a class="permalink" href="#{ident}" aria-label="Link to {esc(t)}">#</a></H2>',1)
        rest=rest.replace('</H2>','</h2>')
        options=''.join(f'<option value="{esc(v)}"'+(' selected' if v==version else '')+'>'+esc(v)+'</option>' for v in choices)
        controls=f'''<div class="tools" data-pagefind-ignore>
<select id="edition" aria-label="Documentation version">{options}</select>
<a href="{href(key)}index.md">Markdown</a><button id="copy-md">Copy Markdown</button><button id="copy-url">Copy link</button>
<a href="{b.REPO}/blob/{'main' if version=='dev' else version}/stage1/{'split.py' if key in ('split','large') else 'v01.py'}">CLI source ↗</a></div>'''
        body=intro+'</p>'+controls+'</div>'+rail+'<div class="reading">'+rest+f'<nav aria-label="Reading order" data-pagefind-ignore class="pager">{prev}{nxt}</nav></div>'
    footer='<footer><div><strong>proof-reducer</strong>'+link(href("changelog"),version)+link(b.REPO,'GitHub ↗')+link(b.REPO+'/blob/main/LICENSE','Apache 2.0')+'</div>'
    for name,keys in [('Start',['docs','reference','trouble','ci']),('Research',['benchmarks','guarantees','verify','limits']),('Project',['project','changelog','machine','pins'])]:
        footer+='<div><strong>'+name+'</strong>'+''.join(link(href(k),labels[k]) for k in keys)+'</div>'
    footer+='</footer>'
    notice=''
    if version=='dev' or b.version!=b.reviewed:
        notice=f'<aside class="notice">{"Development build. " if version=="dev" else ""}Examples are for v{b.reviewed}. {link(href("changelog"),"Check changes.")}</aside>'
    canonical=SITE+routes[key] if path.endswith('/latest/') else base+routes[key]
    markup=f'''<!doctype html>
<html lang="en" data-base="{path}" data-route="{routes[key]}" data-version="{version}"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} | proof-reducer</title><meta name="description" content="{esc(summary)}">
<link rel="canonical" href="{canonical}"><link rel="alternate" type="text/markdown" href="{href(key)}index.md">
<link rel="stylesheet" href="{path}{b.versioned_asset('style.css')}">
<link rel="stylesheet" href="{path}portal.css?v={digest('portal.css')}">
<script src="{path}{b.versioned_asset('ui.js')}"></script><script defer src="{path}portal.js?v={digest('portal.js')}"></script>
</head><body><a class="skip" href="#main">Skip to content</a>{top}{notice}
<main id="main" tabindex="-1" data-pagefind-body class="{'home' if key=='index' else 'article'}">{body}</main>
{footer}<dialog id="search" aria-label="Search documentation"><form method="dialog"><input type="search" aria-label="Search" autocomplete="off" placeholder="Find a task, option or field" autofocus><button value="close" aria-label="Close search">Esc</button></form>
<div role="status" id="result-count"></div><div id="matches"></div></dialog><div id="feedback" role="status"></div></body></html>'''
    return markup,md,entries,doc


def digest(file):
    return b.hashlib.sha256((b.HERE/file).read_bytes()).hexdigest()[:12]


def generate(prefix,version,source,split_source,choices):
    root=PUBLIC/prefix
    root.mkdir(parents=True,exist_ok=True)
    base=SITE+prefix
    spec,validate=specification(source,version,split_source)
    spec['base_url']=base
    spec['lean_versions']=list(b.pins)
    if version=='dev':
        adapter=(b.ROOT/'stage1/adapter.py').read_text()
        spec['lean_versions']=sorted(set(re.findall(r'leanprover/lean4:v([^"]+)"',adapter)))
    spec['help']=['proof-reducer --help','proof-reducer report --help','proof-reducer trim --help','proof-reducer split --help']
    spec['artifact_version']=1
    spec['evidence_revision']=b.REV
    spec['source']=b.REPO+'/blob/'+('main' if version=='dev' else version)+'/stage1/v01.py'
    schemas,samples=contracts(base)
    pages=make(spec,samples,base,version)
    for src in b.OUT.iterdir():
        if src.suffix in ('.css','.ttf','.js','.txt'):shutil.copy(src,root)
    for name in ['portal.css','portal.js']:shutil.copy(b.HERE/name,root)
    for name,schema in schemas.items():dump(root/'schemas'/(name+'.json'),schema)
    dump(root/'cli.json',spec)
    dump(root/'versions.json',dict(stable='v'+b.version,editions=choices,reviewed_evidence='v'+b.reviewed))
    search=[]
    examples=[]
    readme=(b.ROOT/'README.md').read_text()
    # Check the README's commands against the version that it installs, or against this checkout before a release.
    wanted=re.search(r'--branch v([\d.]+)',readme)[1]
    newer=tuple(map(int,wanted.split('.')))>tuple(map(int,b.version.split('.')))
    if (version=='dev')==newer:
        for block in re.findall(r'```sh\n(.*?)```',readme,re.S):
            for line in block.replace(chr(92)+chr(10),' ').splitlines():
                if line.startswith('proof-reducer ') and '--help' not in line:
                    validate(shlex.split(line)[1:])
    full=['# proof-reducer '+version]
    index=['# proof-reducer '+version,'','> Lean 4 project reduction. Report candidates are unverified. Only a successful trim checks the reduced project.','',
           '## Integration','',f'- [CLI metadata]({base}cli.json)',f'- [Examples]({base}examples.json)',f'- [Versions]({SITE}versions.json)']
    audits={}
    for key,path in routes.items():
        markup,md,entries,doc=decorate(key,pages[key],base,version,choices)
        loc=root/path
        loc.mkdir(exist_ok=True,parents=True)
        (loc/'index.html').write_text(markup)
        (loc/'index.md').write_text(md)
        full.append('Source: '+base+path+'index.md\n\n'+md)
        if key=='index' or path.count('/')==1:index.extend(['','## '+SECTIONS.get(key,'Overview'),''])
        index.append(f'- [{labels[key]}]({base}{path}index.md): '+entries[0]['text'])
        search.extend(entries)
        audits[path]=b.Audit(markup)
        for pre in doc.iter('pre'):
            cmd=pre.text_content()
            if not cmd.startswith('proof-reducer '):continue
            first=cmd.split('&&')[0].replace('\\\n',' ').strip()
            argv=shlex.split(first)[1:]
            if '--help' in argv:continue
            validate(argv)
            examples.append(dict(page=base+path,command=first,argv=['proof-reducer',*argv]))
        for span in doc.iter('h2'):
            if plain(span) not in md and not span.xpath('.//a'):raise ValueError((key,plain(span)))
    for old,key in MOVED.items():
        new=urlsplit(base).path+routes[key]
        (root/old).mkdir(exist_ok=True,parents=True)
        (root/old/'index.html').write_text(f'<!doctype html><html lang="en"><meta charset="utf-8"><title>Page moved</title><link rel="canonical" href="{base+routes[key]}"><meta http-equiv="refresh" content="0;url={new}"><a href="{new}">This page moved</a></html>\n')
    for path,audit in audits.items():
        for ref in audit.refs:
            url=urlsplit(urljoin(base+path,ref))
            if url.netloc!=urlsplit(SITE).netloc:continue
            if ref==SITE+path:continue
            target=url.path.removeprefix(urlsplit(base).path)
            if target in audits:
                if url.fragment and url.fragment not in audits[target].ids:raise ValueError((path,ref))
            elif not (root/target).is_file() and target not in ['sitemap.xml','llms.txt','llms-full.txt','examples.json']:
                raise ValueError((path,ref))
    dump(root/'examples.json',dict(receipts=samples,invocations=examples,receipt_kind='synthetic core fields'))
    dump(root/'search.json',search)
    (root/'llms-full.txt').write_text('\n\n'.join(full))
    (root/'llms.txt').write_text('\n'.join(index)+'\n')
    (root/'sitemap.xml').write_text('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+base+p+'</loc></url>' for p in routes.values())+'</urlset>')
    print(version,base,len(routes),'pages',len(search),'search entries',len(examples),'validated CLI examples')


def main():
    tag='v'+b.version
    choices={tag:'v/'+b.version+'/','dev':'dev/'}
    files=['stage1/v01.py','stage1/split.py']
    released=[subprocess.check_output(['git','show',tag+':'+f],cwd=b.ROOT,text=True) for f in files]
    dev=[(b.ROOT/f).read_text() for f in files]
    for prefix in ['', 'latest/', choices[tag]]:generate(prefix,tag,*released,choices)
    generate('dev/','dev',*dev,choices)


if __name__=='__main__':main()

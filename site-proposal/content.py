"""Pages shared by the HTML site and the Markdown export."""
from html import escape as e
import json
import re
import build as b
from contract import FIELDS,GROUPS

# Slug, relative directory, link label. Directory order defines the reading path.
groups = {
    "Documentation":[("docs","docs","Quickstart"),("comparison","docs/choose","Choose a tool"),("leanstrip","docs/from-lean-strip","Coming from lean-strip"),("extract","docs/extract","Extract a proof"),
      ("large","docs/large-projects","Split a large project"),
      ("review","docs/review","Find unused declarations"),("patches","docs/patches","Prepare patches"),
      ("protect","docs/protect","Protect public names"),("imports","docs/imports","Trim imports"),
      ("configuration","docs/configuration","Resources and caching"),("trouble","docs/troubleshooting","Troubleshooting"),
      ("ci","docs/automation","CI and automation"),("how","docs/method","How trim works")],
    "Reference":[("reference","reference","Overview"),("trim","reference/cli/trim","trim"),
      ("report","reference/cli/report","report"),("split","reference/cli/split","split"),("outputs","reference/outputs","Files and directories"),
      ("fields","reference/outputs/report-json","report.json"),("exit","reference/exit-codes","Exit codes"),
      ("pins","reference/compatibility","Lean compatibility"),("machine","reference/machine","Machine-readable docs")],
    "Benchmarks":[("benchmarks","benchmarks","Results"),("nf","benchmarks/nfweakpartition","NFWeakPartition")],
    "Verification":[("verify","verification","Verify a result"),("guarantees","verification/checks","Kernel checks"),
      ("limits","verification/limits","Limits and trust")],
    "Project":[("project","project","About and citation"),("changelog","project/changelog","Changelog")]
}
# Pages that moved. Old links keep working.
MOVED={"benchmarks/comparison/":"comparison","benchmarks/accuracy/":"review","benchmarks/performance/":"benchmarks","benchmarks/sardmoreira/":"benchmarks"}
routes={"index":""}
labels={"index":"proof-reducer"}
for group,items in groups.items():
    for key,path,label in items:
        routes[key]=path+"/"
        labels[key]=label


def a(key,text,fragment=""):
    return b.link(key+".html"+fragment,text)


def page(title,intro,parts):
    out=f'<div class="hero"><h1>{title}</h1><p class="lead">{intro}</p></div>'
    for name,heading,body in parts:
        out+=f'<section id="{name}"><div><h2>{heading}</h2>{body}</div></section>'
    return out


def p(text):
    return '<p>'+text+'</p>'


def workflow(title,intro,cmd,reason,check,next_step):
    return page(title,intro,[('run','Run',p(reason)+b.code(cmd)),('check','Check the result',p(check)),
                            ('next','Next step',p(next_step))])


SPLIT='proof-reducer split ./project --module Foo.Main'


INTRO={
    'trim':'Tries to remove code your theorems don’t use and has Lean check the result. Your own project never changes.',
    'report':'Lists what looks unused, with the file and line of each item. It removes nothing.',
    'split':'Looks for imports you can cut to make a large module easier to build. It takes seconds and builds nothing.'}
# Heading, explanation, command and the part of it to point out.
RECIPES={
    'trim':[
        ('Use a Comparator file','If your project has only one, run <code>proof-reducer trim</code> in the project folder with no options. If it has several, choose one.','proof-reducer trim --comparator ./entries/A/comparator.json','--comparator ./entries/A/comparator.json'),
        ('Get a result sooner','Lean checks the result, but not the proofs in the original project.','{} --quick','--quick'),
        ('Keep several theorems','Repeat <code>--target</code>.','{} --target Namespace.other','--target Namespace.other'),
        ('Keep other names too','List them in a text file, one per line.','{} --keep ./keep.txt','--keep ./keep.txt'),
        ('Get patches for your own project','Use this to clean up a project that you maintain. By default, patches focus on groups of numbered names. Add <code>--profile extract</code> to consider other unused declarations too.','{} --emit-patches ./patches','--emit-patches ./patches'),
        ('Leave public names alone','Remove only private declarations.','{} --only internal','--only internal'),
        ('Remove unneeded imports as well','This adds a rebuild.','{} --trim-imports','--trim-imports'),
        ('Continue a run that stopped','Repeat the same command and add <code>--resume</code>.','{} --resume','--resume'),
        ('Leave room for other work','Limit the cores and memory it uses.','{} --jobs 2 --memory-gib 8','--jobs 2 --memory-gib 8')],
    'report':[
        ('Get a quick list','If you’ve already run <code>lake build</code>, skip the build and the checks.','{} --fast','--fast'),
        ('See what patches would remove','<code>cleanup</code> is the setting that patches use.','{} --profile cleanup','--profile cleanup'),
        ('Look at private names only','','{} --only internal','--only internal'),
        ('Keep other names too','List them in a text file, one per line.','{} --keep ./keep.txt','--keep ./keep.txt')],
    'split':[
        ('Save the change as a patch','Apply it with <code>git apply</code>, then build the module as usual. '+'Lean checks the proof when you build it.','{} --patch ./split.patch','--patch ./split.patch')]}
AFTER={
    'trim':'<strong>kernel tier passed</strong> means Lean rechecked the proofs and the tool confirmed that the target statements match. Open <code>./trimmed</code> to see the Lake project. Deleting <code>./trimmed.proof-reducer</code> breaks that link.',
    'report':'Open <code>report.md</code> in the new folder. These are suggestions. Only <code>trim</code> checks that the theorems still hold without them.',
    'split':'It prints how many files the module imports now and how many it would import after the change.'}


def example(command,point):
    block=b.code(command)
    return block.replace(' '+e(point)+'</pre>',' \\\n  <b>'+e(point)+'</b></pre>') if point else block


def readable(key,value):
    if key.endswith('-seconds') and value%3600==0:return f'{value:,} ({value//3600} hours)'
    if key.endswith('-bytes') and value%10**9==0:return f'{value:,} ({value//10**9} GB)'
    return f'{value:,}'


def option(key,item):
    name=key.lstrip('-')
    notes=[]
    default=item.get('default_text')
    if default is None and item['default'] not in (None,False,True,'',[],'automatic'):
        default=readable(key,item['default']) if type(item['default'])==int else item['default']
    if item['required']:notes.append('Required')
    elif default:notes.append('Default: '+e(str(default)))
    def flags(names):return ' or '.join(b.link('#'+x[2:],x) for x in names)
    if item['requires']:notes.append('Needs '+flags(item['requires']))
    if item['conflicts']:notes.append('Can’t be used with '+flags(item['conflicts']))
    if item.get('experimental'):notes.append('Experimental')
    value=f' <span class="value">{e(item["value"])}</span>' if item.get('value') else ''
    description=re.sub(r'(?<![\w-])(--[a-z-]+[a-z]|extract|cleanup|lake build|lake update)(?![\w-])',r'<code>\1</code>',e(item['description']))
    return (f'<div class="option" id="{name}"><div class="name"><h3>{key}</h3>{value}</div><div>'+p(description)+
            ('<p class="meta">'+' · '.join(notes)+'</p>' if notes else '')+'</div></div>')


def command_page(cmd,options):
    base={'trim':b.trim,'report':b.report,'split':SPLIT}[cmd]
    parts=[('usage','Start here',b.code(base)+p(AFTER[cmd]))]
    if cmd=='split':parts[0]=('usage','Start here',b.code(base)+p(AFTER[cmd]+' '+a('large','Read the full guide.')))
    recipes=''.join('<div class="recipe"><h3>'+title+'</h3>'+(p(text) if text else '')+example(line.format(base),point)+'</div>' for title,text,line,point in RECIPES[cmd]
                    if point.split()[0] in options)
    parts.append(('tasks','Common tasks','<div class="recipes">'+recipes+'</div>'))
    listed=set()
    groups_here=GROUPS if cmd!='split' else [('Options',list(options))]
    for title,keys in groups_here:
        found=[k for k in keys if k in options]
        listed.update(found)
        if not found:continue
        body='<div class="options">'+''.join(option(k,options[k]) for k in found)+'</div>'
        if title=='Rarely needed':
            body='<details class="more"><summary>Show '+str(len(found))+' options</summary>'+body+'</details>'
        parts.append((title.lower().replace(' ','-'),title,body))
    if listed!=set(options):raise ValueError(('Unlisted options',cmd,set(options)-listed))
    parts.append(('more','See also',p(' · '.join([a('outputs','What’s in the output'),a('exit','Exit codes'),a('pins','Supported Lean versions'),a('trouble','Troubleshooting')]))))
    return page(cmd,INTRO[cmd],parts)


def make(spec,samples,base,version):
    out={key:body for key,body in b.bodies.items() if key in routes}
    if version=='dev':
        rows=[row for pin,row in zip(b.pins,b.pin_rows) if pin in spec['lean_versions']]
        for pin in spec['lean_versions']:
            if pin in b.pins:
                continue
            scope='Target export' if [int(n) for n in pin.split('-')[0].split('.')]>=[4,35] else 'Root modules'
            rows.append([b.link(b.REPO+'/blob/main/stage1/adapter.py',pin),
                         'Candidate' if '-rc' in pin else 'Stable',scope,'None listed'])
        label='Supported Lean versions'
        headings=['Lean','Channel','Stock replay','Comparator test']
        out['pins']=out['pins'].replace(b.table(label,headings,b.pin_rows),
                                         b.table(label,headings,rows))
        out['limits']=out['limits'].replace(b.pin_list,', '.join(spec['lean_versions']))
        out['docs']=out['docs'].replace(b.link(b.REPO+'/releases/tag/v'+b.version,'v'+b.version),
                                         b.link(b.REPO+'/tree/main','the development version'))
        if '--quick' in spec['commands']['trim']:
            out['how'] += p('With <code>--quick</code>, Lean builds the result, and nanoda, an independent checker that ships with Lean, checks its proofs again. The original’s proofs aren’t checked. Use the default run if you need both checked.')
            out['how'] += p('To have Lean’s own kernel check a quick result, run <code>lake comparator --config comparator.json</code> in it. This needs Lean 4.35 or later and a Comparator file. On macOS it has no sandbox, so add <code>--inadvisably-no-sandbox</code> only for a project that you trust. Without a Comparator file, run <code>trim</code> again without <code>--quick</code>.')
        if '--quiet' in spec['commands']['trim']:
            out['how'] += p('Removing code can also remove a hidden helper that Lean made for something else. Then <code>trim</code> puts that code back and builds again. Files with nothing left in them go too.')
        if '--recheck-dependencies' in spec['commands']['trim']:
            out['pins']=out['pins'].replace(b.fresh_scope,
                'Lean checks each project module and can reuse a fresh check of unchanged imports. Use <code>--recheck-dependencies</code> to check those imports again.')
    for key in list(out):
        out[key]=out[key].replace('commands.html','reference.html')
    figure=b.template('figure').strip()
    hero=f'''<div class="hero"><div><div class="tag">Lean 4 &nbsp; {a('changelog',version)}</div>
    <h1>Trim a<br><span>Lean project</span></h1>
    <p class="lead">Remove code that your Lean 4 theorems don’t need. Lean checks the result.</p>
    <div class="actions"><a class="btn" href="docs.html">Quickstart →</a>{a('reference','CLI reference')}</div></div>{figure}</div>'''
    jobs=[('Get a smaller project that keeps your theorems','trim','extract'),('See what looks unused','report','review'),
          ('Make a very large project small enough to build','split','large'),
          ('Get a quick list from an existing build','report --fast','review'),('Get patches for your own project','trim --emit-patches','patches'),
          ('Remove unneeded imports as well','trim --trim-imports','imports')]
    tasks=''.join(f'<a href="{key}.html"><span>{title}</span><code>{cmd}</code><span aria-hidden="true">→</span></a>' for title,cmd,key in jobs)
    best=b.results[0]
    table=b.table(best['name'],[best['name'],'Before','After'],[
        ('Files',*[f'{n:,}' for n in best['files']]),('Lines of code',*[f'{n:,}' for n in best['lines']])])
    out['index']=hero+f'''
    <section id="workflows" class="split"><div><h2>What you can do</h2>
    {b.code(b.trim)}<p>Use a trusted project. Lake can run its code. Replace the path and theorem name. Your checkout stays unchanged.</p></div><div class="tasks">{tasks}</div></section>
    <section id="results" class="split"><div><h2>What it saves</h2>{a('benchmarks','More results →')}</div>
    <div>{table}<p>For this theorem, <code>split</code> first reduced the number of imported files. Then <code>trim</code> removed more code. The file counts show the effect of <code>split</code>. The line counts cover both steps.</p></div></section>
    <section id="checks" class="split"><div><h2>What Lean checks</h2>{a('verify','Verify a result →')}</div>
    <div><p>When <code>trim</code> succeeds, the smaller project builds, Lean’s kernel has checked its proofs again, and your theorems say exactly what they did before with no new axioms.</p>
    <p>The result may still contain unused code. Projects that import yours may need names that were removed. {a('protect','Protect those names')} and test those projects separately.</p>
    {a('guarantees','Exact checks')} · {a('limits','Limits and trust')}</div></section>
    <section id="requirements" class="split"><div><h2>Before you run</h2>{a('docs','Install proof-reducer →')}</div>
    <div><p>macOS or Linux, Python 3.11+, Git, curl and tar with zstd. {a('pins','Check your Lean version')}.</p>
    <p>A small project takes minutes and a large one takes hours. Keep at least 15 GB of disk space free, and more for a large project. You can {a('trim','limit the cores and memory','#speed-and-limits')} it uses.</p>
    <p>Building a Lean project can run its code, so only use projects you trust.</p></div></section>'''
    out['extract']=page('Extract a proof','Choose every theorem you want to keep before you run the command. The tool also keeps what those theorems depend on.',[
        ('targets','Which results should I keep?',p(
            'List every result the project claims. Read the README and the paper, then match each claim to a declaration in the statement files. A theorem can be an important result even if no other proof uses it.')+p(
            'In one project, choosing only theorems named <code>paper_...</code> made 46 of 109 files look unnecessary. When we included every result listed in the project’s notes, all 109 files were needed.')+p(
            'Repeat <code>--target</code> for each result or pass <code>--target ./comparator.json</code> if that file lists them all. Use '+a('protect','a keep file')+' for other names that callers need.')),
        ('run','Run',p('Replace the path and names. Omit the second target for a single theorem. For a monorepo, add <code>--subdir lean</code> if the package is under <code>lean/</code>.')+b.code(b.trim.replace(' --out',' --target Namespace.other --out'))),
        ('check','Check the result',p('<code>kernel tier passed</code> means Lean rechecked the proofs and the tool confirmed the target statements match. Check the <code>target</code> list in <code>./trimmed.proof-reducer/report.json</code> for missing results. The same folder holds the project that <code>./trimmed</code> links to. Deleting it removes the project.')),
        ('next','Share the project',p('Copy the files that the link points to into a clean directory and build there. '+a('verify','Check a submission.')))])
    out['large']=page('Split a large project','Some proofs need a lot of memory only because they import files they barely use. <code>split</code> cuts those imports before the first build.',[
        ('preview','See the savings',b.code(SPLIT)+p('The command reads source text, so it takes seconds and builds nothing. <code>--module</code> is the module that holds the theorem you want.')),
        ('apply','Apply the patch',b.code(SPLIT+' --patch ./split.patch')+p('Then run these from the root of the Git repository. If the Lake project is in a subdirectory, run <code>lake build</code> there.')+
         b.code('git apply ./split.patch\nlake build Foo.Main')),
        ('check','Check the result',p('Lean checks the proof when you build it. Compare the theorem’s statement and axioms with the original. Then use '+a('trim','trim')+' to remove the unused code that remains.')),
        ('changes','What it changes',p('Connector files hold only theorems that link other results. Importing one brings in whatever any of its theorems needs. The command moves the theorems that your module uses into a new file with only the imports they need. The original file imports the new one, so other modules keep every theorem.')),
        ('results','Examples',p('Both examples are from '+b.link('https://github.com/openai/math/tree/25d68c071b4859f800ddbe07a3d51f37830104d2','openai/math')+'.')+
         b.table('Project files imported',['Theorem','Before','After'],[('Four exponentials','4,808','690'),('Schanuel','5,985','1,886')])+
         p('The smaller four exponentials version built in 23 minutes on a 2-core machine with 8 GB of memory. The largest process used 2.9 GiB. '+b.link(b.REPO+'/blob/main/docs/SPLIT.md','Details'))),
        ('limits','Limits',p('Most projects have no files of this kind, and for those the command changes nothing. In openai/math it cut more than 20% of the files for 5 of 226 larger proofs. It reports names that it couldn’t find, and you may need to add an import by hand. One large file that your proof uses will stay.'))])
    out['review']=workflow('Find unused declarations','Start with a report if you want to inspect candidates before changing any files.',b.report,
        'A regular report builds and checks your original project. Add <code>--fast</code> only after building the local checkout. Fast mode trusts existing compiled data.',
        'Open <code>review/report.md</code> for names and source spans. Use <code>review/report.json</code> for automation. Lean may still need a name to understand notation or infer a type.',
        a('patches','Test deletions in patch mode')+' or '+a('protect','restrict the search to private commands.'))
    out['patches']=workflow('Prepare patches','Keep the original Lake configuration and package layout.',b.trim+' --emit-patches ./patches',
        'Start from a clean, committed checkout. Add a keep file if clients depend on other public declarations.',
        'The complete series is applied to a private checkout and checked. A subset requires a fresh check. Read the changes and test projects that import yours before merging.',
        'Share the actual patch files behind the link. '+a('nf','See an example with 10,874 removals.'))
    if '--include' in spec['commands']['trim']:
        out['patches'] += b.code(b.report+' --profile cleanup') + b.code(b.trim+' --emit-patches ./patches --include Namespace.helper')
        out['patches'] += p('Patch output defaults to <code>cleanup</code>. Preview it with <code>report --profile cleanup</code>. '
            'Cleanup considers unused names in families of at least 20 project declarations with the same pattern after replacing runs of digits. '
            'Cleanup sets aside names whose last component contains a statement word such as theorem, lemma or claim, and names with at most two letters. A handwritten name can match this pattern too. Review each patch before applying it. Use <code>--include</code> with an exact name or module for other choices, or <code>--profile extract</code> for all eligible declarations. '
            'Use <code>--trim-imports</code> to check imports even when cleanup selects no declarations. Import changes must pass the final checks. If neither check finds a change, cleanup writes only a report.')
        out['review'] += p('Reports default to <code>extract</code>. Full names can appear in prose. Short declaration names and unique module suffixes need backticks. Cleanup leaves documented declarations and modules for review. Extract uses mentions as labels only.')
        out['review'] += p('Commit <code>.proof-reducer-keep</code> at the project root to protect names across runs. These entries combine with <code>--keep</code> and override includes.')
    out['protect']=workflow('Protect public names','Use a keep file for named entry points, or limit changes to private commands.',
        b.trim+' --keep ./keep.txt','Put one fully qualified name per line in <code>keep.txt</code>. Blank lines and # comments are allowed. Unknown names stop the run.',
        'The listed names and their compiled dependencies are protected. For a wider restriction, replace the keep option with <code>--only internal</code>. This preserves public commands and the module layout.',
        a('limits','Review what the checks cover')+' and build dependent packages separately.')
    out['imports']=workflow('Trim imports','Check direct imports after selecting declarations.',b.trim+' --trim-imports',
        'You can’t combine this option with <code>--slow</code> or <code>--only internal</code>.',
        'Read <code>import_trimming</code> in the report to see which imports changed. The extra rebuild checks import order. The counts cover retained project files and exclude generated entry points.',
        a('trim','Option details','#trim-imports')+' · '+a('patches','Combine with patch mode'))
    out['trouble']=page('Troubleshooting','Start with the message in your terminal. If it names a log file, open that file for the first error. A run that stops early may have no report.',[
        ('build','My project won’t build',p('If you see <code>build-modules failed, see</code> followed by a path, open that log. For a project you trust, run <code>lake build</code> in the original project with its own Lean version. Lake can run project code. Fix the first error there before trying again. If the original builds, compare the failing module and dependency versions in the log.')),
        ('target','Cannot find my theorem',p('<code>Cannot find Namespace.main in the project. Use its full name, including the namespace</code> means the name didn’t resolve. Replace the example with your theorem’s '+a('docs','full name','#find-the-name-lean-uses')+'. Check that the project path points to the right Lake package.')),
        ('sorry','My theorem uses sorry',p('If <code>forbidden axioms on</code> lists <code>sorryAx</code>, the proof depends on an unfinished proof. In Lean, run <code>#print axioms Namespace.main</code> with your theorem’s name. Check the lemmas it uses too. Complete the missing proof before retrying.')),
        ('slow','The run seems stuck',p('A build or a proof check can take a long time. Look at the latest log for progress. A failed group of deletions can trigger several smaller builds. See '+a('how','what happens during a run')+' and check your '+a('configuration','time limits','#time-memory-and-disk')+'.')),
        ('memory','Lean stopped for lack of memory',p('If the message says <code>GiB aggregate RSS exceeded</code> or <code>GiB aggregate memory footprint exceeded</code>, fewer simultaneous jobs can help. Resume with <code>--jobs 1</code>. If the original project is too large to build, try '+a('large','split')+'.')),
        ('download','A download failed',p('For <code>git-clone failed, see</code>, check the URL and your access to the repository. For <code>download-toolchain failed, see</code>, check the network error in the log before retrying. If you see <code>Lean archive SHA-256 mismatch</code>, don’t use the archive. Check the download source and retry with a fresh output path.')),
        ('rejected','The final checks rejected the result',p('<code>Final result has no passing mandatory kernel gate</code> means the tool couldn’t confirm the result. Don’t share it as checked. Read <code>error</code> in the run’s <code>report.json</code> and the last failed log. Keep the original project and report the failure with the target name and Lean version. Remove private details first.')),
        ('resume','Resume an interrupted run',p('Keep the folder beside the output. It holds <code>checkpoint.json</code>, which records where to continue. If you see <code>--resume requires the original checkpoint</code>, restore that folder or start again with a fresh output path. For the Quickstart example with your own project, use the same version and repeat the original command with <code>--resume</code>, even if the output link hasn’t appeared.')+b.code(b.trim+' --resume')),
        ('out','Output already exists',p('If you see <code>--out must not exist</code> or <code>run state exists</code>, resume the previous run or choose an unused <code>--out</code> path. For patches, choose a fresh patch path too.')),
        ('compiled','Missing compiled targets',p('<code>report --fast requires a locally compiled project</code> means you need to run <code>lake build</code> first in a trusted checkout. For Git URLs, omit <code>--fast</code>.')),
        ('disk','Not enough disk space',p('For <code>insufficient free working space at</code>, free space on the drive named in the message. Check the cache drive too. Other programs can use up space during a run. For <code>run workspace allocation cap reached</code>, check '+a('configuration','your disk limits','#time-memory-and-disk')+'.')),
        ('pin','Unsupported Lean toolchain',p('Compare <code>lean-toolchain</code> with the '+a('pins','supported Lean versions')+'. A release candidate and a final release are different. If you upgrade Lean, rebuild and check the original project with that version first.')),
        ('empty','Nothing was removed',p('Check the report for names you protected, changes the tool had to undo and time limits. Some unused code may remain even if the tool found no safe changes.'))])
    if '--quiet' in spec['commands']['trim']:
        out['trouble']=page('Troubleshooting','Every error says what went wrong and what to do next. Search this page for the first line of yours.',[
            ('agent','Ask a coding agent to fix it',p('Most errors end with a short prompt. Copy the whole message, from <code>proof-reducer:</code> to the end, and paste it into a coding agent. It works in a web chat too, because the message includes the error and your command.')+
             p('The prompt tells the agent not to change your theorems or use <code>sorry</code>, and to show you any bug report before you post it. The message contains your paths, so read it before you share it.')),
            ('build','Your project doesn’t build, so nothing was trimmed',p('The message shows Lean’s first error. Run <code>lake build</code> in the original project and fix it there. If the project builds on its own, compare its Lean version and dependencies with the ones in the log.')),
            ('target','Cannot find my theorem',p('<code>Cannot find Namespace.main in the project.</code> Use the '+a('docs','full name','#find-the-name-lean-uses')+'. If a similar name exists, the message suggests it. Check that the project path points to the right Lake package.')),
            ('sorry','A requested proof depends on sorry',p('A proof that your theorem uses is unfinished. In Lean, run <code>#print axioms Namespace.main</code> with your theorem’s name. Check the lemmas it uses too. Complete the missing proof, then start a new run.')),
            ('slow','The run seems stuck',p('The run prints each step as it starts. A build or a proof check can take a long time, and after a minute without news it prints <code>Still working</code>. Use <code>--quiet</code> to hide these lines. A failed group of deletions can trigger several smaller builds. See '+a('how','what happens during a run')+' and your '+a('configuration','time limits','#time-memory-and-disk')+'.')),
            ('memory','The run ran out of memory',p('Use a smaller <code>--jobs</code>, or a larger <code>--memory-gib</code> if the machine has more to give. If you see <code>The system stopped the build</code>, other programs may have needed the memory. If the original project is too large to build, try '+a('large','split')+'.')),
            ('time','There isn’t enough time left',p('The tool stops early if the final checks wouldn’t fit in the time limit. Start again with a larger <code>--max-seconds</code>. If the message names <code>--baseline-seconds</code>, raise that too.')),
            ('download','A download failed',p('Check your connection, the address and your access to the repository. If you see <code>Lean archive SHA-256 mismatch</code>, don’t use the archive. Check the download source and start a new run.')),
            ('rejected','The trimmed project failed a final check',p('Your project is unchanged and no result was published. This is usually a problem in proof-reducer. '+b.link(b.REPO+'/issues','Report it')+' with the target name, the Lean version and the failed check. Remove private details first.')),
            ('bug','This looks like a bug in proof-reducer',p('Please '+b.link(b.REPO+'/issues','report it')+'. The log has the details. Check it for private paths before you share it.')),
            ('resume','Resume an interrupted run',p('Repeat the same command with <code>--resume</code>. Keep the folder beside the output, because it records where to continue. If the project changed since then, start a new run. The message gives you the command.')+b.code(b.trim+' --resume')),
            ('out','This output path already has files',p('Use the command in the message. It continues the previous run if that’s possible, or starts a new one in an unused folder. For patches, choose a fresh patch path too.')),
            ('compiled','The compiled project is unavailable',p('<code>report --fast</code> reads a finished build. Run <code>lake build</code> in the project first, or omit <code>--fast</code>.')),
            ('disk','The run needs more available disk space',p('The message shows how much is free. Check the drive with the output and the one with the cache. Other programs can use up space during a run. If you see <code>The run reached its disk usage limit</code>, raise <code>--max-run-bytes</code>.')),
            ('pin','Lean isn’t supported',p('Compare <code>lean-toolchain</code> with the '+a('pins','supported Lean versions')+'. The message names the closest one. A release candidate and a final release are different. If you upgrade Lean, build the original project with that version first.')),
            ('empty','Nothing was removed',p('Check the report for names you protected, changes the tool had to undo and time limits. Some unused code may remain even if the tool found no safe changes.'))])
    if '--lake-update' in spec['commands']['trim']:
        out['trouble'] += '<section id="dependency-setup"><div><h2>Imports missing from a patched dependency</h2>'+p('A project can patch its dependencies in a hook that runs only with <code>lake update</code>. A fresh copy then misses those changes, and the original project fails to build with errors such as unknown module prefix or bad import. Add <code>--lake-update</code> to a new run.')+b.code(b.trim+' --lake-update')+p('Locked revisions and project files must stay the same. The final checks require identical dependency changes.')+'</div></section>'
    out['project']=page('Project','proof-reducer is an open-source Lean 4 tool by Oscar Bartra.',[
        ('cite','Citation',p('Name the version you used. '+b.cite('Citation metadata','CITATION.cff'))),
        ('contribute','Contributing',p('Include the tool version, Lean version, target, minimal reproducer and relevant error. Redact local paths and private inputs. '+b.link(b.REPO+'/issues','Open an issue')+' · '+b.link(b.REPO+'/pulls','Pull requests'))),
        ('license','License',p(b.cite('Apache 2.0','LICENSE')+' · '+b.link(b.REPO+'/blob/main/NOTICE','Attributions')))])
    out.update(reference_pages(spec,samples,base))
    if '--quiet' in spec['commands']['trim']:
        out['exit']=out['exit'].replace('look for <code>error</code>.','<code>error_code</code> and <code>error_hint</code> say what went wrong and what to try. <code>error_prompt</code> is a '+a('trouble','prompt for a coding agent','#agent')+'.')
    NF_LIST=r"""<ul style="overflow-wrap:anywhere">
<li><code>LeanPool.NFWeakPartition.Submission.problem_NF_proves_not_WPP</code></li>
<li><code>NFChoice.Foundation.NFStandard.NF_proves_not_WPP</code></li>
<li><code>NFChoice.Foundation.NFStandard.models_NF_iff_literalHailperinNF</code></li>
<li><code>NFChoice.Foundation.NFStandard.nf_literalHailperin_deductivelyEquivalent</code></li>
<li><code>NFChoice.Foundation.NFStandard.models_NF_iff_HailperinNF</code></li>
<li><code>NFChoice.Foundation.NFStandard.nf_hailperin_deductivelyEquivalent</code></li></ul>"""
    NF_CMD=r"""git clone --no-checkout https://github.com/leanpool/lean-pool.git lean-pool
git -C lean-pool sparse-checkout set --no-cone '/*' '!/LeanPool/*' '/LeanPool/NFWeakPartition.lean' '/LeanPool/NFWeakPartition/' '!/LeanPool/NFWeakPartition/Challenge.lean'
git -C lean-pool checkout --detach 29f0f1ef24a2f179d87623622d46b81804752e74
printf '%s\n' main > keep.txt
proof-reducer trim ./lean-pool \
  --out ./reduced \
  --emit-patches ./patches \
  --max-seconds 14400 \
  --baseline-seconds 7200 \
  --max-run-bytes 100000000000 \
  --build-growth-bytes 16000000000 \
  --merged \
  --keep ./keep.txt \
  --timings \
  --profile cleanup \
  --jobs 1 \
  --memory-gib 24 \
  --toolchain-dir "$SDK" \
  --cache-dir ./cache \
  --target LeanPool.NFWeakPartition.Submission.problem_NF_proves_not_WPP \
  --target NFChoice.Foundation.NFStandard.NF_proves_not_WPP \
  --target NFChoice.Foundation.NFStandard.models_NF_iff_literalHailperinNF \
  --target NFChoice.Foundation.NFStandard.nf_literalHailperin_deductivelyEquivalent \
  --target NFChoice.Foundation.NFStandard.models_NF_iff_HailperinNF \
  --target NFChoice.Foundation.NFStandard.nf_hailperin_deductivelyEquivalent"""
    out['benchmarks']=benchmarks()
    out['comparison']=choose()
    out['leanstrip']=from_lean_strip('--comparator' in spec['commands']['trim'])
    out['nf']=page('NFWeakPartition','Cleanup removed 1,004,244 tokens (6.60%) and 98,680 counted lines (5.46%) from the six targets and their local imports.',[
        ('scope','Six targets',NF_LIST+p('The submission theorem, the foundation result and four equivalences were all preserved.')),
        ('result','What changed',p('The patch removed 10,874 numbered, generated-looking lemmas across 61 files. None of the six results uses them. It left 307 other declarations for review. The closure went from 15,206,059 to 14,201,815 tokens and from 1,806,034 to 1,707,354 counted lines. Blank lines do not count.')+
         p('Across the selected package, tokens fell from 15,207,028 to 14,202,784 and counted lines from 1,806,858 to 1,708,178. This excludes other LeanPool projects.')),
        ('checks','Verification',p('The original, the reduced project and a clean copy with the patches applied passed kernel checks. Each also passed fresh replay for all three target modules, nine checks in total. The submission theorem’s replay covered 3,161 modules.')),
        ('fresh','Fresh replay',p('Each cell gives the number of modules, the declarations eligible for replay and the elapsed seconds for one successful stock leanchecker --fresh run. The three import closures overlap.')+
         '<div class="fresh-replay" role="region" aria-label="Fresh replay results" tabindex="0"><table><thead><tr><th>Target module</th><th>Original</th><th>Reduced</th><th>Applied patches</th></tr></thead><tbody>'
         '<tr><th>Equivalence</th><td>2,493 · 237,862 · 75.1 s</td><td>2,493 · 237,862 · 73.8 s</td><td>2,493 · 237,862 · 74.1 s</td></tr>'
         '<tr><th>NotWPP</th><td>3,159 · 344,211 · 89.1 s</td><td>3,159 · 325,655 · 87.9 s</td><td>3,159 · 325,655 · 87.8 s</td></tr>'
         '<tr><th>Submission</th><td>3,161 · 344,219 · 89.2 s</td><td>3,161 · 325,663 · 87.8 s</td><td>3,161 · 325,663 · 87.6 s</td></tr>'
         '</tbody></table></div>'),
        ('build','Single build observations',p('With one worker, compiled dependencies and no compiled project modules, <code>lake build LeanPool</code> took 1,458.1 seconds on the original and 1,264.2 seconds after applying the patches. Each build ran once.')),
        ('command','Reproduce the cleanup',p('Use proof-reducer v0.6.0 with Lean 4.36.0. The <code>keep.txt</code> file protects only the entry point <code>main</code>. Dropping all 12 manual entries for mutual blocks left the same 10,874 names, with none added or lost. Set <code>SDK</code> to the Lean installation directory. Start in an empty directory. Only local paths have been replaced in the command. The sparse checkout excludes the challenge stub.')+b.code(NF_CMD))])
    assert set(out)==set(routes)
    return out


def benchmarks():
    rows=[]
    for r in b.results:
        before,after=r['lines']
        details=a('nf','Details') if r['details']=='nf' else b.link(b.REPO+'/blob/main/'+r['details'],'Details')
        files=f"{r['files'][0]:,} → {r['files'][1]:,} files" if r['files'] and r['files'][0]!=r['files'][1] else ''
        cost=f"Took {r['time']} and {r['memory']} of memory" if r['time'] else ''
        extra=' · '.join(x for x in [files,cost,'v'+r['version'],details] if x)
        rows.append(f'''<div class="result"><div><h3>{b.link(r["source"],r["name"])}</h3><p>{r["kept"]} · <code>{r["how"]}</code></p></div>
        <strong>{1-after/before:.1%}</strong>
        <div class="track" aria-hidden="true"><span style="width:{100*(1-after/before):.2f}%"></span></div>
        <p class="lines">{before:,} → {after:,} lines</p><p class="meta">{extra}</p></div>''')
    return page('Results','How much smaller real projects get, and what it costs in time and memory.',[
        ('removed','Code removed','<div class="results">'+''.join(rows)+'</div>'),
        ('reading','How to read this',p('Every result passed all of the '+a('guarantees','checks')+', and its theorems have the same statements as before. Lines don’t include blank lines, comments or dependencies such as Mathlib.')+
         p('How much you save depends on the project. A tidy one has little to remove. In a project by AxiomMath, <code>trim</code> removed '+b.link(b.REPO+'/blob/main/docs/AXIOMMATH.md','only 12 of 5,051 lines')+'.')+
         p('Times are from one Mac that was also doing other work, so treat them as a rough guide.'))])


def choose():
    strip=b.link('https://github.com/eth-sri/lean-strip','lean-strip')
    rows=[
        ('You want to edit in place with a backup and use Comparator',strip+'. It’s been tested on far more projects.'),
        ('You want a separate project',a('extract','proof-reducer trim')+'. Give theorem names or a Comparator file.'),
        ('Your project is too large to build',a('large','proof-reducer split')+'. The other tools have to build it first.'),
        ('You maintain the project and want patches to review',a('patches','proof-reducer trim --emit-patches')),
        ('You want to choose which other names stay',a('protect','proof-reducer trim --keep')),
        ('You want a quick look at one file','<code>#show_unused</code>, which comes with Mathlib'),
        ('You need one of OpenAI’s results','First see if '+b.link('https://github.com/b-mehta/OpenAIproofs','OpenAIproofs')+' has it. It holds smaller versions of the Riemann hypothesis, Schanuel, Beal, Fermat’s Last Theorem, abc and Vojta.')]
    return page('Choose a tool','Both lean-strip and <code>trim</code> read Comparator files. Choose based on where you want the changes and how you want to check them.',[
        ('which','Which one to use','<table class="choose" aria-label="Which tool to use"><thead><tr><th scope="col">If</th><th scope="col">Use</th></tr></thead><tbody>'+
         ''.join(f'<tr><th scope="row">{x}</th><td>{y}</td></tr>' for x,y in rows)+'</tbody></table>'),
        ('lean-strip','lean-strip',p('This is the closest tool to <code>trim</code>. It removes what a project’s main theorems don’t need, then has '+b.link('https://github.com/leanprover/comparator','Comparator')+' check the result. Its authors ran it on '+b.link('https://github.com/eth-sri/lean-strip/blob/main/RESULTS.md','739 published results')+'. Comparator accepted 735, and the other 4 had nothing to remove. Overall it removed 36% of the code.')+
         p('It reads the theorems from a Comparator configuration and edits the project in place, with a backup. <code>trim</code> accepts <code>--target ./comparator.json</code> or repeated theorem names. It writes a separate copy or patches. Reading the file doesn’t run Comparator. '+a('leanstrip','How the options compare')+'.')+
         p('We ran both once on eight published projects, on the same Mac. <code>trim</code> passed on all eight. lean-strip 1.1.8 passed on seven, and doesn’t support Lean 4.37.1 yet. On those seven, each removed about 15% of the code. <code>trim</code> took 1 h 40 min in total and lean-strip 1 h 24 min. <code>trim</code> also has Lean check the original’s own proofs again, unless you use <code>--quick</code>.')),
        ('unused','Tools for unused code in general',p(b.link('https://leanprover-community.github.io/mathlib4_docs/Batteries/Tactic/ShowUnused.html','#show_unused')+' lists what the current file doesn’t use. '+b.link('https://github.com/gmntl/leaner','leaner')+' looks through a whole project and can delete what it finds.'))])


def from_lean_strip(bare):
    """Match lean-strip's options with trim's. Releases before 0.10.1 need a target and an output folder."""
    same='The same'
    rows=[
        ('<code>lean-strip</code>','<code>proof-reducer trim</code>' if bare else '<code>proof-reducer trim ./project --target ./project/comparator.json --out ./trimmed</code>'),
        ('<code>--comparator FILE</code>',same if bare else '<code>--target FILE</code>'),
        ('<code>--quiet</code>',same),
        ('<code>--jobs N</code>',same+'. The default is one for each core with 4 GiB of memory.'),
        ('<code>--dry-run</code>','Not needed. <code>trim</code> never changes your project. For a list of what looks unused, use '+a('report','report')+'.'),
        ('<code>--force</code>','Not needed. <code>trim</code> works on a copy, so uncommitted changes are safe. Only '+a('patches','patches')+' need a clean commit.'),
        ('<code>--clean-certify</code>','Not needed. <code>trim</code> always builds the whole result.'),
        ('<code>--keep-work</code>','Not needed. The records stay in the <code>.proof-reducer</code> folder next to the result.'),
        ('<code>--timeout SECONDS</code>','<code>--max-seconds</code>, but it limits the whole run, not each command.'),
        ('<code>--memory SIZE</code>','<code>--memory-gib N</code>. The run stops if it needs more. It doesn’t need a container.'),
        ('<code>--container</code>','No equivalent. Only use projects you trust, or set up an isolated machine first.'),
        ('<code>--skip-comparator</code>','No equivalent. Lean always checks the result. '+('<code>--quick</code> skips checking the original’s own proofs.')),
        ('<code>--graph-only</code>, <code>--retain-lean-only</code>','No equivalent.')]
    start=(p('Run this in the folder with your Lake project. It keeps every result in the project’s Comparator file, and writes the smaller project to a new folder next to yours.')+b.code('proof-reducer trim')+
           p('If the project has several Comparator files, choose one with <code>--comparator</code>.')) if bare else (
           p('Give it the project, its Comparator file and a new folder for the result.')+b.code(b.trim.replace('Namespace.main','./project/comparator.json')))
    return page('Coming from lean-strip','If your project works with lean-strip, <code>trim</code> can use the same Comparator file.',[
        ('start','Run it',start),
        ('different','What’s different',
         p('<strong>Your project stays as it is.</strong> lean-strip edits it in place and keeps a backup. <code>trim</code> writes a separate project. To change your own, '+a('patches','get patches')+' and add <code>--profile extract</code> to remove as much as possible.')+
         p('<strong>It checks more.</strong> Both check that the result proves the same statements. <code>trim</code> also has Lean check the original’s own proofs again, so it can take longer. Use <code>--quick</code> to skip that part.')+
         p('<strong>The Lean versions differ.</strong> Compare your <code>lean-toolchain</code> file with the '+a('pins','supported versions')+'.')),
        ('options','Options','<table class="choose" aria-label="lean-strip options in trim"><thead><tr><th scope="col">lean-strip</th><th scope="col">trim</th></tr></thead><tbody>'+
         ''.join(f'<tr><th scope="row">{x}</th><td>{y}</td></tr>' for x,y in rows)+'</tbody></table>'+p(a('trim','All the options of trim')+' · '+a('comparison','Which tool to choose')))])


def reference_pages(spec,samples,base):
    out={cmd:command_page(cmd,opts) for cmd,opts in spec['commands'].items()}
    out['reference']=page('CLI reference','There are three commands. None of them changes your project.',[
        ('commands','Which command?','<div class="tasks commands">'+''.join(f'<a href="{key}.html"><span>{title}</span><code>{key}</code><span aria-hidden="true">→</span></a>' for title,key in [
            ('Get a smaller project that keeps your theorems','trim'),('See what looks unused before removing anything','report'),('Make a very large project small enough to build','split')])+'</div>'),
        ('trim','trim',b.code(b.trim)+p(a('trim','Common tasks and options'))),
        ('report','report',b.code(b.report)+p(a('report','Common tasks and options'))),
        ('split','split',b.code(SPLIT)+p(a('split','Common tasks and options'))),
        ('scripts','For scripts and CI',p(' · '.join(a(k,labels[k]) for k in ['exit','outputs','fields','machine','ci'])))])
    out['outputs']=page('Files and directories','Choose a fresh output path. The folder beside it holds the files you need to resume the run.',[
        ('trim','trim --out ./trimmed',p('<code>./trimmed</code> points into <code>./trimmed.proof-reducer/</code>. Deleting that folder breaks the link. It holds checkpoint.json, report.md, report.json and provenance-map.json. It can contain private inputs, caches and absolute paths.')),
        ('report','report --out ./review',p('Read <code>./review/report.json</code> for candidate details or <code>./review/report.md</code> for the human-readable list. The copy kept for resuming the run may omit these details.')),
        ('patches','--emit-patches ./patches',p('The patch path links into run state. Distribute the patch files and summary together. Check the complete series against the original commit.')),
        ('share','Publishing',p('Copy the reduced project behind its link and rebuild it in isolation. Inspect records before sharing. '+a('fields','Report field reference')+' · '+a('trouble','Resume a run','#resume')))])
    out['exit']=page('Exit codes','Check the exit code and the report from the same run.',[
        ('success','0 · Completed',p('For <code>trim</code>, check the target list and confirm that <code>complete</code> is true, <code>status</code> is <code>done</code> and <code>gate_tier</code> is <code>kernel</code>. For report, success means the candidate list was written.')),
        ('failure','1 · Run failure',p('Read the error in the terminal. If the run wrote <code>report.json</code>, look for <code>error</code>.')),
        ('usage','2 · Invalid invocation',p('Check required arguments, numeric ranges and conflicting flags. '+a('reference','Review command syntax.'))),
        ('unknown','Other termination',p('Treat any other exit, signal, missing report or malformed JSON as unknown. Never reuse an earlier success.'))])
    out['fields']=page('report.json','Schema 1 · Use the report for the command you ran. The examples below show selected fields from synthetic runs.',[
        ('examples','Example reports', ''.join(p(b.link(base+'schemas/'+k+'.json',k+' schema'))+b.code(json.dumps(row,indent=2),'JSON · '+k) for k,row in samples.items()))]+[
        (k,k,'<div class="meta">'+t.replace(' ',' or ')+'</div>'+p(desc)) for k,(t,desc) in FIELDS.items()])
    out['machine']=page('Machine-readable docs','Fetch a versioned manifest for reproducible integrations. Each page also has a Markdown sibling at index.md.',[
        ('discovery','Discovery',p(' · '.join(b.link(base+x,x) for x in ['llms.txt','llms-full.txt','versions.json','sitemap.xml']))),
        ('interface','CLI metadata',p(b.link(base+'cli.json','cli.json')+' lists supported options by command, effective defaults, types, requirements, conflicts and examples. '+b.link(base+'examples.json','examples.json')+' contains invocations checked by the parser.')),
        ('schemas','JSON Schema',p(' · '.join(b.link(base+'schemas/'+k+'.json',k) for k in samples))+p('These schemas validate the core fields of schema 1. Additional fields are allowed. Passing validation alone proves nothing about the input or the proof. '+a('fields','Field definitions.')))])
    out['ci']=page('CI and automation','Match the CLI and docs to the same release. Only run builds on trusted projects in a suitable environment.',[
        ('plan','Choose a mode',p('Use '+a('machine','cli.json','#interface')+' for the argument contract. Use <code>report --fast</code> only if the compiled files are up to date. Run <code>trim</code> to check the reduced project. Reserve disk space and choose a new destination for each job.')),
        ('check','Check a trim report',p('Example for a fresh checkout. Replace the path and target in both commands. Require a zero exit and a matching report. This checks local job status only.')+b.code(b.trim+""" &&
python3 - <<'PYTHON'
import json
from pathlib import Path
r = json.loads(Path("trimmed.proof-reducer/report.json").read_text())
ok = (r.get("schema") == 1 and r.get("complete") is True
      and r.get("target") == ["Namespace.main"]
      and r.get("status") == "done" and r.get("gate_tier") == "kernel")
raise SystemExit(0 if ok else 1)
PYTHON""")),
        ('handling','Handle partial output',p('Stop the job if files are missing, the report format is unfamiliar or the run is incomplete. Save the terminal errors and checkpoint. Never execute commands drawn from untrusted reports. '+a('exit','Exit codes')+' · '+a('trouble','Resume safely'))),
        ('trust','Review external work',p('Anyone can edit a JSON report. '+a('verify','Verify submissions independently.')))])
    return out

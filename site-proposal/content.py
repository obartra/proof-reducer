"""Pages shared by the HTML site and the Markdown export."""
from html import escape as e
import json
import re
import build as b
from contract import FIELDS

# Slug, relative directory, link label. Directory order defines the reading path.
groups = {
    "Documentation":[("docs","docs","Quickstart"),("extract","docs/extract","Extract a proof"),
      ("large","docs/large-projects","Split a large project"),
      ("review","docs/review","Find unused declarations"),("patches","docs/patches","Prepare patches"),
      ("protect","docs/protect","Protect public names"),("imports","docs/imports","Trim imports"),
      ("configuration","docs/configuration","Resources and caching"),("trouble","docs/troubleshooting","Troubleshooting"),
      ("ci","docs/automation","CI and agents"),("how","docs/method","How trim works")],
    "Reference":[("reference","reference","Overview"),("trim","reference/cli/trim","trim"),
      ("report","reference/cli/report","report"),("split","reference/cli/split","split"),("outputs","reference/outputs","Files and directories"),
      ("fields","reference/outputs/report-json","report.json"),("exit","reference/exit-codes","Exit codes"),
      ("pins","reference/compatibility","Lean compatibility"),("machine","reference/machine","Machine-readable docs")],
    "Benchmarks":[("benchmarks","benchmarks","Results"),
      ("nf","benchmarks/nfweakpartition","NFWeakPartition"),("accuracy","benchmarks/accuracy","Report accuracy"),("showcase","benchmarks/sardmoreira","SardMoreira"),
      ("comparison","benchmarks/comparison","Tool comparison"),("performance","benchmarks/performance","Performance")],
    "Verification":[("verify","verification","Verify a result"),("guarantees","verification/checks","Kernel checks"),
      ("limits","verification/limits","Limits and trust")],
    "Project":[("project","project","About and citation"),("changelog","project/changelog","Changelog")]
}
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


def command_page(cmd,options):
    intro=('Cut the files that one module imports, without building the project.' if cmd=='split' else 'Build a reduced project or a checked patch series. The source checkout stays unchanged.' if cmd=='trim'
           else 'List candidate deletions. A successful report does not establish that a deletion is safe.')
    parts=[('usage','Usage',b.code(SPLIT+' --patch ./split.patch')+p(
        'The patch is a proposal. Build the module after you apply it. '+a('large','Follow the full workflow'))) if cmd=='split' else
        ('usage','Usage',b.code(b.trim if cmd=='trim' else b.report)+p(
        'Use a fresh output path. '+a('outputs','Locate the output')+' · '+a('exit','Interpret exit codes')+
        ' · '+a('pins','Supported toolchains')))]
    if cmd=='report':
        parts.append(('modes','Analysis modes',p('The default report builds and checks the baseline. Use <code>--fast</code> on a local build to skip those checks. Neither mode verifies proposed deletions.')+b.code(b.fast)))
    def related(flags):
        return ', '.join(b.link('#'+x[2:],x) for x in flags)
    for key,item in options.items():
        value=item['type']
        if item.get('choices'): value=' | '.join(item['choices'])
        info=['Required' if item['required'] else 'Optional',value]
        if item['repeatable']:info.append('repeatable')
        if item.get('since'):info.append('since v'+item['since'])
        if item.get('experimental'):info.append('experimental')
        desc=p(item['description'])
        attrs=[]
        default=item['default']
        if not item['required']:
            default='none' if default==[] else {True:'on',False:'off',None:'unset','':'package root','machine':'machine-dependent'}.get(default,default) if type(default)!=int else f'{default:,}'
            attrs.append(('Default',str(default)))
        for label,field in [('Requires','requires'),('Conflicts','conflicts')]:
            if item[field]:attrs.append((label,related(item[field])))
        if 'minimum' in item:attrs.append(('Range',str(item['minimum'])+' to '+str(item.get('maximum','unbounded'))))
        if attrs:desc+='<dl>'+''.join(f'<dt>{k}</dt><dd>{v}</dd>' for k,v in attrs)+'</dl>'
        desc+=b.code(item['example'])
        parts.append((key.lstrip('-'),key,'<div class="meta">'+' · '.join(info)+'</div>'+desc))
    return page(cmd,intro,parts)


def make(spec,samples,base,version):
    out={key:body for key,body in b.bodies.items() if key in routes}
    if version=='dev':
        rows=[row for pin,row in zip(b.pins,b.pin_rows) if pin in spec['lean_versions']]
        for pin in spec['lean_versions']:
            if pin in b.pins:
                continue
            if pin!='4.34.0-rc2':
                raise ValueError('Review replay scope for '+pin)
            rows.append([b.link(b.REPO+'/blob/main/stage1/adapter.py',pin),
                         'Candidate','Root modules','None listed'])
        label='Supported compiler pins'
        headings=['Lean','Channel','Stock replay','Comparator test']
        out['pins']=out['pins'].replace(b.table(label,headings,b.pin_rows),
                                         b.table(label,headings,rows))
        out['limits']=out['limits'].replace(b.pin_list,', '.join(spec['lean_versions']))
    out['how']=re.sub(r'<p class="lead">.*?</p>', '<p class="lead">Start with the target’s transitive imports. Remove declarations in batches, restore failed edits and check the resulting project.</p>',out['how'],count=1)
    out['how']=out['how'].replace('Patch mode keeps the original file layout.',
        f'The Batteries example kept {b.kept_files} of {b.original_files} package modules. Patch mode keeps the original file layout.')
    out['configuration']=out['configuration'].replace('commands.html#trim-trim-imports','trim.html#trim-imports')
    out['docs']=out['docs'].replace('See what could be removed','Optional review').replace('Build the reduced project','Build the reduced project').replace('Use the same theorem name as above.', 'You can run trim directly. Replace the path and target with your own.')
    for key in list(out):
        out[key]=out[key].replace('commands.html','reference.html')
    figure=re.search('<figure>.*?</figure>',out['index'],re.S)[0]
    hero=f'''<div class="hero"><div><div class="tag">Lean 4 &nbsp; {a('changelog',version)}</div>
    <h1>Trim a<br><span>Lean project</span></h1>
    <p class="lead">Keep the theorems you name. Extract a smaller project or generate patches against the original source. Lean checks root modules or a target export, depending on the {a('pins','compiler version')}.</p>
    <div class="actions"><a class="btn" href="docs.html">Quickstart →</a>{a('reference','CLI reference')}</div></div>{figure}</div>'''
    jobs=[('Extract one or more theorems','trim','extract'),('Review candidate deletions','report','review'),
          ('Split a project that is too large to build','split','large'),
          ('Inspect an existing build','report --fast','review'),('Prepare a patch series','trim --emit-patches','patches'),
          ('Remove redundant imports','trim --trim-imports','imports')]
    tasks=''.join(f'<a href="{key}.html"><span>{title}</span><code>{cmd}</code><span aria-hidden="true">→</span></a>' for title,cmd,key in jobs)
    total,saved,_=b.metrics['Batteries']
    table=b.table('Batteries example',['Batteries','Before','After'],[
        ('Package modules',b.original_files,b.kept_files),('Tokens in retained files',f'{total:,}',f'{total-saved:,}')])
    out['index']=hero+f'''
    <section id="workflows" class="split"><div><h2>Choose a workflow</h2>
    {b.code(b.trim)}<p>Use a fresh output path. Your checkout stays unchanged.</p></div><div class="tasks">{tasks}</div></section>
    <section id="results" class="split"><div><h2>What changed?</h2>
    <p><code>List.headD_eq_head?</code> in Batteries (<code>extract</code>, for this theorem only)</p>{a("how","Reproduce this example →")}</div>
    <div>{table}<p>Module extraction and declaration removal are separate steps. Counts exclude dependencies and generated entry points.</p>
    {a('benchmarks','Compare projects →')}</div></section>
    <section id="checks" class="split"><div><h2>What gets checked?</h2>{a('verify','Verify a result →')}</div>
    <div><p>A successful <code>trim</code> builds the output, replays proofs, audits axioms and checks target statements and computational definitions.</p>
    <p>Proofs are not rewritten. Unused declarations can remain. Downstream clients may need names outside your targets.</p>
    {a('guarantees','Exact checks')} · {a('limits','Limits and trust')}</div></section>
    <section id="requirements" class="split"><div><h2>Before you run</h2>{a('docs','Install proof-reducer →')}</div>
    <div><p>macOS or Linux, Python 3.11+, Git, curl and tar with zstd. {a('pins','Check your Lean version')}.</p>
    <p>Allow tens of minutes to hours. Free-space floors start at 15 GB internally or 60 GB externally, plus reserves. Memory is capped at 36 GiB. Lake hooks can execute code. Only build trusted inputs.</p>
    {a('configuration','Resource settings')} · {a('performance','Measured runtimes')}</div></section>'''
    out['extract']=workflow('Extract a proof','Pass one or more fully qualified theorem names. Each target adds its dependencies to the result.',
        b.trim.replace(' --out',' --target Namespace.other --out'),
        'Replace the path and names. Omit the second target for a single theorem. For a monorepo, add <code>--subdir lean</code> if the package is under <code>lean/</code>.',
        'Look for <code>kernel tier passed</code>. Inspect <code>./trimmed.proof-reducer/report.json</code>. Keep the state directory and the output symlink together.',
        'To share the project, copy the files behind the symlink to a clean directory and build there. '+a('verify','Check a submission.'))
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
        'A full report builds the baseline. Add <code>--fast</code> only after building the local checkout. Fast mode trusts existing compiled data.',
        'Open <code>review/report.md</code> for names and source spans. Use <code>review/report.json</code> for automation. A candidate may still be needed by elaboration.',
        a('patches','Test deletions in patch mode')+' or '+a('protect','restrict the search to private commands.'))
    out['patches']=workflow('Prepare patches','Keep the original Lake configuration and package layout.',b.trim+' --emit-patches ./patches',
        'Start from a clean, committed checkout. Add a keep file if clients depend on other public declarations.',
        'The complete series is applied to a private checkout and checked. A subset requires a fresh check. Review the diff and test downstream consumers before merging.',
        'Share the actual patch files behind the link. '+a('showcase','See the SardMoreira example.'))
    if '--include' in spec['commands']['trim']:
        out['patches'] += b.code(b.report+' --profile cleanup') + b.code(b.trim+' --emit-patches ./patches --include Namespace.helper')
        out['patches'] += p('Patch output defaults to <code>cleanup</code>. Preview it with <code>report --profile cleanup</code>. '
            'Cleanup considers unused names in families of at least 20 project declarations with the same pattern after replacing runs of digits. '
            'Cleanup sets aside names whose last component contains a statement word such as theorem, lemma or claim, and names with at most two letters. This is a naming pattern, not proof that code was generated, so skim each patch before applying it. Use <code>--include</code> with an exact name or module for other choices, or <code>--profile extract</code> for all eligible declarations. '
            'Use <code>--trim-imports</code> to check imports even when cleanup selects no declarations. Import changes must pass the full gate. If neither check finds a change, cleanup writes only a report.')
        out['review'] += p('Reports default to <code>extract</code>. Full names can appear in prose. Short declaration names and unique module suffixes need backticks. Cleanup leaves documented declarations and modules for review. Extract uses mentions as labels only.')
        out['review'] += p('Commit <code>.proof-reducer-keep</code> at the project root to protect names across runs. These entries combine with <code>--keep</code> and override includes.')
    out['protect']=workflow('Protect public names','Use a keep file for named entry points, or limit changes to private commands.',
        b.trim+' --keep ./keep.txt','Put one fully qualified name per line in <code>keep.txt</code>. Blank lines and # comments are allowed. Unknown names stop the run.',
        'The listed names and their compiled dependencies are protected. For a wider restriction, replace the keep option with <code>--only internal</code>. This preserves public commands and the module layout.',
        a('limits','Review what the checks cover')+' and build dependent packages separately.')
    out['imports']=workflow('Trim imports','Check direct imports after selecting declarations.',b.trim+' --trim-imports',
        'Use the default planner. This option conflicts with <code>--slow</code> and <code>--only internal</code>.',
        'Inspect <code>import_trimming</code> in the run report. The extra rebuild checks import order. The counts cover retained project files and exclude generated entry points.',
        a('trim','Option details','#trim-imports')+' · '+a('patches','Combine with patch mode'))
    out['trouble']=page('Troubleshooting','Check stderr first. A failure before initialization may leave no report.',[
        ('resume','Resume an interrupted run',p('Keep the sibling state directory and checkpoint.json. Use the original command and version with the same arguments and output path, even if the symlink is missing.')+b.code(b.trim+' --resume')),
        ('out','Output already exists',p('If you are starting a different run, choose a new --out and a fresh patch path. Do not overwrite the original evidence.')),
        ('compiled','Missing compiled targets',p('Run lake build on a trusted local checkout before report --fast. For Git URLs, use a full report.')),
        ('disk','Disk or memory limit',p('If the original project is too large to build, try '+a('large','split')+' first. Check free space on both volumes. Other writers count toward the free-space budget. Reduce --jobs for a new run. ' +a('configuration','Review budgets.'))),
        ('pin','Unsupported Lean version',p('Compare lean-toolchain with the '+a('pins','supported pins')+'. Changing the pin changes the input you are checking.')),
        ('empty','No removals',p('Inspect the time budget, protected declarations and restored edits. An empty diff does not establish minimality.'))])
    if '--lake-update' in spec['commands']['trim']:
        out['trouble'] += '<section id="dependency-setup"><div><h2>Imports missing from a patched dependency</h2>'+p('A project can patch its dependencies in a hook that runs only with <code>lake update</code>. A fresh copy then misses those changes, and the baseline fails with errors such as unknown module prefix or bad import. Add <code>--lake-update</code> to a new run.')+b.code(b.trim+' --lake-update')+p('Locked revisions and project files must stay the same. The final checks require identical dependency changes.')+'</div></section>'
    out['performance']=page('Performance','Plan for the build and final checks, even when the candidate list is short.',[
        ('timing','Measured runs',p('Batteries took about 28 minutes including maintenance. A warm zeta23 trim took about an hour on v0.4.1. These runs used different conditions. '+b.cite('Timings and methodology','docs/PERFORMANCE.md'))),
        ('cost','Before a large run',p('One 50-target zeta23 <code>extract</code> run with compiled inputs peaked at 26.88 GiB RSS and 30.93 GiB memory footprint. '+a('benchmarks','See target scope and checks.')+' Cache misses can trigger substantial source builds. '+a('configuration','Set resource limits.'))),
        ('fast','Analysis only',p('For a compiled checkout, '+a('report','report --fast','#fast')+' skips the build and gate. Its runtime is not comparable to a verified trim.'))])
    out['project']=page('Project','proof-reducer is an open-source Lean 4 tool by Oscar Bartra.',[
        ('cite','Citation',p('Include the release and the result ID when citing a measurement. '+b.cite('Citation metadata','CITATION.cff')+' · '+a('showcase','Example citation','#cite-a-result'))),
        ('contribute','Contributing',p('Include the tool version, compiler pin, target, minimal reproducer and relevant error. Redact local paths and private inputs. '+b.link(b.REPO+'/issues','Open an issue')+' · '+b.link(b.REPO+'/pulls','Pull requests'))),
        ('license','License',p(b.cite('Apache 2.0','LICENSE')+' · '+b.link(b.REPO+'/blob/main/NOTICE','Attributions')+' · '+b.link(b.REPO+'/blob/main/docs/REPORT.md','Technical report')))])
    out.update(reference_pages(spec,samples,base))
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
    HOP_LIST=r"""<ul style="overflow-wrap:anywhere">
<li><code>Mathoverflow1973.mathoverflow_1973</code></li>
<li><code>Mathoverflow1973.SixSphereComplexAtlas.exists_complex_analytic_atlas</code></li>
<li><code>Mathoverflow1973.SixSphereComplexAtlas.exists_complex_atlas</code></li></ul>"""
    nf_row = f'''<div class="result">
    <h3>NFWeakPartition <code>cleanup</code></h3>
    <div class="track" aria-hidden="true"><span style="width:6.6042%"></span></div>
    <strong>6.60%</strong>
    <span class="quantity">1,004,244 of 15,206,059<span> tokens</span></span>
    <span class="commands">10,874<span> declarations</span></span>
    <div style="grid-column:1/-1;text-align:left;overflow-wrap:anywhere">{NF_LIST}
    {a('nf','Checks and exact command')} · {a('accuracy','Report accuracy')}</div></div>'''
    out['benchmarks']=out['benchmarks'].replace(
        'How many tokens did <code>extract</code> remove from each target’s files and their local imports?',
        'These measurements count tokens removed from the targets’ files and their local imports. NFWeakPartition used <code>cleanup</code>. The other four runs used <code>extract</code>.'
    ).replace('<div class="result">',nf_row+'<div class="result">',1)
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
    out['accuracy']=page('Report accuracy','A report lists possible deletions. Only a successful trim verifies a specific selection for the chosen targets.',[
        ('method','How to read the numbers',p('Precision is the share of proposed command spans accepted by trim. A missed removal is an accepted span absent from the report. Compare the same targets, revision and profile. Neither measure detects a deletion both paths missed.')),
        ('polylog','PolylogIntegrals · extract',p('For all sixteen identities, including both forms of A006, trim accepted all seven proposals and found no additional spans. This describes one run.')),
        ('hopf','HopfProblem · extract',p('<strong>Unverified proposals only.</strong> The report proposed 29 commands across 17 files for these three targets:')+HOP_LIST+
         p('The original proof replay stopped at a memory safeguard before any candidate could be verified. Accepted removals, precision and savings are unknown. This example is excluded from savings comparisons.'))])
    assert set(out)==set(routes)
    return out


def reference_pages(spec,samples,base):
    out={cmd:command_page(cmd,opts) for cmd,opts in spec['commands'].items()}
    out['reference']=page('CLI reference','The supported integration surface is the command line and its output files. Python implementation modules are internal.',[
        ('commands','Commands',p(a('trim','trim')+' builds and checks a reduced project or a full patch series.')+b.code(b.trim)+p(a('report','report')+' proposes deletions for inspection. No proposal has passed a deletion check.')+b.code(b.report)+p(a('split','split')+' cuts the files a module imports before the first build. The patch is unchecked until you build it.')+b.code(SPLIT)),
        ('common','Common options',p(' · '.join(a('trim','--'+k,'#'+k) for k in ['target','keep','only','resume','jobs','memory-gib','emit-patches','trim-imports'])+' · '+a('report','--fast','#fast'))),
        ('integration','Automation',p(' · '.join(a(k,labels[k]) for k in ['outputs','fields','exit','machine','ci'])))])
    out['outputs']=page('Files and directories','Choose a new output path. Preserve its sibling state directory when moving or resuming a run.',[
        ('trim','trim --out ./trimmed',p('<code>./trimmed</code> points into <code>./trimmed.proof-reducer/</code>. The sibling directory holds checkpoint.json, report.md, report.json and provenance-map.json. It can contain private inputs, caches and absolute paths.')),
        ('report','report --out ./review',p('Read <code>./review/report.json</code> for candidate details or <code>./review/report.md</code> for the human-readable list. The internal state receipt may lack these review fields.')),
        ('patches','--emit-patches ./patches',p('The patch path links into run state. Distribute the patch files and summary together. Check the complete series against the original commit.')),
        ('share','Publishing',p('Copy the reduced project behind its link and rebuild it in isolation. Inspect records before sharing. '+a('fields','Report field reference')+' · '+a('trouble','Resume a run','#resume')))])
    out['exit']=page('Exit codes','Interpret the process result together with the requested command and its receipt.',[
        ('success','0 · Completed',p('For trim, check the target list, status, completion and gate tier in the fresh receipt. For report, success means the candidate list was written.')),
        ('failure','1 · Run failure',p('Handled build, resource and validation failures print details on stderr. If the pipeline initialized, inspect the stopped receipt.')),
        ('usage','2 · Invalid invocation',p('Check required arguments, numeric ranges and conflicting flags. '+a('reference','Review command syntax.'))),
        ('unknown','Other termination',p('Treat any other exit, signal, missing receipt or malformed JSON as unknown. Never reuse an earlier success.'))])
    out['fields']=page('report.json','Schema 1 · Use the receipt for the requested mode. The examples below show selected fields from synthetic runs.',[
        ('examples','Example receipts', ''.join(p(b.link(base+'schemas/'+k+'.json',k+' schema'))+b.code(json.dumps(row,indent=2),'JSON · '+k) for k,row in samples.items()))]+[
        (k,k,'<div class="meta">'+t.replace(' ',' or ')+'</div>'+p(desc)) for k,(t,desc) in FIELDS.items()])
    out['machine']=page('Machine-readable docs','Fetch a versioned manifest for reproducible integrations. Each page also has a Markdown sibling at index.md.',[
        ('discovery','Discovery',p(' · '.join(b.link(base+x,x) for x in ['llms.txt','llms-full.txt','versions.json','sitemap.xml']))),
        ('interface','CLI metadata',p(b.link(base+'cli.json','cli.json')+' lists supported options by command, effective defaults, types, requirements, conflicts and examples. '+b.link(base+'examples.json','examples.json')+' contains invocations checked by the parser.')),
        ('schemas','JSON Schema',p(' · '.join(b.link(base+'schemas/'+k+'.json',k) for k in samples))+p('These schemas validate the core fields of schema 1. Additional fields are allowed. Passing validation alone proves nothing about the input or the proof. '+a('fields','Field definitions.')))])
    out['ci']=page('CI and agents','Pin the CLI and docs to the same release. Only run builds on trusted projects in a suitable environment.',[
        ('plan','Choose a mode',p('Use '+a('machine','cli.json','#interface')+' for the argument contract. A fast report needs fresh compiled input. Use trim when acceptance matters. Reserve disk space and choose a new destination for each job.')),
        ('check','Check a trim receipt',p('Example for a fresh checkout. Replace the path and target in both commands. Require a zero exit and a matching receipt. This checks local job status only.')+b.code(b.trim+""" &&
python3 - <<'PYTHON'
import json
from pathlib import Path
r = json.loads(Path("trimmed.proof-reducer/report.json").read_text())
ok = (r.get("schema") == 1 and r.get("complete") is True
      and r.get("target") == ["Namespace.main"]
      and r.get("status") == "done" and r.get("gate_tier") == "kernel")
raise SystemExit(0 if ok else 1)
PYTHON""")),
        ('handling','Handle partial output',p('Fail closed on missing files, unknown schema revisions and incomplete runs. Preserve stderr and the checkpoint. Never execute commands drawn from untrusted reports. '+a('exit','Exit codes')+' · '+a('trouble','Resume safely'))),
        ('trust','Review external work',p('A JSON receipt is a claim by its producer. '+a('verify','Verify submissions independently.')))])
    return out

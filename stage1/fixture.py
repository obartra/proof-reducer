"""Small Stage 1 fixtures. Run with python3 -m unittest stage1.fixture."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from .__main__ import clone_baseline, freeze_packages
from .adapter import PIN, adapter_for, replays_fresh
from .core import Edit, import_closure, metrics, module_plan, plan, recover
from .runtime import MIN_FREE, Runner
from .shared_replay import FOLDER, V01, shared


def native_fixture_argv(argv):
    """Reserve time for the added mandatory audits in native test commands.

    This test-only profile changes seconds, not checks, rebuild counts or
    production defaults. Negative controls still run their full failing gate.
    """
    args = list(argv)
    if '-m' not in args or args[args.index('-m') + 1] != 'stage1':
        return args
    for i, flag in enumerate(args[:-1]):
        if isinstance(flag, str) and flag.startswith('--') and flag.endswith('-seconds'):
            value = int(args[i + 1])
            if value > 0:
                args[i + 1] = str(value * 4)
    # Lean 4.34 and earlier gates also replay the core library from an empty
    # environment. A slow runner needs more than a minute for that. A gate that
    # does not fit stops the search early and keeps the original source.
    if replays_fresh(os.environ.get('STAGE1_FIXTURE_PIN', PIN)):
        for flag, extra in [('--gate-seconds', 180), ('--max-seconds', 900)]:
            if flag in args:
                pos = args.index(flag) + 1
                args[pos] = str(int(args[pos]) + extra)
    # Legacy trim admission requires a separate approval above ten minutes.
    # Keep these small disposable fixtures within that existing bound; do not
    # manufacture approval receipts or change production admission rules.
    if args[args.index('-m') + 2] == 'trim' and '--max-seconds' in args:
        pos = args.index('--max-seconds') + 1
        args[pos] = str(min(int(args[pos]), 600))
    return args


def fixture_run(argv, fresh=False, **kwargs):
    """Run a low-level command. With `fresh`, it replays the core library itself."""
    args = native_fixture_argv(argv)
    if FOLDER and not fresh and '-m' in args and args[args.index('-m') + 1] == 'stage1':
        i = args.index('-m') + 1
        args[i:i+1] = [V01, '--stage1']
    return subprocess.run(args, **kwargs)


SOURCES = {
    "Fixture.lean": """import Fixture.EmptyAfter
namespace Example
scoped notation "nn" => (0 : Nat)
end Example
open scoped Example
notation "fixturePlain" => (0 : Nat)
macro "fixtureZero" : term => `(0)
class Pick (n : Nat) where
  chosen : Nat
instance onlyPick : Pick 0 where chosen := 0
def hidden : Nat := 0
private theorem privateProof : hidden = 0 := rfl
theorem globalSimp : hidden = 0 := privateProof
attribute [simp] globalSimp
def other : Nat := 0
theorem localSimp : other = 0 := rfl
attribute [local simp] localSimp
theorem trigger : True := True.intro
example : True := trigger
variable (x : Nat)
theorem used : hidden = 0 ∧ other = 0 ∧ nn = fixturePlain ∧ fixturePlain = fixtureZero ∧
    Pick.chosen (n := 0) = 0 ∧ x = x := by
  refine ⟨?_, ?_, rfl, rfl, rfl, rfl⟩ <;> simp
theorem unused : False → False := fun h => h
structure DeadStructure where field : Nat
inductive DeadInductive where | mk : Nat → DeadInductive
def deadWhere (n : Nat) := aux n
where
  aux : Nat → Nat
    | 0 => 0
    | n + 1 => aux n
def deadMatch (n : Nat) : Nat :=
  match n with
  | 0 => 1
  | n + 1 => n
""",
    "Fixture/Unused.lean": "theorem wholeUnused : True := True.intro\n",
    "Fixture/EmptyAfter.lean": "theorem onlyUnused : True := True.intro\n",
}


def create_project(directory, broken=False):
    (directory / "lean-toolchain").write_text(os.environ.get("STAGE1_FIXTURE_PIN", PIN) + "\n")
    (directory / "lakefile.toml").write_text("""name = "Fixture"
defaultTargets = ["Fixture"]
[[lean_lib]]
name = "Fixture"
globs = ["Fixture.*"]
""")
    for name, content in SOURCES.items():
        path = directory / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
    if broken:
        with (directory / "Fixture.lean").open("a") as stream:
            stream.write("\ntheorem broken : False := True.intro\n")


class PlannerFixtures(unittest.TestCase):
    def test_native_time_profile_preserves_gate_and_resource_options(self):
        args=['python3','-m','stage1','sweep','--max-seconds','180',
              '--gate-seconds','20','--max-rebuilds','1','--memory-gib','30',
              '--minimum-free-bytes','60000000000','--finalize-checkpoint-from','saved']
        actual=native_fixture_argv(args)
        self.assertEqual(actual[actual.index('--max-seconds')+1],'720')
        self.assertEqual(actual[actual.index('--gate-seconds')+1],'80')
        for flag in ['--max-rebuilds','--memory-gib','--minimum-free-bytes','--finalize-checkpoint-from']:
            self.assertEqual(actual[actual.index(flag)+1],args[args.index(flag)+1])
        self.assertEqual(args[args.index('--max-seconds')+1],'180')
        trim = args.copy()
        trim[trim.index('sweep')] = 'trim'
        bounded = native_fixture_argv(trim)
        self.assertEqual(bounded[bounded.index('--max-seconds') + 1], '600')
        self.assertEqual(bounded[bounded.index('--gate-seconds') + 1], '80')
        with patch.dict(os.environ, STAGE1_FIXTURE_PIN='leanprover/lean4:v4.34.1'):
            replayed = native_fixture_argv(args)
            self.assertEqual(replayed[replayed.index('--gate-seconds') + 1], '260')
            self.assertEqual(replayed[replayed.index('--max-seconds') + 1], '1620')
            bounded = native_fixture_argv(trim)
            self.assertEqual(bounded[bounded.index('--max-seconds') + 1], '600')
        other=['leanchecker','--fresh','F']
        self.assertEqual(native_fixture_argv(other),other)

    def test_conservative_plan(self):
        def row(name, kind="theorem"):
            return {"start": 0, "end": len(name), "keys": [[name]],
                    "kind": "Lean.Parser.Command." + kind, "idents": []}

        index = [
            {"module": "Root", "declarations": [{"key": ["Instance"]}], "imports": ["Empty"]},
            {"module": "Empty", "declarations": [{"key": ["Unused"]}], "imports": []},
            {"module": "Gone", "declarations": [{"key": ["Whole"]}], "imports": []},
        ]
        commands = {"Root": [row("Instance", "instance")], "Empty": [row("Unused")],
                    "Gone": [row("Whole")]}
        sources = {m: c[0]["keys"][0][0].encode() for m, c in commands.items()}
        edits, _ = plan(index, commands, [], sources, {"Root"}, commands.keys())
        self.assertEqual(edits, [Edit("Empty", 0, 6, (("Unused",),)),
                                 Edit("Gone", 0, 5, (("Whole",),), True)])

    def test_bisects_modules_then_commands(self):
        good = Edit("M", 0, 1, (("A",),))
        bad = Edit("M", 1, 2, (("B",),))
        other = Edit("N", 0, 1, (("C",),))
        attempts = []

        def gate(plan):
            attempts.append(plan)
            return bad not in plan

        kept, restored = recover([good, bad, other], gate, lambda *_: None)
        self.assertEqual(kept, [good, other])
        self.assertEqual(set(restored), {bad})
        self.assertEqual(attempts[:2], [[good, bad, other], [good, bad]])

    def test_planner_keeps_shared_theorem_copies(self):
        key = ["demo", "congr_simp"]
        rows = [{"module": module, "imports": [], "declarations": [
            {"key": key, "canonical_module": "Left"},
        ]} for module in ("Left", "Right")]
        command = {"keys": [key], "start": 0, "end": 1, "idents": [],
                   "kind": "Lean.Parser.Command.theorem"}
        commands = {"Left": [command], "Right": [command]}
        self.assertEqual(plan(rows, commands, [], {"Left": b"x", "Right": b"x"},
                              set(), commands)[0], [])


    def test_candidate_uses_the_same_read_only_packages(self):
        root = Path(tempfile.mkdtemp(prefix="stage1-share-")).resolve()
        baseline, candidate = root / "baseline", root / "candidate"
        relative = Path(".lake/packages")
        pkg = baseline / relative / "dep"
        pkg.mkdir(parents=True)
        proof = pkg / "Dep.lean"
        proof.write_text("theorem witness : True := True.intro\n")
        build = baseline / ".lake/build/lib/lean/Fixture.olean"
        build.parent.mkdir(parents=True)
        build.write_bytes(b"retained compiled fixture")
        (baseline / "lakefile.toml").write_text('name = "test"\n')
        shared = freeze_packages(baseline, relative)
        clone_baseline(baseline, candidate, Runner(root, 5), shared)
        self.assertTrue((candidate / relative).is_symlink())
        self.assertTrue((candidate / relative / "dep/Dep.lean").samefile(proof))
        self.assertEqual(proof.stat().st_mode & 0o222, 0)
        self.assertEqual(pkg.stat().st_mode & 0o222, 0)
        copied = candidate / build.relative_to(baseline)
        self.assertEqual(copied.read_bytes(), build.read_bytes())
        copied.write_bytes(b"candidate rebuilt fixture")
        self.assertEqual(build.read_bytes(), b"retained compiled fixture")


@unittest.skipUnless(shutil.which("lake"), "requires Lean 4.35.0 Lake on PATH")
class IntegrationFixtures(unittest.TestCase):
    @unittest.skipUnless(os.getenv("STAGE1_FIXTURE_TIER") == "kernel", "reference pruning reuses kernel evidence")
    def test_reference_fixpoint_and_atomic_hint_restore(self):
        from argparse import Namespace
        from .classify import prepare
        from .fastmap import classify, validate_sample, write_classification
        from .accounting import retained_commands
        from .reference_classify import run as classify_references
        from .runtime import atomic
        root=Path(tempfile.mkdtemp(prefix='stage1-reference-')).resolve()
        source=root/'input';source.mkdir()
        (source/'lean-toolchain').write_text(os.environ.get('STAGE1_FIXTURE_PIN',PIN)+'\n')
        (source/'lakefile.toml').write_text('name = "Reference"\ndefaultTargets = ["Solution"]\n[[lean_lib]]\nname = "Solution"\n')
        original=('theorem dead1 : True := True.intro\n'
                  'theorem dead2 : True := dead1\n'
                  'theorem redundant (n : Nat) : n + 0 = n := rfl\n'
                  '@[simp] theorem keepRedundant (n : Nat) : n + 0 = n := by simp [redundant]\n'
                  'def termOnly : Nat := 0\n'
                  '@[simp] theorem keepTerm : True := by\n'
                  '  exact (let simp := fun (_ : List Nat) => True.intro; simp [termOnly])\n'
                  'theorem signatureOnly : (0 : Nat) = 0 := rfl\n'
                  '@[simp] theorem keepSignature : (by\n'
                  '  have h : (0 : Nat) = 0 := by simp only [signatureOnly]\n'
                  '  exact True) := True.intro\n'
                  'theorem essential (n : Nat) : 0 + n = n := Nat.zero_add n\n'
                  '@[simp] theorem keepEssential (n : Nat) : 0 + n = n := by simp only [essential]\n'
                  'theorem proof : True := True.intro\n')
        (source/'Solution.lean').write_text(original)
        fixture_run(['lake','update'],cwd=source,check=True,capture_output=True)
        first,accepted,mapping,refs,pruned=[root/s for s in ['first','accepted','mapping','refs','pruned']]
        proc=fixture_run([sys.executable,'-m','stage1','trim','--project',str(source),'--targets','proof',
            '--out',str(first),'--tier','kernel','--cone','stream','--max-seconds','180'],capture_output=True,text=True)
        self.assertEqual(proc.returncode,0,proc.stderr)
        accepted.mkdir();(accepted/'evidence').symlink_to(first/'evidence',target_is_directory=True)
        for name in ['identity.json','provenance.json']: shutil.copy2(first/name,accepted/name)
        provenance=json.loads((accepted/'provenance.json').read_text())
        for row in provenance['modules']:
            for decl in row['declarations']: decl['status']='kept'
        atomic(accepted/'provenance.json',provenance)
        atomic(accepted/'plan.json',dict(edits=[],retention={}))
        original_gate=json.loads((first/'evidence/baseline.json').read_text())
        original_gate['comparator']=dict(status='skipped',reason='retained kernel-tier fixture baseline')
        atomic(accepted/'gate.json',original_gate)
        (accepted/'result').symlink_to(first/'work',target_is_directory=True)
        (mapping/'evidence').mkdir(parents=True)
        args=Namespace(resume_verified=first,accepted_run=accepted,reuse_cone_from=first,
            targets='proof',scope_module=None,fresh_kernel_replay=False,minimum_free_bytes=MIN_FREE,
            max_seconds=180,inventory_from=[],original_classification=mapping,sweep_run=[],out=refs,reuse_syntax_from=None)
        ctx=prepare(args,Runner(mapping/'evidence',120,minimum_free=MIN_FREE))
        data=classify(ctx['index'],ctx['reach']['cone'],ctx['sources'],ctx['paths'],ctx['baseline'])
        inventories,_=retained_commands(first,ctx['identity'],ctx['versions'])
        data['fixed']=[];write_classification(mapping,data)
        atomic(mapping/'identity.json',ctx['identity'])
        atomic(mapping/'sample-validation.json',validate_sample(data,inventories,size=1))
        classify_references(args)
        import gzip
        graph_data=json.load(gzip.open(refs/'references.json.gz','rt'))
        classes={name:r['classification'] for r in graph_data['commands'] for name in r['names']}
        self.assertEqual(classes['dead1'],'A');self.assertEqual(classes['dead2'],'A')
        self.assertEqual(classes['redundant'],'B');self.assertEqual(classes['essential'],'B')
        self.assertEqual(classes['termOnly'],'C')
        self.assertEqual(classes['signatureOnly'],'C')
        self.assertTrue(any(e.get('spelling')=='signatureOnly' and e.get('where')=='term' and e.get('where_detail')=='declaration signature' for e in graph_data['references']))
        # Reuse an unverified stopped private build, never as a trusted input.
        # Its source already has A removed, but its artifacts are still stale.
        from .__main__ import clone_baseline
        from .runtime import manifest, sha
        old=root/'stopped';warm=old/'A/candidate';(old/'A/evidence').mkdir(parents=True)
        clone_baseline(first/'work',warm,Runner(old/'A/evidence',120,minimum_free=MIN_FREE),None)
        from .core import overlay
        from .sweep import edits_from
        a_spans={(r['module'],r['start'],r['end']) for r in graph_data['commands'] if r['classification']=='A'}
        (warm/'Solution.lean').write_bytes(overlay(original.encode(),edits_from([e for e in data['edits'] if (e['module'],e['start'],e['end']) in a_spans])))
        atomic(old/'checkpoint.json',dict(complete=True))
        atomic(old/'identity.json',ctx['identity'])
        atomic(old/'reference-input.json',dict(sha256=sha(refs/'references.json.gz')))
        (old/'result').symlink_to(first/'work',target_is_directory=True)
        baseline_fingerprint=manifest(first/'work')
        proc=fixture_run([sys.executable,'-m','stage1','reference-prune','--resume-verified',str(first),
            '--accepted-run',str(accepted),'--reuse-cone-from',str(first),'--references',str(refs),
            '--targets','proof','--out',str(pruned),'--max-seconds','240','--rebuild-seconds','10',
            '--final-rebuild-seconds','10','--gate-seconds','20','--max-rebuilds','12',
            '--minimum-free-bytes',str(MIN_FREE),'--working-candidate',str(warm),
            '--reuse-phase-workspace','--clone-identical-exports','--hint-seconds','180'],capture_output=True,text=True)
        self.assertEqual(proc.returncode,0,proc.stderr)
        text=(pruned/'result/Solution.lean').read_text()
        self.assertNotIn('theorem dead1',text);self.assertNotIn('theorem dead2',text)
        self.assertNotIn('theorem redundant',text)
        self.assertIn('theorem essential',text);self.assertIn('simp only [essential]',text)
        self.assertIn('simp [termOnly]',text)
        self.assertIn('simp only [signatureOnly]',text)
        self.assertIn('keepRedundant (n : Nat) : n + 0 = n := by simp ',text)
        self.assertEqual((source/'Solution.lean').read_text(),original)
        self.assertEqual(manifest(first/'work'),baseline_fingerprint)
        a_text=(pruned/'A/verified-A/candidate/Solution.lean').read_text()
        self.assertIn('theorem redundant',a_text)
        self.assertIn('simp [redundant]',a_text)
        self.assertNotEqual((pruned/'result').resolve(),warm.resolve())
        captures=list((pruned/'evidence').glob('*.capture.json'))
        if os.environ.get('STAGE1_FIXTURE_PIN',PIN)==PIN:
            self.assertTrue(captures)
            self.assertTrue(any(json.loads(p.read_text())['complete'] and json.loads(p.read_text())['changed_block_bytes']==0 for p in captures))
        results=json.loads((pruned/'reference-results.json').read_text())
        self.assertEqual(results['phases']['A']['accepted_commands'],2)
        self.assertEqual(results['phases']['B']['accepted_commands'],1)
        self.assertEqual(results['stripped_hints'],1)
        hints=json.loads((pruned/'hint-provenance.json').read_text())['edits']
        self.assertEqual(hints[0]['before'],'[redundant]');self.assertEqual(hints[0]['after'],'')
        self.assertTrue(json.loads((pruned/'gate.json').read_text())['passed'])
        self.assertEqual(json.loads((pruned/'size.json').read_text())['total']['after']['leanlean_tokens'],metrics(text.encode())['leanlean_tokens'])
        # A recorded admission failure can recover with a measured source-closed
        # prefix. This reuses the same built input; no baseline is rebuilt.
        common=[sys.executable,'-m','stage1','reference-prune','--resume-verified',str(first),
            '--accepted-run',str(accepted),'--reuse-cone-from',str(first),'--references',str(refs),
            '--targets','proof','--max-seconds','180','--rebuild-seconds','20',
            '--final-rebuild-seconds','20','--gate-seconds','20','--inventory-seconds','20',
            '--max-rebuilds','4','--minimum-free-bytes',str(MIN_FREE),'--only-class','A']
        refused=root/'space-refused'
        proc=fixture_run([*common,'--out',str(refused),'--build-growth-bytes',str(10**15)],capture_output=True,text=True)
        self.assertEqual(proc.returncode,0,proc.stderr)
        refusal=json.loads((refused/'reference-results.json').read_text())
        self.assertEqual(refusal['removed_commands'],0)
        self.assertIn('refused build',refusal['phases']['A']['reason'])
        recovered=root/'space-recovered'
        proc=fixture_run([*common,'--out',str(recovered),'--space-fallback-from',str(refused),
            '--build-growth-bytes',str(256*1024**2),'--fallback-module-limit','1',
            '--fallback-affected-module-limit','1'],capture_output=True,text=True)
        self.assertEqual(proc.returncode,0,proc.stderr)
        self.assertEqual(json.loads((recovered/'reference-results.json').read_text())['removed_commands'],2)
        self.assertTrue(json.loads((recovered/'gate.json').read_text())['passed'])
        self.assertEqual(manifest(first/'work'),baseline_fingerprint)
        # The disk-budgeted mode uses build-only batches, then the unchanged
        # full gate. Reusing a verified descendant cannot propose its old cuts.
        finished=root/'finished-a'
        proc=fixture_run([*common,'--out',str(finished),'--finish-class-a',
            '--build-growth-bytes',str(256*1024**2),'--a-affected-module-limit','1'],capture_output=True,text=True)
        self.assertEqual(proc.returncode,0,proc.stderr)
        finish_result=json.loads((finished/'reference-results.json').read_text())
        self.assertEqual(finish_result['removed_commands'],2)
        self.assertEqual(finish_result['rebuilds'],2)
        self.assertTrue(json.loads((finished/'gate.json').read_text())['passed'])
        no_op=root/'finish-descendant'
        resumed_common=list(common)
        resumed_common[resumed_common.index('--accepted-run')+1]=str(pruned)
        proc=fixture_run([*resumed_common,'--out',str(no_op),'--finish-class-a',
            '--build-growth-bytes',str(256*1024**2)],capture_output=True,text=True)
        self.assertEqual(proc.returncode,0,proc.stderr)
        self.assertEqual(json.loads((no_op/'reference-results.json').read_text())['phases']['A']['proposed_commands'],0)
        self.assertEqual((no_op/'result').resolve(),(pruned/'result').resolve())
        args.accepted_run=pruned
        resumed=prepare(args,Runner(mapping/'evidence',120,minimum_free=MIN_FREE))
        self.assertEqual(resumed['current'],(pruned/'result').resolve())

    def reference_batches(self):
        """A classified three-module project, and the command that retries one of its lemmas."""
        from argparse import Namespace
        import gzip
        from .accounting import retained_commands
        from .classify import prepare
        from .fastmap import classify,validate_sample,write_classification
        from .reference_classify import run as reference_classify
        from .runtime import atomic,manifest,sha
        root=Path(tempfile.mkdtemp(prefix='stage1-reference-batches-')).resolve()
        source=root/'input';source.mkdir()
        (source/'lean-toolchain').write_text(os.environ.get('STAGE1_FIXTURE_PIN',PIN)+'\n')
        (source/'lakefile.toml').write_text('name = "Batches"\ndefaultTargets = ["Solution"]\n[[lean_lib]]\nname = "Solution"\n[[lean_lib]]\nname = "Left"\n[[lean_lib]]\nname = "Right"\n')
        (source/'Left.lean').write_text('theorem leftDead : True := True.intro\ntheorem shadowDead : True := True.intro\n')
        (source/'Right.lean').write_text('theorem rightDead : True := True.intro\n')
        (source/'Solution.lean').write_text('import Left\nimport Right\ntheorem proof : True := by\n  let shadowDead : True := True.intro\n  exact shadowDead\n')
        fixture_run(['lake','update'],cwd=source,check=True,capture_output=True)
        first=root/'first'
        proc=fixture_run([sys.executable,'-m','stage1','trim','--project',str(source),'--targets','proof',
            '--out',str(first),'--tier','kernel','--cone','stream','--max-seconds','180'],capture_output=True,text=True)
        self.assertEqual(proc.returncode,0,proc.stderr)
        accepted=root/'accepted';accepted.mkdir()
        (accepted/'evidence').symlink_to(first/'evidence',target_is_directory=True)
        shutil.copy2(first/'identity.json',accepted/'identity.json')
        provenance=json.loads((first/'provenance.json').read_text())
        for row in provenance['modules']:
            for d in row['declarations']:d['status']='kept'
        atomic(accepted/'provenance.json',provenance)
        atomic(accepted/'plan.json',dict(edits=[],retention={}))
        gate=json.loads((first/'evidence/baseline.json').read_text())
        gate['comparator']=dict(status='skipped',reason='retained kernel fixture')
        atomic(accepted/'gate.json',gate)
        (accepted/'result').symlink_to(first/'work',target_is_directory=True)
        mapping=root/'mapping';(mapping/'evidence').mkdir(parents=True)
        refs=root/'refs'
        args=Namespace(resume_verified=first,accepted_run=accepted,reuse_cone_from=first,
            targets='proof',scope_module=None,fresh_kernel_replay=False,minimum_free_bytes=MIN_FREE,
            max_seconds=180,inventory_from=[],original_classification=mapping,sweep_run=[],out=refs,reuse_syntax_from=None)
        ctx=prepare(args,Runner(mapping/'evidence',120,minimum_free=MIN_FREE))
        data=classify(ctx['index'],ctx['reach']['cone'],ctx['sources'],ctx['paths'],ctx['baseline'])
        data['fixed']=[];write_classification(mapping,data)
        atomic(mapping/'identity.json',ctx['identity'])
        inventories,_=retained_commands(first,ctx['identity'],ctx['versions'])
        atomic(mapping/'sample-validation.json',validate_sample(data,inventories,size=1))
        reference_classify(args)
        fingerprint=manifest(first/'work')
        relaxed=root/'generated-relaxation-retry'
        proposal_ids=root/'proposal-ids.json'
        bound=json.load(gzip.open(refs/'references.json.gz','rt'))
        one=bound['commands'][0]['command_id']
        atomic(proposal_ids,dict(schema=1,frozen_reference_sha256=sha(refs/'references.json.gz'),command_ids=[one]))
        argv=[sys.executable,'-m','stage1','reference-prune','--resume-verified',str(first),
            '--accepted-run',str(accepted),'--reuse-cone-from',str(first),'--references',str(refs),
            '--targets','proof','--out',str(relaxed),'--finish-class-a','--only-class','A',
            '--relax-generated-family','--expected-generated-inventory','--retry-retained-a','--proposal-ids',str(proposal_ids),
            '--a-affected-module-limit','3','--build-growth-bytes',str(256*1024**2),
            '--max-seconds','180','--rebuild-seconds','20','--final-rebuild-seconds','20',
            '--gate-seconds','20','--inventory-seconds','20','--max-rebuilds','4',
            '--minimum-free-bytes',str(MIN_FREE)]
        return root,first,refs,mapping,args,fingerprint,bound,one,proposal_ids,argv

    @unittest.skipUnless(os.getenv("STAGE1_FIXTURE_TIER") == "kernel", "sweep reuses a kernel-tier retained input")
    def test_reference_class_a_affected_batches_share_one_warm_workspace(self):
        from .classify import prepare
        from .runtime import atomic,manifest,sha
        root,first,refs,mapping,args,fingerprint,bound,one,proposal_ids,argv=self.reference_batches()
        accepted,relaxed=root/'accepted',root/'generated-relaxation-retry'
        result=root/'finished'
        proc=fixture_run([sys.executable,'-m','stage1','reference-prune','--resume-verified',str(first),
            '--accepted-run',str(accepted),'--reuse-cone-from',str(first),'--references',str(refs),
            '--targets','proof','--out',str(result),'--finish-class-a','--only-class','A',
            '--a-affected-module-limit','2','--build-growth-bytes',str(256*1024**2),
            '--max-seconds','180','--rebuild-seconds','20','--final-rebuild-seconds','20',
            '--gate-seconds','20','--inventory-seconds','20','--max-rebuilds','8',
            '--minimum-free-bytes',str(MIN_FREE)],capture_output=True,text=True)
        self.assertEqual(proc.returncode,0,proc.stderr)
        stats=json.loads((result/'reference-results.json').read_text())
        self.assertEqual(stats['removed_commands'],2)
        self.assertEqual(stats['rebuilds'],3)
        batches=json.loads((result/'class-a-batches.json').read_text())
        self.assertEqual(len(batches),2)
        self.assertTrue(all(b['affected_modules_upper_bound']==2 for b in batches))
        self.assertTrue(json.loads((result/'gate.json').read_text())['passed'])
        self.assertEqual(manifest(first/'work'),fingerprint)
        trials=json.loads((result/'trial-summary.json').read_text())
        self.assertEqual([t['verify'] for t in trials],[False,False,True])
        wrong_ids=root/'wrong-proposal-ids.json'
        atomic(wrong_ids,dict(schema=1,frozen_reference_sha256='0'*64,command_ids=[one]))
        wrong=list(argv);rejected=root/'wrong-proposal-input';wrong[wrong.index('--out')+1]=str(rejected)
        wrong[wrong.index('--proposal-ids')+1]=str(wrong_ids)
        proc=fixture_run(wrong,capture_output=True,text=True)
        self.assertNotEqual(proc.returncode,0)
        self.assertIn('exact frozen reference graph',proc.stderr)
        self.assertFalse((rejected/'A/candidate').exists())
        atomic(proposal_ids,dict(schema=1,frozen_reference_sha256=sha(refs/'references.json.gz'),command_ids=[one]))
        proc=fixture_run(argv,capture_output=True,text=True)
        self.assertEqual(proc.returncode,0,proc.stderr)
        self.assertEqual(json.loads((relaxed/'reference-results.json').read_text())['removed_commands'],1)
        self.assertTrue(json.loads((relaxed/'gate.json').read_text())['passed'])
        self.assertEqual(manifest(first/'work'),fingerprint)
        self.assertEqual(json.loads((relaxed/'plan.json').read_text())['compiled_family_coverage'], 'expected-generated-v1')
        args.accepted_run=relaxed
        reloaded=prepare(args,Runner(mapping/'evidence',120,minimum_free=MIN_FREE))
        self.assertEqual(reloaded['current'],(relaxed/'result').resolve())
        shadow=next(c['command_id'] for c in bound['commands'] if c['names']==['shadowDead'])
        self.assertEqual(next(c['classification'] for c in bound['commands'] if c['command_id']==shadow),'C')
        lexical_ids=root/'lexical-proposal-ids.json'
        atomic(lexical_ids,dict(schema=1,frozen_reference_sha256=sha(refs/'references.json.gz'),command_ids=[shadow]))
        lexical=root/'lexical-probe';probe=list(argv);probe.remove('--retry-retained-a')
        probe[probe.index('--out')+1]=str(lexical);probe.append('--retry-lexical')
        probe[probe.index('--proposal-ids')+1]=str(lexical_ids)
        proc=fixture_run(probe,capture_output=True,text=True)
        self.assertEqual(proc.returncode,0,proc.stderr)
        self.assertEqual(json.loads((lexical/'reference-results.json').read_text())['removed_commands'],1)
        self.assertTrue(json.loads((lexical/'gate.json').read_text())['passed'])
        self.assertEqual(manifest(first/'work'),fingerprint)

        self.assertNotIn('theorem leftDead',(result/'result/Left.lean').read_text())
        self.assertNotIn('theorem rightDead',(result/'result/Right.lean').read_text())

    @unittest.skipUnless(os.getenv("STAGE1_FIXTURE_TIER") == "kernel", "sweep reuses a kernel-tier retained input")
    def test_generated_audit_retry_reuses_a_stopped_warm_workspace(self):
        from .classify import prepare
        from .runtime import atomic,manifest
        root,first,refs,mapping,args,fingerprint,bound,one,proposal_ids,argv=self.reference_batches()
        audited=root/'generated-audit-retry'
        audit_argv=list(argv)
        audit_argv[audit_argv.index('--expected-generated-inventory')]='--audit-generated-inventory'
        audit_argv[audit_argv.index('--out')+1]=str(audited)
        proc=fixture_run(audit_argv,capture_output=True,text=True)
        self.assertEqual(proc.returncode,0,proc.stderr)
        self.assertEqual(json.loads((audited/'plan.json').read_text())['compiled_family_coverage'],
                         'source-exact-generated-audit-v1')
        self.assertIn('generated_inventory_audit',json.loads((audited/'provenance.json').read_text()))
        args.accepted_run=audited
        audit_evidence=root/'audit-reload-evidence';audit_evidence.mkdir()
        audit_reloaded=prepare(args,Runner(audit_evidence,120,minimum_free=MIN_FREE))
        self.assertEqual(audit_reloaded['current'],(audited/'result').resolve())
        # A stopped private cache can reuse its exact path/setup state, with
        # missing payload sized from the retained verified input. It still
        # needs a new build, inventory, fresh replay, axioms and statements.
        from .__main__ import clone_baseline
        from .reference_batches import artifact_snapshot,cleanup_failed_changes
        warm=root/'warm-stopped';(warm/'A').mkdir(parents=True);(warm/'evidence').mkdir()
        cache=warm/'A/candidate'
        rr=Runner(warm/'evidence',180,minimum_free=MIN_FREE)
        rr.space_estimates.update(build=128*1024**2,export=64*1024**2)
        clone_baseline((audited/'result').resolve(),cache,rr,None,isolate_shared=True)
        for n in ('identity.json','reference-input.json'):
            shutil.copy2(audited/n,warm/n)
        atomic(warm/'checkpoint.json',dict(complete=True,result=str((audited/'result').resolve())))
        (warm/'result').symlink_to((audited/'result').resolve(),target_is_directory=True)
        shared(self)
        aa=adapter_for(cache,rr,None,['proof'],'kernel')
        mods={m:cache/(m+'.lean') for m in ('Left','Right','Solution')}
        aa.build(cache,mods)
        cleanup_failed_changes(cache,{},warm/'evidence',1)
        resumed=root/'warm-generated-retry';warm_argv=list(audit_argv)
        warm_argv[warm_argv.index('--out')+1]=str(resumed)
        dependency_file=root/'dependency-artifacts.json'
        atomic(dependency_file,[dict(module='Left',source=str(first/'work/Left.lean'),
                                    ilean=str(first/'work/.lake/build/lib/lean/Left.ilean'),
                                    olean=str(first/'work/.lake/build/lib/lean/Left.olean'))])
        warm_argv.extend(['--working-candidate',str(cache),'--generated-dependency-artifacts',str(dependency_file)])
        if os.getenv('STAGE1_FIXTURE_PIN','').endswith(('4.34.1', '4.34.0-rc2')):
            warm_argv.extend(['--fresh-kernel-replay','--scope-module','Solution'])
        warm_argv[warm_argv.index('--gate-seconds')+1]='90'
        warm_argv[warm_argv.index('--max-seconds')+1]='240'
        proc=fixture_run(warm_argv,capture_output=True,text=True)
        self.assertEqual(proc.returncode,0,proc.stderr)
        # A clone still carrying setup paths from its origin must be refused.
        self.assertEqual(json.loads((resumed/'reference-results.json').read_text())['removed_commands'],0)
        self.assertIn('setup state changed during build',(resumed/'trial-summary.json').read_text())
        resumed=root/'warm-generated-retry-correct-path'
        warm_argv[warm_argv.index('--out')+1]=str(resumed)
        proc=fixture_run(warm_argv,capture_output=True,text=True)
        self.assertEqual(proc.returncode,0,proc.stderr)
        self.assertEqual(json.loads((resumed/'reference-results.json').read_text())['removed_commands'],1)
        self.assertTrue(all(t['warm_setup_unchanged'] for t in json.loads((resumed/'trial-summary.json').read_text())))
        self.assertTrue(json.loads((resumed/'gate.json').read_text())['passed'])
        args.accepted_run=resumed
        reload_dir=root/'warm-reload-evidence';reload_dir.mkdir()
        self.assertEqual(prepare(args,Runner(reload_dir,120,minimum_free=MIN_FREE))['current'],cache)
        self.assertEqual(manifest(first/'work'),fingerprint)

    @unittest.skipUnless(os.getenv("STAGE1_FIXTURE_TIER") == "kernel", "sweep reuses a kernel-tier retained input")
    def test_full_sweep_ilean_mapping_and_required_instance_restore(self):
        from argparse import Namespace
        from .classify import prepare
        from .fastmap import classify, validate_sample, write_classification
        from .accounting import retained_commands
        from .runtime import Runner, atomic
        root = Path(tempfile.mkdtemp(prefix="stage1-sweep-")).resolve()
        source = root / "input";source.mkdir()
        (source / "lean-toolchain").write_text(os.environ.get("STAGE1_FIXTURE_PIN", PIN) + "\n")
        (source / "lakefile.toml").write_text('name = "Sweep"\ndefaultTargets = ["Solution"]\n'
            '[[lean_lib]]\nname = "Base"\n[[lean_lib]]\nname = "Solution"\n')
        (source / "Base.lean").write_text('class Needed where value : Nat\n'
            'instance requiredInstance : Needed := ⟨0⟩\n'
            'def neededValue : Nat := 0\n'
            '@[simp] theorem keepValue : neededValue = 0 := rfl\n'
            'theorem unusedPlain : (1 : Nat) = 1 := rfl\n'
            '@[simp] theorem unusedDecorated : (0 : Nat) = 0 := rfl\n')
        (source / "Solution.lean").write_text('import Base\n#synth Needed\n'
            'theorem proof : True := True.intro\n')
        setup = fixture_run(["lake", "update"], cwd=source, capture_output=True, text=True)
        self.assertEqual(setup.returncode, 0, setup.stderr)
        first, accepted, mapping, sweep = [root / s for s in ['first','accepted','mapping','sweep']]
        proc = fixture_run([sys.executable, '-m', 'stage1', 'trim', '--project', str(source),
            '--targets','proof','--out',str(first),'--tier','kernel','--cone','stream','--max-seconds','180'],
            capture_output=True,text=True)
        self.assertEqual(proc.returncode,0,proc.stderr)
        accepted.mkdir()
        for name in ['identity.json','provenance.json']:
            shutil.copy2(first/name,accepted/name)
        provenance=json.loads((accepted/'provenance.json').read_text())
        for row in provenance['modules']:
            for decl in row['declarations']:decl['status']='kept'
        atomic(accepted/'provenance.json',provenance)
        atomic(accepted/'plan.json',{'edits':[],'retention':{}})
        atomic(accepted/'gate.json',json.loads((first/'evidence/baseline.json').read_text()))
        (accepted/'result').symlink_to(first/'work',target_is_directory=True)
        (accepted/'evidence').symlink_to(first/'evidence',target_is_directory=True)
        mapping.mkdir();(mapping/'evidence').mkdir()
        args=Namespace(resume_verified=first,accepted_run=accepted,reuse_cone_from=first,
                       targets='proof',scope_module=None,fresh_kernel_replay=False)
        ctx=prepare(args,Runner(mapping/'evidence',120,minimum_free=MIN_FREE))
        data=classify(ctx['index'],ctx['reach']['cone'],ctx['sources'],ctx['paths'],ctx['baseline'])
        inventories,_=retained_commands(first,ctx['identity'],ctx['versions'])
        validation=validate_sample(data,inventories,size=1)
        self.assertTrue(validation['passed'],validation)
        data['fixed']=[];write_classification(mapping,data)
        atomic(mapping/'identity.json',ctx['identity']);atomic(mapping/'sample-validation.json',validation)
        proc=fixture_run([sys.executable,'-m','stage1','sweep','--resume-verified',str(first),
            '--accepted-run',str(accepted),'--reuse-cone-from',str(first),'--classification',str(mapping),
            '--targets','proof','--out',str(sweep),'--max-seconds','180','--rebuild-seconds','10',
            '--final-rebuild-seconds','10','--gate-seconds','20','--max-rebuilds','12',
            '--instances','--minimum-free-bytes',str(MIN_FREE)],capture_output=True,text=True)
        self.assertEqual(proc.returncode,0,proc.stderr)
        text=(sweep/'result/Base.lean').read_text()
        self.assertNotIn('unusedPlain',text)
        self.assertIn('class Needed',text)
        self.assertIn('requiredInstance',text)
        self.assertIn('unusedDecorated',text)
        results=json.loads((sweep/'sweep-results.json').read_text())
        self.assertGreater(results['phases']['ordinary']['accepted_records'],0)
        self.assertEqual(results['phases']['instances']['accepted_records'],0)
        self.assertLessEqual(results['rebuilds'],12)
        self.assertTrue(json.loads((sweep/'gate.json').read_text())['passed'])
        self.assertFalse(any(p.name.endswith('-build.log') for p in (sweep/'evidence').iterdir()))
        # A separate instance pass must leave all ordinary proposals alone.
        only=root/'instance-only'
        proc=fixture_run([sys.executable,'-m','stage1','sweep','--resume-verified',str(first),
            '--accepted-run',str(accepted),'--reuse-cone-from',str(first),'--classification',str(mapping),
            '--targets','proof','--out',str(only),'--max-seconds','90','--rebuild-seconds','10',
            '--final-rebuild-seconds','10','--gate-seconds','20','--max-rebuilds','4',
            '--instances-only','--minimum-free-bytes',str(MIN_FREE)],capture_output=True,text=True)
        self.assertEqual(proc.returncode,0,proc.stderr)
        only_text=(only/'result/Base.lean').read_text()
        self.assertIn('unusedPlain',only_text)
        self.assertIn('requiredInstance',only_text)
        only_stats=json.loads((only/'sweep-results.json').read_text())
        self.assertEqual(set(only_stats['phases']),{'instances'})
        self.assertGreater(only_stats['phases']['instances']['proposed_commands'],0)
        self.assertGreaterEqual(only_stats['rebuilds'],1)
        self.assertEqual(only_stats['new_records'],0)
        self.assertTrue(json.loads((only/'gate.json').read_text())['passed'])
        # A stopped build-only checkpoint is untrusted search evidence. Even
        # an exact classified subset must rebuild and pass a fresh full gate.
        def finalize(previous, output):
            return fixture_run([sys.executable,'-m','stage1','sweep','--resume-verified',str(first),
                '--accepted-run',str(accepted),'--reuse-cone-from',str(first),'--classification',str(mapping),
                '--targets','proof','--out',str(output),'--max-seconds','90','--rebuild-seconds','10',
                '--final-rebuild-seconds','10','--gate-seconds','20','--max-rebuilds','1',
                '--finalize-checkpoint-from',str(previous),'--minimum-free-bytes',str(MIN_FREE)],
                capture_output=True,text=True)
        finished=root/'finalized'
        proc=finalize(sweep,finished)
        self.assertEqual(proc.returncode,0,proc.stderr)
        self.assertNotIn('unusedPlain',(finished/'result/Base.lean').read_text())
        trials=json.loads((finished/'trial-summary.json').read_text())
        self.assertEqual(len(trials),1)
        self.assertTrue(trials[0]['full_gate'])
        self.assertTrue(json.loads((finished/'gate.json').read_text())['passed'])
        bad=root/'bad-checkpoint';(bad/'ordinary').mkdir(parents=True)
        for filename in ['identity.json','mapping-reference.json','checkpoint.json']:
            shutil.copy2(sweep/filename,bad/filename)
        needed=next(e for e in data['edits']if ['neededValue']in [list(k)for k in e['keys']])
        atomic(bad/'ordinary/restore.json',{'accepted_build_only':[needed]})
        rejected=root/'rejected-finalization'
        proc=finalize(bad,rejected)
        self.assertEqual(proc.returncode,0,proc.stderr)
        self.assertIn('unusedPlain',(rejected/'result/Base.lean').read_text())
        self.assertIn('class Needed',(rejected/'result/Base.lean').read_text())
        self.assertEqual(json.loads((rejected/'sweep-results.json').read_text())['new_records'],0)

    @unittest.skipUnless(os.getenv("STAGE1_FIXTURE_TIER") == "kernel", "probe resume checks the kernel tier")
    def test_opt_in_probe_reuses_build_and_restores_a_required_instance(self):
        root = Path(tempfile.mkdtemp(prefix="stage1-probe-")).resolve()
        source = root / "input"
        source.mkdir()
        (source / "lean-toolchain").write_text(os.environ.get("STAGE1_FIXTURE_PIN", PIN) + "\n")
        (source / "lakefile.toml").write_text(
            'name = "Probe"\ndefaultTargets = ["Solution"]\n[[lean_lib]]\nname = "Solution"\n')
        (source / "Solution.lean").write_text(
            'class Needed where value : Nat\ninstance requiredInstance : Needed := ⟨0⟩\n'
            '#synth Needed\ndef survivingUse : Nat := Needed.value\n'
            '@[simp] theorem unusedDecorated : (0 : Nat) = 0 := rfl\n'
            'theorem proof : True := True.intro\n')
        setup = fixture_run(["lake", "update"], cwd=source, capture_output=True, text=True)
        self.assertEqual(setup.returncode, 0, setup.stderr)
        first, probe = root / "first", root / "probe"
        trim = fixture_run([sys.executable, "-m", "stage1", "trim", "--project", str(source),
            "--targets", "proof", "--out", str(first), "--tier", "kernel", "--cone", "stream",
            "--max-seconds", "120"], capture_output=True, text=True)
        self.assertEqual(trim.returncode, 0, trim.stderr)
        # Use the untouched verified baseline as the accepted input so that
        # survivingUse remains and forces restoration of its implicit instance.
        from .runtime import atomic
        baseline = root / "baseline-reference"
        baseline.mkdir()
        for name in ("identity.json", "provenance.json", "plan.json", "gate.json"):
            shutil.copy2(first / name, baseline / name)
        trusted = json.loads((first / "evidence/baseline.json").read_text())
        atomic(baseline / "gate.json", trusted)
        provenance = json.loads((first / "provenance.json").read_text())
        for row in provenance["modules"]:
            for decl in row["declarations"]:
                decl["status"] = "kept"
        atomic(baseline / "provenance.json", provenance)
        atomic(baseline / "plan.json", {"edits": [], "retention": {}})
        (baseline / "evidence").symlink_to(first / "evidence", target_is_directory=True)
        (baseline / "result").symlink_to(first / "work", target_is_directory=True)
        proc = fixture_run([sys.executable, "-m", "stage1", "probe", "--resume-verified", str(first),
            "--accepted-run", str(baseline), "--reuse-cone-from", str(first), "--inventory-from", str(first),
            "--targets", "proof", "--out", str(probe), "--max-seconds", "120",
            "--rebuild-seconds", "10", "--gate-seconds", "45",
            # Tiny hosted fixtures use the same explicit floor as other tests.
            # Retained project commands keep their explicit 15 GB requirement.
            "--minimum-free-bytes", str(MIN_FREE)], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        results = json.loads((probe / "probe-results.json").read_text())["buckets"]
        self.assertEqual(results["decorated_or_attribute_referenced"]["accepted_declarations"], 1)
        self.assertEqual(results["instance"]["accepted_declarations"], 0)
        self.assertEqual(results["instance"]["restored_commands"], 1)
        self.assertIn("requiredInstance", (probe / "result/Solution.lean").read_text())
        self.assertTrue(json.loads((probe / "gate.json").read_text())["passed"])
        self.assertFalse(any(p.name.endswith("-build.log") for p in (probe / "evidence").iterdir()))

    @unittest.skipUnless(os.getenv("STAGE1_FIXTURE_TIER") == "kernel", "verified cone resume uses kernel tier")
    def test_completed_cone_resumes_without_reindexing(self):
        root = Path(tempfile.mkdtemp(prefix="stage1-cone-resume-")).resolve()
        source = root / "input"
        source.mkdir()
        (source / "lean-toolchain").write_text(os.environ.get("STAGE1_FIXTURE_PIN", PIN) + "\n")
        (source / "lakefile.toml").write_text(
            'name = "Reuse"\ndefaultTargets = ["Solution"]\n[[lean_lib]]\nname = "Solution"\n')
        (source / "Solution.lean").write_text("theorem proof : True := True.intro\n")
        # A reusable input includes Lake's resolved manifest before identity is
        # captured. Generate the correct format for each pinned Lake version.
        setup = fixture_run(["lake", "update"], cwd=source, capture_output=True, text=True)
        self.assertEqual(setup.returncode, 0, setup.stderr)
        first, resumed = root / "first", root / "resumed"
        common = [sys.executable, "-m", "stage1", "trim", "--project", str(source),
                  "--targets", "proof", "--tier", "kernel", "--max-seconds", "120"]
        for output, extra in ((first, []), (resumed, ["--resume-verified", str(first),
                "--reuse-cone-from", str(first), "--max-declaration-modules", "1"])):
            proc = fixture_run([*common, "--out", str(output), *extra], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertTrue(json.loads((output / "gate.json").read_text())["passed"])
        state = json.loads((resumed / "checkpoint.json").read_text())
        self.assertEqual(state["cone_receipt"]["reused_from"], str(first))
        self.assertFalse(list((resumed / "evidence").glob("*-cone.log")))
        self.assertEqual((resumed / "result/Solution.lean").read_bytes(), (source / "Solution.lean").read_bytes())

    def test_module_pass_removes_an_unrelated_default_library_with_initialization(self):
        root = Path(tempfile.mkdtemp(prefix="stage1-outside-closure-")).resolve()
        source, out = root / "input", root / "output"
        source.mkdir()
        (source / "lean-toolchain").write_text(os.environ.get("STAGE1_FIXTURE_PIN", PIN) + "\n")
        (source / "lakefile.toml").write_text(
            'name = "ModuleCut"\ndefaultTargets = ["Solution", "Noise"]\n'
            '[[lean_lib]]\nname = "Solution"\n[[lean_lib]]\nname = "Noise"\n')
        (source / "Solution.lean").write_text("theorem proof : True := True.intro\n")
        (source / "Noise.lean").write_text(
            'initialize unrelatedState : IO.Ref Nat ← IO.mkRef 0\n'
            'macro "unrelatedZero" : term => `(0)\n'
            'theorem unrelatedProof : True := True.intro\n')
        proc = fixture_run([
            sys.executable, "-m", "stage1", "trim", "--project", str(source), "--targets", "proof",
            "--out", str(out), "--tier", os.environ.get("STAGE1_FIXTURE_TIER", "kernel"),
            "--max-seconds", "60",
        ], fresh=True, capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        gate = json.loads((out / "gate.json").read_text())
        self.assertEqual(gate["tier"], os.environ.get("STAGE1_FIXTURE_TIER", "kernel"), gate)
        self.assertTrue(gate["passed"])
        self.assertEqual(gate["exact_statement_diff"], "pass")
        self.assertFalse((out / "result/Noise.lean").exists())
        self.assertTrue((source / "Noise.lean").exists())
        modules = {row["module"]: row for row in json.loads((out / "provenance.json").read_text())["modules"]}
        self.assertEqual(modules["Noise"]["status"], "outside-closure")
        self.assertTrue(all(d["status"] == "outside-closure" for d in modules["Noise"]["declarations"]))
        size = json.loads((out / "size.json").read_text())["scopes"]
        self.assertEqual(size["whole_package"]["reductions"]["module_pass"]["files"], 1)
        self.assertEqual(size["whole_package"]["reductions"]["declaration_pass"]["declarations"], 0)
        self.assertEqual(size["closure"]["before"], size["closure"]["after"])

    def test_compiled_index_retains_both_generated_theorem_copies(self):
        root = Path(tempfile.mkdtemp(prefix="stage1-shared-congruence-")).resolve()
        (root / "Probe").mkdir()
        (root / "evidence").mkdir()
        pin = os.getenv("STAGE1_FIXTURE_PIN", PIN)
        (root / "lean-toolchain").write_text(pin + "\n")
        (root / "lakefile.toml").write_text(
            'name = "probe"\ndefaultTargets = ["Probe"]\n'
            '[[lean_lib]]\nname = "Probe"\nglobs = ["Probe.+"]\n')
        (root / "Probe/Base.lean").write_text("import Lean\ndef demo (n : Nat) : Nat := n\n")
        for side in ("Left", "Right"):
            (root / f"Probe/{side}.lean").write_text(
                f"import Probe.Base\ntheorem proof{side} (a b : Nat) (h : a = b) : "
                "demo a = demo b := demo.congr_simp a b h\n")
        # Build and import Lean before comparing the two compiled copies, as in
        # the adjacent generated-inventory fixture. A cold import can exceed 30 s.
        adapter = adapter_for(root, Runner(root / "evidence", 180), None, ["proofLeft"], "kernel")
        adapter.build(root, {})
        rows = adapter.index(root, ["Probe.Base", "Probe.Left", "Probe.Right"])
        self.assertEqual([(row["module"], decl["canonical_module"])
                          for row in rows for decl in row["declarations"]
                          if decl["name"] == "demo.congr_simp"],
                         [("Probe.Left", "Probe.Left"), ("Probe.Right", "Probe.Left")])

    @unittest.skipUnless(os.getenv("STAGE1_FIXTURE_TIER") == "kernel", "expected inventory exercises the kernel-tier retained path")
    def test_expected_generated_inventory_cross_module_disappearance(self):
        from .__main__ import check_inventory
        from .expected_inventory import prepare, check
        root = Path(tempfile.mkdtemp(prefix="stage1-expected-congruence-")).resolve()
        (root / "Probe").mkdir()
        (root / "evidence").mkdir()
        (root / "lean-toolchain").write_text(os.getenv("STAGE1_FIXTURE_PIN", PIN) + "\n")
        (root / "lakefile.toml").write_text(
            'name = "probe"\ndefaultTargets = ["Probe"]\n'
            '[[lean_lib]]\nname = "Probe"\nglobs = ["Probe.+"]\n')
        base = "import Init\ndef demo (n : Nat) : Nat := n\n"
        (root / "Probe/Base.lean").write_text(base)
        for side in ("Left", "Right"):
            (root / f"Probe/{side}.lean").write_text(
                f"import Probe.Base\ntheorem proof{side} (a b : Nat) (h : a = b) : "
                "demo a = demo b := demo.congr_simp a b h\n")
        (root / "Probe/Main.lean").write_text(
            "import Probe.Left\nimport Probe.Right\ntheorem proof : True := True.intro\n")
        # Both gates may replay the core library from an empty environment.
        shared(self)
        runner = Runner(root / "evidence", 480)
        # This dependency-free four-module fixture writes under 1 MiB. Explicit
        # 128/64 MiB budgets still preserve the production floor/shutdown reserve.
        runner.space_estimates.update(build=128 * 1024**2, export=64 * 1024**2)
        adapter = adapter_for(root, runner, None, ["proof"], "kernel")
        versions = adapter.preflight(root)
        modules = {m: root / (m.replace('.', '/') + '.lean')
                   for m in ['Probe.Base', 'Probe.Left', 'Probe.Right', 'Probe.Main']}
        builds = adapter.build(root, modules)
        before = adapter.index(root, modules)
        trusted = adapter.gate(root, modules, {'proof': 'Probe.Main'}, versions, builds=builds)
        commands, records, edits = [], [], []
        for cid, (module, name) in enumerate([('Probe.Base', 'demo'), ('Probe.Left', 'proofLeft'),
                                             ('Probe.Right', 'proofRight'), ('Probe.Main', 'proof')]):
            commands.append(dict(id=cid, aliases=[module], start=0, end=1, anchors=[name]))
            if name != 'proof':
                edits.append(Edit(module, 0, 1, ((name,),)))
        for row in before:
            for d in row['declarations']:
                cid = 0 if d['name'].startswith('demo') else {'proofLeft': 1, 'proofRight': 2, 'proof': 3}[d['name']]
                records.append(dict(module=row['module'], key=d['key'], name=d['name'],
                                    command_id=cid, in_cone=d['name'] == 'proof'))
        expected = prepare(before, edits, dict(commands=commands, records=records))
        self.assertEqual([x['key'] for x in expected['helpers']], [['demo', 'congr_simp']])
        # The allowance is frozen before editing or rebuilding any source.
        (root / 'expected-before-build.json').write_text(json.dumps(expected, sort_keys=True))
        (root / 'Probe/Base.lean').write_text('import Init\n')
        for side in ('Left', 'Right'):
            (root / f'Probe/{side}.lean').write_text('import Probe.Base\n')
        builds = adapter.build(root, modules)
        after = adapter.index(root, modules)
        with self.assertRaises(ValueError):
            check_inventory(before, after, edits)
        receipt = check(before, after, edits, expected)
        self.assertEqual(len(receipt['removed_helper_copies']), 2)
        gate = adapter.gate(root, modules, {'proof': 'Probe.Main'}, versions,
                            baseline=trusted, builds=builds)
        self.assertTrue(gate['passed'])
        self.assertEqual(gate['exact_statement_diff'], 'pass')
        self.assertTrue(gate['kernel_replay'])
        with (root / 'Probe/Right.lean').open('a') as stream:
            stream.write('theorem unexpected : True := True.intro\n')
        adapter.build(root, modules)
        with self.assertRaisesRegex(ValueError, 'outside expected'):
            check(before, adapter.index(root, modules), edits, expected)

    @unittest.skipUnless(os.getenv("STAGE1_FIXTURE_TIER") == "kernel", "expected inventory exercises the kernel-tier retained path")
    def test_generated_audit_retained_owner_changes(self):
        from .__main__ import check_inventory
        from .generated_inventory import prepare, check
        root = Path(tempfile.mkdtemp(prefix="stage1-generated-audit-")).resolve()
        (root / "Probe").mkdir()
        (root / "evidence").mkdir()
        (root / "lean-toolchain").write_text(os.getenv("STAGE1_FIXTURE_PIN", PIN) + "\n")
        (root / "lakefile.toml").write_text(
            'name = "probe"\ndefaultTargets = ["Probe"]\n'
            '[[lean_lib]]\nname = "Probe"\nglobs = ["Probe.+"]\n')
        base = "import Init\ndef demo (n : Nat) : Nat := n\n"
        (root / "Probe/Base.lean").write_text(base)
        for side in ("Left", "Right"):
            (root / f"Probe/{side}.lean").write_text(
                f"import Probe.Base\ntheorem proof{side} (a b : Nat) (h : a = b) : "
                "demo a = demo b := demo.congr_simp a b h\n")
        (root / "Probe/Main.lean").write_text(
            "import Probe.Left\nimport Probe.Right\ntheorem proof : True := True.intro\n")
        # Both gates may replay the core library from an empty environment.
        shared(self)
        runner = Runner(root / "evidence", 480)
        # This dependency-free four-module fixture writes under 1 MiB. Explicit
        # 128/64 MiB budgets still preserve the production floor/shutdown reserve.
        runner.space_estimates.update(build=128 * 1024**2, export=64 * 1024**2)
        adapter = adapter_for(root, runner, None, ["proof"], "kernel")
        versions = adapter.preflight(root)
        modules = {m: root / (m.replace('.', '/') + '.lean')
                   for m in ['Probe.Base', 'Probe.Left', 'Probe.Right', 'Probe.Main']}
        builds = adapter.build(root, modules)
        before = adapter.index(root, modules)
        trusted = adapter.gate(root, modules, {'proof': 'Probe.Main'}, versions, builds=builds)
        commands, records, edits = [], [], []
        for cid, (module, name) in enumerate([('Probe.Base', 'demo'), ('Probe.Left', 'proofLeft'),
                                             ('Probe.Right', 'proofRight'), ('Probe.Main', 'proof')]):
            commands.append(dict(id=cid, aliases=[module], start=0, end=1, anchors=[name]))
            if name == 'proofLeft':
                edits.append(Edit(module, 0, 1, ((name,),)))
        for row in before:
            for d in row['declarations']:
                cid = 0 if d['name'].startswith('demo') else {'proofLeft': 1, 'proofRight': 2, 'proof': 3}[d['name']]
                records.append(dict(module=row['module'], key=d['key'], name=d['name'],
                                    command_id=cid, in_cone=d['name'] == 'proof'))
        expected = prepare(before, edits, dict(commands=commands, records=records))
        self.assertEqual([x['key'] for x in expected['generated']], [['demo', 'congr_simp']])
        external_mapping=dict(commands=commands[1:],records=[{**r,'command_id':None} if r['name'].startswith('demo') else r
                                                           for r in records if r['name']!='demo'])
        external_before=[r for r in before if r['module']!='Probe.Base']
        external_expected=prepare(external_before,edits,external_mapping,dependency_artifacts=[dict(
            module='Probe.Base',source=str(root/'Probe/Base.lean'),
            ilean=str(root/'.lake/build/lib/lean/Probe/Base.ilean'),
            olean=str(root/'.lake/build/lib/lean/Probe/Base.olean'))])
        # The allowance is frozen before editing or rebuilding any source.
        (root / 'expected-before-build.json').write_text(json.dumps(expected, sort_keys=True))
        (root / 'Probe/Left.lean').write_text('import Probe.Base\n')
        builds = adapter.build(root, modules)
        after = adapter.index(root, modules)
        with self.assertRaises(ValueError):
            check_inventory(before, after, edits)
        receipt = check(before, after, edits, expected)
        self.assertEqual(receipt['change_counts'], dict(disappearance=1, owner_change=1))
        self.assertEqual(check(external_before,[r for r in after if r['module']!='Probe.Base'],edits,
                               external_expected)['change_counts'],dict(disappearance=1,owner_change=1))
        self.assertEqual((root / 'Probe/Base.lean').read_text(), base)
        (root / 'generated-change-provenance.json').write_text(json.dumps(receipt, sort_keys=True))
        gate = adapter.gate(root, modules, {'proof': 'Probe.Main'}, versions,
                            baseline=trusted, builds=builds)
        self.assertTrue(gate['passed'])
        self.assertEqual(gate['exact_statement_diff'], 'pass')
        self.assertTrue(gate['kernel_replay'])
        with (root / 'Probe/Right.lean').open('a') as stream:
            stream.write('theorem unexpected : True := True.intro\n')
        adapter.build(root, modules)
        with self.assertRaisesRegex(ValueError, 'source/unknown'):
            check(before, adapter.index(root, modules), edits, expected)

    def run_trim(self, name, broken=False, extra=()):
        root = Path(tempfile.mkdtemp(prefix=f"stage1-{name}-"))
        original = root / "original"
        original.mkdir()
        create_project(original, broken)
        start = time.monotonic()
        proc = fixture_run([
            sys.executable, "-m", "stage1", "trim", "--project", str(original),
            "--targets", "used", "--out", str(root / "out"), "--max-seconds", "120",
            "--tier", os.environ.get("STAGE1_FIXTURE_TIER", "auto"),
            *extra,
        ], capture_output=True, text=True, check=False)
        print(f"{name}: {time.monotonic()-start:.3f} s, evidence in {root}")
        self.assertFalse((original / ".lake").exists())
        self.assertTrue(all((original / name).read_text().startswith(text)
                            for name, text in SOURCES.items()))
        return proc, root / "out"

    def test_exact_trim_and_restore(self):
        proc, out = self.run_trim("trim")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        gate = json.loads((out / "gate.json").read_text())
        self.assertTrue(gate["passed"])
        if gate["tier"] != os.environ.get("STAGE1_FIXTURE_TIER", "kernel"):
            for path in sorted((out / "evidence").glob("*comparator.log")):
                print("Comparator diagnostics:", path.read_text()[-8000:])
        self.assertEqual(gate["tier"], os.environ.get("STAGE1_FIXTURE_TIER", "kernel"), gate)
        self.assertTrue(all(row["replay"]["exit_code"] == 0 for row in gate["kernel_replay"]))
        self.assertEqual(gate["exact_statement_diff"], "pass")
        receipts = (json.loads(path.read_text()) for path in (out / "evidence").glob("*.json"))
        peaks = [record["peak_rss_bytes"] for record in receipts
                 if isinstance(record, dict) and "peak_rss_bytes" in record]
        # The driver can reach its peak while planning between subprocesses.
        # Command receipts are a lower bound on the aggregate run peak.
        self.assertGreaterEqual(gate["peak_rss_bytes"], max(peaks))
        self.assertLessEqual(gate["peak_rss_bytes"], 36 * 1024**3)
        print("Disk telemetry:", gate["disk"])
        provenance = json.loads((out / "provenance.json").read_text())
        modules = {row["module"]: row for row in provenance["modules"]}
        self.assertEqual({m: r["status"] for m, r in modules.items()},
                         {"Fixture": "kept", "Fixture.EmptyAfter": "kept", "Fixture.Unused": "outside-closure"})
        rows = {d["name"]: d["status"] for row in modules.values() for d in row["declarations"]}
        self.assertEqual(rows["wholeUnused"], "outside-closure")
        expected_removed = {"unused", "onlyUnused", "deadMatch"}
        protected_families = {"deadWhere", "deadWhere.aux", "deadWhere.aux.match_1",
                            "deadWhere.aux._f", "deadWhere.aux._sunfold",
                            "deadWhere.aux._unsafe_rec", "DeadStructure.field",
                            "DeadStructure.mk._flat_ctor"}
        generated = {"", "._sizeOf_1", "._sizeOf_inst", ".casesOn", ".ctorIdx",
                     ".mk", ".mk.inj", ".mk.injEq", ".mk.noConfusion", ".mk.sizeOf_spec",
                     ".noConfusion", ".noConfusionType", ".rec", ".recOn"}
        protected_families |= {family + suffix for family in ("DeadStructure", "DeadInductive")
                               for suffix in generated}
        # Compiled helpers of removed source commands may disappear only with
        # compiled owner attribution and no references from kept declarations.
        expected_removed |= protected_families
        self.assertEqual({name for name, state in rows.items() if state == "restored-after-failure"}, {"trigger"})
        self.assertEqual({name for name, state in rows.items() if state == "removed"}, expected_removed)
        expected_kept = {
            "used", "onlyPick", "localSimp", "globalSimp", "hidden", "other",
            "_private.Fixture.0.privateProof", "termFixtureZero", "termFixturePlain",
            "Example.termNn", "Example._aux_Fixture___macroRules_Example_termNn_1",
            "_aux_Fixture___macroRules_termFixturePlain_1",
            "_aux_Fixture___macroRules_termFixtureZero_1",
        }
        expected_kept |= {"Pick" + suffix for suffix in {
            "", ".recOn", ".mk.noConfusion", ".noConfusionType", ".rec", ".mk._flat_ctor",
            ".mk", ".casesOn", ".ctorIdx", ".noConfusion", ".chosen",
        }}
        self.assertEqual({name for name, state in rows.items() if state == "kept"},
                         expected_kept)

    def test_failed_baseline_unpublished(self):
        proc, out = self.run_trim("baseline-fail", broken=True)
        self.assertEqual(proc.returncode, 1)
        self.assertFalse((out / "result").exists())
        self.assertIn("baseline", (out / "checkpoint.json").read_text())

    @unittest.skipUnless(os.getenv("STAGE1_FIXTURE_TIER") == "kernel",
                         "the scoped run exercises the kernel-only integration")
    def test_module_pass_removes_unrelated_unbuilt_modules(self):
        proc, out = self.run_trim("scoped", extra=("--scope-module", "Fixture", "--closure-copy", "--isolate-packages"))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        scope = json.loads((out / "build-scope.json").read_text())
        self.assertEqual(scope["editable_modules"], ["Fixture", "Fixture.EmptyAfter"])
        size = json.loads((out / "size.json").read_text())
        self.assertEqual(size["unchanged_unbuilt_modules"], 0)
        self.assertFalse((out / "result" / "Fixture/Unused.lean").exists())
        self.assertEqual(size["scopes"]["whole_package"]["reductions"]["module_pass"]["files"], 1)
        self.assertEqual(size["scopes"]["closure"]["reductions"]["module_pass"]["files"], 0)
        self.assertIsNone(size["scopes"]["whole_package"]["before"]["declarations"])
        self.assertIsInstance(size["scopes"]["whole_package"]["after"]["declarations"], int)
        gate = json.loads((out / "gate.json").read_text())
        self.assertTrue(gate["passed"])
        self.assertIsNone(gate["fallback"])


@unittest.skipUnless(os.getenv("STAGE1_COMPARATOR_434"),
                     "requires the CI-pinned standalone Comparator")
class StandaloneFixture(unittest.TestCase):
    def test_compare_separate_challenge(self):
        root = Path(tempfile.mkdtemp(prefix="stage1-standalone-")).resolve()
        source, out = root / "input", root / "output"
        source.mkdir()
        (source / "lean-toolchain").write_text("leanprover/lean4:v4.34.1\n")
        (source / "lakefile.toml").write_text(
            'name = "Standalone"\ndefaultTargets = ["Solution"]\n'
            '[[lean_lib]]\nname = "Solution"\n[[lean_lib]]\nname = "Challenge"\n')
        (source / "Solution.lean").write_text(
            "theorem proof : True := True.intro\ntheorem dead : True := True.intro\n")
        (source / "Challenge.lean").write_text("theorem proof : True := by sorry\n")
        config = source / "comparator.json"
        config.write_text(json.dumps({"challenge_module": "Challenge",
                                      "solution_module": "Solution", "theorem_names": ["proof"],
                                      "permitted_axioms": sorted({"propext", "Classical.choice",
                                                                  "Quot.sound"})}))
        proc = fixture_run([
            sys.executable, "-m", "stage1", "trim", "--project", str(source),
            "--targets", str(config), "--out", str(out), "--tier", "full", "--max-seconds", "60",
        ], capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        gate = json.loads((out / "gate.json").read_text())
        self.assertEqual(gate["tier"], "full", gate)
        self.assertEqual(gate["comparator"]["status"], "pass")
        actual = (out / "result" / "Solution.lean").read_text()
        rejected=[]
        for receipt in sorted((out/'evidence').glob('gate-*.json')):
            value=json.loads(receipt.read_text())
            if not value.get('passed'):rejected.append(value)
        diagnostic={'gate':gate,'rejected_candidate_gates':rejected,'stdout':proc.stdout,'stderr':proc.stderr}
        for rel in ['plan.json','module-plan.json','checkpoint.json','evidence/search-fallback.json']:
            path=out/rel
            diagnostic[rel]=json.loads(path.read_text()) if path.exists() else None
        diagnostic['comparator_logs']={path.name:path.read_text()[-8000:] for path in (out/'evidence').glob('*comparator-434.log')}
        self.assertEqual(actual.strip(), "theorem proof : True := True.intro",
                         json.dumps(diagnostic,sort_keys=True))


@unittest.skipUnless(os.getenv("STAGE1_TEST_STREAM") == "1" and shutil.which("lake"),
                     "stream comparison is a separate timed tier")
class StreamFixture(unittest.TestCase):
    def test_import_and_stream_have_identical_cones_and_owners(self):
        from .adapter import adapter_for

        workspace = Path(tempfile.mkdtemp(prefix="stage1-stream-fixture-")).resolve()
        source, evidence = workspace / "input", workspace / "evidence"
        source.mkdir()
        evidence.mkdir()
        create_project(source)
        targets = ["used", "trigger", "unused"]
        runner = Runner(evidence, 240)
        adapter = adapter_for(source, runner, None, targets)
        adapter.preflight(source)
        _, modules, _, _ = adapter.discover(source)
        adapter.build(source, modules)
        measured = {}
        maps = {}
        for mode in ("import", "stream"):
            began = time.monotonic()
            result, receipt = adapter.cone(source, {"Fixture"}, mode)
            maps[mode] = {tuple(row["key"]): row["module"] for row in result["owners"]}
            self.assertEqual(set(maps[mode]), {tuple(key) for key in result["cone"]})
            measured[mode] = {"wall_seconds": time.monotonic() - began,
                              "subprocess_peak_rss_bytes": receipt["peak_rss_bytes"],
                              "declarations": len(maps[mode])}
            if mode == "stream":
                measured[mode].update(batches=len(receipt["batches"]),
                                      reader_seconds=receipt["child_seconds"],
                                      sqlite_seconds=receipt["ingest_seconds"])
        self.assertEqual(maps["import"], maps["stream"])
        print(json.dumps(measured, sort_keys=True))

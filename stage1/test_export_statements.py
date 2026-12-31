"""Quick runs compare statements in proof exports, and nanoda checks the proofs."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from .export_statements import StatementsDiffer, compare

AXIOMS = {"propext", "Classical.choice", "Quot.sound"}


def lines(*, value=5, body=5, axiom=None, proof=8, target_type=7, extra=0):
    """`def f : Prop := P` and `theorem t : f`, with some parts to change."""
    rows = [dict(meta={}), {"in": 1, "str": dict(pre=0, str="f")}, {"in": 2, "str": dict(pre=0, str="t")},
            {"in": 3, "str": dict(pre=0, str="P")}, {"in": 4, "str": dict(pre=0, str="Q")}, {"il": 1, "succ": 0}]
    rows += [{"in": 5 + i, "str": dict(pre=0, str=f"unused{i}")} for i in range(extra)]
    rows += [{"ie": 4, "sort": 0}, {"const": dict(name=3, us=[]), "ie": 5}, {"const": dict(name=4, us=[]), "ie": 6},
             {"const": dict(name=1, us=[]), "ie": 7}, {"ie": 8, "natVal": "1"}, {"ie": 9, "natVal": "2"},
             {"inductive": dict(types=[dict(name=3, type=4, ctors=[], levelParams=[], all=[3])], ctors=[], recs=[])},
             {"inductive": dict(types=[dict(name=4, type=4, ctors=[], levelParams=[], all=[4])], ctors=[], recs=[])},
             {"def": dict(name=1, type=4, value=body, levelParams=[], hints="abbrev", safety="safe", all=[1])}]
    if axiom:
        rows += [{"in": 50, "str": dict(pre=0, str="Classical")}, {"in": 51, "str": axiom}, {"axiom": dict(name=51, type=4, levelParams=[], isUnsafe=False)}]
    rows += [{"thm": dict(name=2, type=target_type, value=proof, levelParams=[], all=[2])}]
    return "\n".join(json.dumps(r, separators=(",", ":")) for r in rows) + "\n"


class ExportStatements(unittest.TestCase):
    def check(self, result, original=None):
        with tempfile.TemporaryDirectory() as folder:
            before, after = Path(folder)/"before.jsonl", Path(folder)/"after.jsonl"
            before.write_text(original or lines()); after.write_text(result)
            return compare(before, after, ["t"], AXIOMS, ["Missing"])

    def test_another_proof_and_other_numbers_are_the_same_statement(self):
        self.assertEqual(self.check(lines(proof=9, extra=3))["declarations"], 3)

    def test_every_part_of_a_statement_counts(self):
        for name, result in dict(statement=lines(target_type=5), definition=lines(body=6)).items():
            with self.subTest(name), self.assertRaisesRegex(ValueError, "differ in"):
                self.check(result)

    def test_a_definition_target_includes_its_value(self):
        with tempfile.TemporaryDirectory() as folder:
            before, same, other = (Path(folder)/n for n in ("before", "same", "other"))
            before.write_text(lines()); same.write_text(lines(extra=2)); other.write_text(lines(body=6))
            self.assertTrue(compare(before, same, ["f"], AXIOMS)["passed"])
            with self.assertRaises(StatementsDiffer):
                compare(before, other, ["f"], AXIOMS)

    def test_a_generated_proof_can_get_another_number(self):
        def text(number, says=5, kind="thm"):
            proof = dict(name=9, type=says, value=8, levelParams=[], all=[9])
            if kind == "def":
                proof.update(hints="abbrev", safety="safe")
            rows = [json.loads(r) for r in lines().splitlines()]
            rows[-1:-1] = [{"in": 9, "str": dict(pre=1, str=f"_proof_{number}")}, {kind: proof}, {"const": dict(name=9, us=[]), "ie": 10}]
            rows[-1]["thm"]["type"] = 10
            return "\n".join(json.dumps(r, separators=(",", ":")) for r in rows) + "\n"
        self.check(text(3), text(1))
        for name, result in dict(statement=text(3, says=6), definition=text(3, kind="def")).items():
            with self.subTest(name), self.assertRaises(StatementsDiffer):
                self.check(result, text(1))

    def test_only_the_written_name_of_a_bound_variable_counts(self):
        def text(name, *numbers):
            rows = [json.loads(r) for r in lines().splitlines()]
            parts = [{"str": dict(pre=0, str=name)}]
            for n in numbers:
                parts.append({"num": dict(pre=9 + len(parts), i=n)} if isinstance(n, int) else {"str": dict(pre=9 + len(parts), str=n)})
            rows[-1:-1] = [{"in": 10 + i, **p} for i, p in enumerate(parts)] + [
                {"forallE": dict(name=9 + len(parts), type=4, body=5, binderInfo="default"), "ie": 10}]
            rows[-1]["thm"]["type"] = 10
            return "\n".join(json.dumps(r, separators=(",", ":")) for r in rows) + "\n"
        hidden = lambda name, number: text(name, "_@", "M", number, "_hygCtx", "_hyg", 4)
        self.check(hidden("x", 17), hidden("x", 18))
        for other in (hidden("y", 18), text("x"), text("y")):
            with self.assertRaises(StatementsDiffer):
                self.check(other, hidden("x", 18))

    def test_only_the_standard_axioms(self):
        self.check(lines(axiom=dict(pre=50, str="choice")))
        # One part that is spelled like the axiom isn't the axiom.
        for axiom in (dict(pre=50, str="other"), dict(pre=0, str="Classical.choice")):
            with self.subTest(axiom), self.assertRaisesRegex(ValueError, "forbidden axioms"):
                self.check(lines(axiom=axiom))

    def test_an_export_cannot_say_two_things(self):
        for name, text in dict(
                declaration=lines() + lines().splitlines()[-1] + "\n",
                expression=lines().replace('{"ie":9,"natVal":"2"}', '{"ie":9,"natVal":"2"}\n{"const":{"name":4,"us":[]},"ie":7}')).items():
            with self.subTest(name), self.assertRaisesRegex(ValueError, "twice"):
                self.check(text)
        with self.assertRaisesRegex(ValueError, "0 declarations"):
            self.check(lines().replace('"str":"t"', '"str":"u"'))


@unittest.skipUnless(os.getenv("PROOF_REDUCER_TEST_NATIVE") == "1", "opt-in native pipeline")
class NativeNanodaTests(unittest.TestCase):
    def test_nanoda_rejects_a_wrong_proof(self):
        from .adapter import COMPILERS, PIN, export_targets
        pin = os.getenv("STAGE1_FIXTURE_PIN", PIN)
        if not COMPILERS[pin].protocol.bundled_comparator:
            return  # Lean doesn't ship nanoda, so quick runs don't use it.
        root = Path(tempfile.mkdtemp(prefix="nanoda-"))
        (root/"lean-toolchain").write_text(pin + "\n")
        (root/"lakefile.toml").write_text('name = "x"\ndefaultTargets = ["A"]\n[[lean_lib]]\nname = "A"\n')
        (root/"A.lean").write_text("theorem one : 1 + 1 = 2 := rfl\ntheorem two : 2 + 2 = 4 := rfl\ntheorem both : 1 + 1 = 2 ∧ 2 + 2 = 4 := ⟨one, two⟩\n")
        run = lambda *args, **kw: subprocess.run(["lake", *args], cwd=root, capture_output=True, text=True, **kw)
        run("build", check=True)
        export = run("env", "leanexport", "A", "--", *export_targets(["both"]), check=True).stdout
        def accepts(text):
            (root/"export.jsonl").write_text(text)
            (root/"config.json").write_text(json.dumps(dict(
                use_stdin=False, export_file_path=str(root/"export.jsonl"), permitted_axioms=sorted(AXIOMS), unpermitted_axiom_hard_error=True,
                num_threads=1, nat_extension=True, string_extension=True, print_success_message=True)))
            done = run("env", "nanoda_bin", str(root/"config.json"))
            return done.returncode == 0 and "with no typechecker errors" in done.stdout + done.stderr
        self.assertTrue(accepts(export))
        rows = [json.loads(line) for line in export.splitlines()]
        theorems = [r["thm"] for r in rows if "thm" in r]
        first, second = theorems[-3:-1]
        self.assertNotEqual(first["type"], second["type"])
        text = json.dumps(dict(thm=second), separators=(",", ":"))
        self.assertIn(text, export)
        # The second theorem gets the proof of the first.
        self.assertFalse(accepts(export.replace(text, json.dumps(dict(thm=dict(second, value=first["value"])), separators=(",", ":")))))

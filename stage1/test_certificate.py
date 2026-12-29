import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from stage1.certificate import digest, verify_patch_output, verify_source
from stage1.statement import audit_target, emit, render


class CertificateTests(unittest.TestCase):
    before = b"def spare := 2\ntheorem t : True := trivial\n"
    after = b"theorem t : True := trivial\n"

    def claim(self, result):
        return dict(original_sha256=digest(self.before), output_sha256=digest(result),
                    deleted_bytes=[[0, self.before.index(self.after)]])

    def test_deletion(self):
        verify_source(self.before, self.after, self.claim(self.after))

    def test_modified_bytes_even_with_rehashed_output(self):
        for result in (self.after.replace(b"True", b"False"), b"axiom bad : False\n" + self.after,
                       self.after + b"-- replacement\n"):
            with self.assertRaisesRegex(ValueError, "specified deletions"):
                verify_source(self.before, result, self.claim(result))

    def test_invalid_range(self):
        with self.assertRaises(ValueError):
            verify_source(self.before, self.after, dict(self.claim(self.after), deleted_bytes=[[-1, 3]]))

    def test_inventory(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp) / "a", Path(tmp) / "b"
            a.mkdir()
            b.mkdir()
            (a / "M.lean").write_bytes(self.before)
            (b / "M.lean").write_bytes(self.after)
            files = {"M.lean": self.claim(self.after)}
            verify_patch_output(a, b, files)
            (b / "Extra.lean").write_bytes(b"axiom bad : False")
            with self.assertRaises(ValueError):
                verify_patch_output(a, b, files)

    def test_challenge_only_placeholder(self):
        row = dict(name="Demo.t", module="Challenge", type="True", axioms=["sorryAx"])
        self.assertEqual(audit_target([row], "Demo.t", "Challenge", generated=True), "True")
        for rows, generated in (([row], False), ([], True), ([row, row], True),
                                ([dict(row, module="Other")], True),
                                ([dict(row, axioms=[])], True),
                                ([dict(row, axioms=["sorryAx", "bad"])], True)):
            with self.assertRaises(ValueError):
                audit_target(rows, "Demo.t", "Challenge", generated=generated)

    def test_statement(self):
        row = dict(target="Demo.t", imports=[], levels=[], type="True", definitions=[])
        self.assertEqual(render(row), "theorem Demo.t : True := by sorry\n")
        with self.assertRaises(ValueError):
            render(dict(row, target="Demo.t\naxiom x : False"))


@unittest.skipUnless(os.getenv("PROOF_REDUCER_TEST_NATIVE") == "1", "requires Lean 4.36.0")
class NativeStatementTests(unittest.TestCase):
    def test_challenge_matches_the_stored_certificate(self):
        certificates = Path(__file__).resolve().parent.parent / "certificates"
        with tempfile.TemporaryDirectory() as tmp:
            project, out = Path(tmp) / "input", Path(tmp) / "statement"
            shutil.copytree(certificates / "fixture", project)
            subprocess.run(["lake", "build"], cwd=project, check=True)
            emit(project, "Original", "Demo.t", out)
            self.assertEqual((out / "Challenge.lean").read_bytes(),
                             (certificates / "lean436" / "Challenge.lean").read_bytes())

"""Fresh-byte proof-export capture, including mismatch and child failure."""

import hashlib
import json
from pathlib import Path
import subprocess
import signal
import sys
import tempfile
import unittest


class ExportCaptureFixtures(unittest.TestCase):
    def test_unknown_child_signal_propagates_and_cannot_be_retried_as_a_proof_failure(
        self,
    ):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            seed = root / "seed"
            seed.write_bytes(b"proof")
            output = root / "new"
            p = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(Path(__file__).with_name("export_capture.py")),
                    str(seed),
                    str(output),
                    hashlib.sha256(b"proof").hexdigest(),
                    sys.executable,
                    "-c",
                    "import os,signal;os.kill(os.getpid(),signal.SIGTERM)",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(p.returncode, -signal.SIGTERM, p.stderr)
            receipt = json.loads(Path(str(output) + ".capture.json").read_text())
            self.assertFalse(receipt["complete"])
            self.assertEqual(receipt["exit_code"], -signal.SIGTERM)

    def capture(self, original, incoming, code=0):
        with tempfile.TemporaryDirectory(prefix="stage1-export-capture-") as tmp:
            root = Path(tmp)
            seed = root / "seed"
            output = root / "new"
            seed.write_bytes(original)
            source = root / "incoming"
            source.write_bytes(incoming)
            expected = hashlib.sha256(original).hexdigest()
            proc = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(Path(__file__).with_name("export_capture.py")),
                    str(seed),
                    str(output),
                    expected,
                    sys.executable,
                    "-c",
                    "import pathlib,sys;sys.stdout.buffer.write(pathlib.Path(sys.argv[1]).read_bytes());sys.exit(int(sys.argv[2]))",
                    str(source),
                    str(code),
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, code, proc.stderr)
            self.assertEqual(seed.read_bytes(), original)
            self.assertEqual(output.read_bytes(), incoming)
            receipt = json.loads(Path(str(output) + ".capture.json").read_text())
            self.assertEqual(
                receipt["fresh_stdout_sha256"], hashlib.sha256(incoming).hexdigest()
            )
            self.assertEqual(receipt["fresh_stdout_bytes"], len(incoming))
            self.assertEqual(receipt["complete"], code == 0)
            return receipt

    def test_identical_fresh_export_writes_no_proof_blocks(self):
        r = self.capture(b"proof\n" * 250000, b"proof\n" * 250000)
        self.assertEqual(r["changed_block_bytes"], 0)

    def test_changed_and_shorter_fresh_export_is_not_replaced_by_seed(self):
        r = self.capture(b"a" * 2000000, b"b" * 1100000)
        self.assertGreater(r["changed_block_bytes"], 0)
        self.capture(b"x", b"y" * 2000000)

    def test_failed_export_never_has_a_complete_receipt(self):
        self.capture(b"valid seed proof", b"partial", 7)

    def test_changed_seed_is_rejected_without_an_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            seed = root / "seed"
            seed.write_text("changed")
            output = root / "new"
            p = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(Path(__file__).with_name("export_capture.py")),
                    str(seed),
                    str(output),
                    "0" * 64,
                    sys.executable,
                    "-c",
                    "raise AssertionError()",
                ],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(p.returncode, 0)
            self.assertFalse(output.exists())

    def test_existing_evidence_is_never_replaced(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            seed = root / "seed"
            seed.write_text("seed")
            output = root / "new"
            output.write_text("existing evidence")
            p = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(Path(__file__).with_name("export_capture.py")),
                    str(seed),
                    str(output),
                    hashlib.sha256(b"seed").hexdigest(),
                    sys.executable,
                    "-c",
                    "raise AssertionError()",
                ],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(p.returncode, 0)
            self.assertEqual(output.read_text(), "existing evidence")

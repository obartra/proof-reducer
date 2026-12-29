"""CLI and command-record fixtures. These tests never need a Lean installation."""

import argparse
import contextlib
import io
import json
import os
import signal
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from . import messages, v01
from .adapter import Lean435
from .runtime import CommandFailed, MemoryExceeded, Runner


class Messages(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.project = self.root / "Demo"
        self.project.mkdir()
        (self.project / "lean-toolchain").write_text("leanprover/lean4:v4.36.0")
        (self.project / "lakefile.toml").write_text('name = "Demo"')
        (self.project / "Demo.lean").write_text(
            "namespace Demo\ntheorem main : True := by trivial\nend Demo\n"
        )
        self.out = self.root / "result with spaces"
        self.state = self.out.with_name(self.out.name + ".proof-reducer")
        self.arguments = ["trim", str(self.project), "--out", str(self.out)]
        for sig in (signal.SIGTERM, signal.SIGINT):
            self.addCleanup(signal.signal, sig, signal.getsignal(sig))

    def cli(self, *flags, failure=None, code=1, target="Demo.main"):
        error = io.StringIO()
        args = self.arguments + (["--target", target] if target else []) + list(flags)
        with (
            patch.dict(os.environ, PROOF_REDUCER_HEAVY_LOCK=str(self.root / "lock")),
            patch("stage1.v01.defaults", return_value=(1, 8)),
            patch.object(
                v01.Pipeline, "toolchain", side_effect=failure or AssertionError("unexpected compiler call")
            ),
            patch.object(v01.Pipeline, "baseline", side_effect=AssertionError("unexpected build")),
            contextlib.redirect_stderr(error),
        ):
            try:
                status = v01.main(args)
            except SystemExit as exc:
                status = exc.code
        self.assertEqual(status, code, error.getvalue())
        self.assertNotIn("unexpected compiler call", error.getvalue())
        return error.getvalue()

    def test_before_first_commit(self):
        subprocess.run(["git", "init", "-q", self.project], check=True)
        copied = self.root / "copy"
        copied.mkdir()
        v01.preserve_git_context(self.project, copied, self.root, Runner(self.root, 30))
        self.assertFalse((copied / ".git").exists())
        self.assertFalse((self.project / ".git/index").exists())

    def command(self, text, step="build-modules", status=1, phase="baseline"):
        log = self.root / "lake.log"
        log.write_text(text)
        error = CommandFailed({"step": step, "log": log.name, "exit_code": status})
        error.log_path = log
        return self.diagnose(error, phase)

    def diagnose(self, error, phase="baseline"):
        from types import SimpleNamespace

        args = SimpleNamespace(
            target=["Demo.main"],
            jobs=1,
            memory_gib=8,
            max_seconds=5,
            baseline_seconds=90,
            out=self.out,
            invocation=self.arguments,
        )
        pipeline = SimpleNamespace(checkpoint={"phase": phase}, state=self.root)
        return messages.diagnose(error, args, pipeline)

    def test_bad_proof(self):
        message = self.command(
            "⚠ [2/4] Building Demo\nwarning: Demo.lean:1:0: unused\ntrace: .> LEAN_PATH=foo\n"
            "error: Demo.lean:2:33: Tactic decide proved that\n  1 + 1 = 3\nis false\n"
            "error: Other.lean:4:5: missing\nerror: Lean exited with code 1\n"
            "Some required targets logged failures:\n- Demo\nerror: build failed"
        )
        self.assertIn("Demo.lean:2:33", message.detail)
        self.assertIn("is false", message.detail)
        self.assertIn("1 more", message.detail)
        self.assertNotIn("LEAN_PATH", message.detail)
        self.assertNotIn("warning", message.detail)
        self.assertNotIn("required targets", message.detail)
        self.assertIn("--out", message.hint)
        self.assertIn(str(self.root / "lake.log"), message.render())

    def test_missing_import(self):
        self.assertIn(
            "unknown module", self.command("Demo.lean:1:0: error: unknown module prefix 'Foo'").detail
        )

    def test_lakefile(self):
        msg = self.command(
            "error: lakefile.toml:2:1: unexpected token\nerror: configuration failed", "lake-config"
        )
        self.assertIn("unexpected token", msg.detail)
        self.assertEqual(msg.code, "lake-setup")

    def test_download(self):
        msg = self.command("fatal: unable to access 'repo': Could not resolve host", "dependencies")
        self.assertEqual(msg.kind, "resource")
        self.assertIn("connection", msg.hint)

    def test_killed_and_tail(self):
        msg = self.command("\n".join(map(str, range(20))), status=-9)
        self.assertEqual(msg.code, "process-killed")
        self.assertIn("memory", msg.title)
        self.assertEqual(len(messages.excerpt(msg.log).splitlines()), 10)

    def test_crash_is_not_a_failed_check(self):
        for phase in ("baseline", "merged-candidate"):
            message = self.command("", step="dependency-audit", status=139, phase=phase)
            self.assertEqual(message.kind, "bug")
            self.assertIn("crashed (exit code 139)", message.detail)
            self.assertEqual(message.log, self.root / "lake.log")

    def test_missing_folder(self):
        self.arguments[1] = "absent-project-folder"
        self.assertIn("absent-project-folder doesn’t exist", self.cli())

    def test_not_lake(self):
        (self.project / "lean-toolchain").unlink()
        self.assertIn("lean-toolchain", self.cli())

    def test_version_and_retry(self):
        pin = self.project / "lean-toolchain"
        pin.write_text("leanprover/lean4:v4.36.1")
        self.assertIn("closest version it supports is 4.36.0", self.cli())
        old = next(self.root.glob("*.attempt-*/records/report.json"))
        saved = old.read_bytes()
        self.assertNotIn("--resume", old.with_suffix(".md").read_text())
        pin.write_text("leanprover/lean4:v4.36.0")
        self.assertIn("network", self.cli(failure=ConnectionError("network lost")))
        self.assertEqual(old.read_bytes(), saved)

    def test_short_name(self):
        self.assertIn(
            "Did you mean Demo.main",
            self.cli(target="main", failure=ValueError("target missing from the Lake module index: main")),
        )

    def test_typo(self):
        self.assertIn(
            "Did you mean Demo.main",
            self.cli(
                "--quiet", target="Demo.mian", failure=ValueError("Cannot find Demo.mian in the project.")
            ),
        )

    def test_keep(self):
        keep = self.root / "keep"
        keep.write_text("Demo.mian")
        self.assertIn(
            "Demo.main",
            self.cli("--keep", str(keep), failure=ValueError("--keep declaration not found: Demo.mian")),
        )

    def test_sorry(self):
        with self.assertRaises(ValueError) as caught:
            Lean435.gate(None, None, [], {"Demo.main": "Demo"}, {}, builds=[], axioms=["sorryAx"])
        msg = self.diagnose(caught.exception)
        self.assertIn("sorry", msg.title)
        self.assertIn("Demo.main", msg.detail)
        self.assertIn("proof", msg.hint)

    def test_changed_source(self):
        self.cli(failure=ConnectionError("offline"))
        self.assertIn("--resume", self.cli())
        (self.project / "Demo.lean").write_text("theorem corrected : True := by trivial")
        msg = self.cli()
        self.assertNotIn("--resume", msg)
        self.assertIn("result with spaces-2", msg)
        self.assertIn("changed", msg)

    def test_no_resume(self):
        msg = self.cli("--resume")
        self.assertIn("no run to resume", msg)
        self.assertIn("proof-reducer trim", msg)

    def test_time(self):
        msg = self.cli("--max-seconds", "5")
        self.assertIn("--max-seconds 5", msg)
        self.assertIn("Increase", msg)

    def test_missing_target(self):
        msg = self.cli(target=None, code=2)
        self.assertIn("--target Demo.main", msg)
        self.assertNotIn("usage:", msg)

    def test_jobs(self):
        self.assertIn("--jobs 1", self.cli("--jobs", "0", code=2))

    def test_memory(self):
        self.assertIn("--memory-gib 8", self.diagnose(MemoryExceeded()).detail)

    def test_verification(self):
        msg = self.command("error: rejected", step="compare", phase="merged-candidate")
        self.assertEqual(msg.kind, "verification")
        for word in ("Demo.main", "compare", "unchanged", "No result"):
            self.assertIn(word, msg.render())

    def test_bug(self):
        msg = self.cli("--quiet", failure=KeyError("lost"))
        report = json.loads((self.state / "report.json").read_text())
        self.assertEqual(report["error_kind"], "bug")
        self.assertEqual(report["error"], "'lost'")
        self.assertIn("Traceback", (self.state / report["error_log"]).read_text())
        self.assertIn("private paths", msg)
        self.assertIn("/issues", msg)
        self.assertNotIn("[0:", msg)

    def test_agent_prompt(self):
        msg = self.cli(failure=ConnectionError("offline"))
        prompt = self.state / "fix-prompt.md"
        self.assertIn(f"Prompt for a coding agent: {messages.display(prompt)}", msg)
        self.assertEqual(json.loads((self.state / "report.json").read_text())["error_prompt"], prompt.name)
        text = prompt.read_text()
        for part in ("Demo.main", str(self.project), "offline", "result with spaces-2", "don't add sorry"):
            self.assertIn(part, text)
        # A typo is fixed before anything is copied, so its records move aside.
        moved = self.cli("--out", str(self.root / "typo"), target="Demo.mian").split("coding agent: ")[1].strip()
        self.assertIn("Demo.main?", Path(moved).expanduser().read_text())
        self.assertNotIn("coding agent", self.cli())  # the output folder is taken

    def test_agent_prompt_fits_the_error(self):
        args = argparse.Namespace(
            project=str(self.project), subdir=".", target=["Demo.main"], out=self.out, invocation=self.arguments
        )
        bug = messages.agent_prompt(messages.bug(ValueError("lost"), "starting"), args)
        self.assertIn("Don't post the bug report", bug)
        self.assertNotIn("bug report", messages.agent_prompt(messages.Message("network", "a", "b"), args))
        for code in messages.TASKS:
            self.assertIn(messages.TASKS[code], messages.agent_prompt(
                messages.Message(code, "a", "b", kind=code if code in ("input", "resource", "verification", "bug") else "input"), args))

    def test_progress(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err), patch.object(time, "monotonic", side_effect=[0, 1, 61]):
            progress = messages.Progress(False)
            progress("Copying the project")
            progress("Still working", heartbeat=True)
        self.assertIn("[1:01] Still working", err.getvalue())

    def test_size_summary(self):
        rows = [{"total": {"before": {"files": 109, "lines": 12531}, "after": {"files": 64, "lines": 8151}}}]
        self.assertIn("109 files → 64, 12,531 lines → 8,151", messages.size_summary(rows))

    def test_generated_name_continues(self):
        source = self.project / "Demo.lean"
        source.write_text("import Foo\nnamespace Demo\ntheorem main : True := by trivial\nend Demo\n")
        self.assertIn("Checking with Lean", self.cli(target="main", failure=ConnectionError("offline")))

    def test_unrecognized_value_error_is_bug(self):
        result = self.diagnose(ValueError("unexpected invariant"))
        self.assertEqual(result.kind, "bug")
        self.assertIn("unexpected invariant", result.detail)

    def test_bad_lakefile_before_build(self):
        (self.project / "lakefile.toml").write_text("name = ]")
        msg = self.cli()
        self.assertIn("lakefile.toml", msg)
        self.assertIn("line 1", msg)

    def test_unknown_run_is_preserved(self):
        self.state.mkdir()
        path = self.state / "record"
        path.write_text("retained")
        msg = self.cli()
        self.assertNotIn("--resume", msg)
        self.assertIn("result with spaces-2", msg)
        self.assertEqual(path.read_text(), "retained")

    def test_resume_preserves_report(self):
        self.cli(failure=ConnectionError("offline"))
        old = (self.state / "report.json").read_bytes()
        self.cli("--resume", failure=ConnectionError("retry"))
        self.assertEqual(next(self.state.glob("previous-*/report.json")).read_bytes(), old)

    def test_run_failure_log(self):
        import sys

        with self.assertRaises(CommandFailed) as stopped:
            Runner(self.root, 60).run(
                "build-modules", [sys.executable, "-c", "raise SystemExit('error: bad proof')"], self.root
            )
        message = self.diagnose(stopped.exception)
        self.assertTrue(message.log.is_file())
        self.assertIn("bad proof", message.detail)

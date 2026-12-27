"""Exercise the file boundary with temporary, fictitious samples."""
import contextlib
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from incident_cli import read_csv, read_jsonl, run
from input_files import open_input

ROOT = Path(__file__).resolve().parents[1]
LIMIT = 20 * 1024 * 1024
CSV = b"service,latency_ms\napi,100\n"


class InputFileTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.source = self.root / "PRIVATE_SAMPLE.csv"
        self.report = self.root / "report.json"
        self.report.write_bytes(b"previous report")

    def invoke(self, script):
        args = [sys.executable, str(ROOT / script), str(self.source)]
        if script == "incident_cli.py":
            args += ["--output", str(self.report)]
        return subprocess.run(args, capture_output=True, text=True, timeout=3)

    def assert_rejected(self, script, reason):
        result = self.invoke(script)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn(reason, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertNotIn(self.source.name, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(self.report.read_bytes(), b"previous report")

    def test_missing_input_does_not_disclose_file_name(self):
        for script in ("analyzer.py", "incident_cli.py"):
            with self.subTest(script=script):
                self.assert_rejected(script, "existing regular file")

    @unittest.skipUnless(hasattr(os, "mkfifo"), "FIFO unavailable")
    def test_named_pipe_is_rejected_without_waiting_for_a_writer(self):
        os.mkfifo(self.source)
        for script in ("analyzer.py", "incident_cli.py"):
            with self.subTest(script=script):
                self.assert_rejected(script, "existing regular file")

    def test_linked_input_is_rejected(self):
        target = self.root / "sample.csv"
        target.write_bytes(CSV)
        try:
            self.source.symlink_to(target)
        except (OSError, NotImplementedError):
            self.skipTest("symbolic links unavailable")
        for script in ("analyzer.py", "incident_cli.py"):
            with self.subTest(script=script):
                self.assert_rejected(script, "existing regular file")
        self.assertEqual(target.read_bytes(), CSV)

    def test_byte_limit_applies_to_both_clis(self):
        # One row and harmless blank lines keep this under the row limit.
        self.source.write_bytes(CSV + b"\n" * (LIMIT + 1 - len(CSV)))
        for script in ("analyzer.py", "incident_cli.py"):
            with self.subTest(script=script):
                self.assert_rejected(script, "20 MiB")
        self.assertEqual(self.source.stat().st_size, LIMIT + 1)

    def test_reader_helpers_enforce_byte_limit(self):
        for reader in (read_csv, read_jsonl):
            with self.subTest(reader=reader):
                self.source.write_bytes(CSV + b"\n" * (LIMIT + 1 - len(CSV)))
                with self.assertRaisesRegex(ValueError, "20 MiB"):
                    next(reader(self.source))

    def test_actual_bytes_are_bounded_even_when_size_metadata_is_stale(self):
        # Real regular file read; simulate metadata from before it grew.
        self.source.write_bytes(CSV + b"\n" * (LIMIT + 1 - len(CSV)))
        stale = list(self.source.stat())
        stale[6] = len(CSV)  # st_size
        with patch("input_files.os.fstat", return_value=os.stat_result(stale)):
            with self.assertRaisesRegex(ValueError, "20 MiB"):
                open_input(self.source)

    def test_detects_same_size_mutation_during_read(self):
        self.source.write_bytes(CSV)
        real_fstat = os.fstat
        calls = 0

        def changed(fd):
            nonlocal calls
            calls += 1
            if calls == 2:
                self.source.write_bytes(CSV.replace(b"100", b"900"))
                current = self.source.stat()
                os.utime(self.source, ns=(current.st_atime_ns,
                                         current.st_mtime_ns + 2_000_000_000))
            return real_fstat(fd)

        with patch("input_files.os.fstat", side_effect=changed):
            with self.assertRaisesRegex(ValueError, "input changed while reading"):
                open_input(self.source)

    def test_cli_preserves_report_if_path_changes_during_read(self):
        if os.name == "nt":
            self.skipTest("replacing an open file is platform dependent")
        self.source.write_bytes(CSV)
        replacement = self.root / "new.csv"
        replacement.write_bytes(CSV.replace(b"100", b"900"))
        real_fstat = os.fstat
        calls = 0

        def replaced(fd):
            nonlocal calls
            calls += 1
            if calls == 2:
                replacement.replace(self.source)
            return real_fstat(fd)

        stderr = io.StringIO()
        stdout = io.StringIO()
        with patch("input_files.os.fstat", side_effect=replaced):
            with contextlib.redirect_stderr(stderr), contextlib.redirect_stdout(stdout):
                with self.assertRaises(SystemExit) as caught:
                    run([str(self.source), "--output", str(self.report)])
        self.assertEqual(caught.exception.code, 2)
        self.assertIn("input changed while reading", stderr.getvalue())
        self.assertNotIn(self.source.name, stderr.getvalue())
        self.assertEqual(stdout.getvalue(), "")
        self.assertEqual(self.report.read_bytes(), b"previous report")
        self.assertEqual(self.source.read_bytes(), CSV.replace(b"100", b"900"))

    def test_reader_csv_accepts_exact_byte_limit(self):
        self.source.write_bytes(CSV + b"\n" * (LIMIT - len(CSV)))
        self.assertEqual(list(read_csv(self.source)), [{"service": "api", "latency_ms": "100"}])

    def test_malformed_utf8_is_rejected_without_replacing_report(self):
        self.source.write_bytes(CSV + b"\xff")
        for script in ("analyzer.py", "incident_cli.py"):
            with self.subTest(script=script):
                self.assert_rejected(script, "UTF-8")


if __name__ == "__main__":
    unittest.main()

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from incident_engine import AnalysisConfig, analyze_incidents

ROOT = Path(__file__).resolve().parents[1]


class NumericUnicodeTests(unittest.TestCase):
    def test_large_finite_medians_and_scores(self):
        rows = [{"service": "sample", "latency_ms": 1e308} for _ in range(2)]
        result = analyze_incidents(rows)
        self.assertEqual(result.services["sample"]["median_ms"], 1e308)
        json.dumps(result.as_dict(), allow_nan=False)
        rows = [{"service": "sample", "latency_ms": v} for v in (0, 1e-10, 1e308)]
        with self.assertRaises(ValueError):
            analyze_incidents(rows, AnalysisConfig(min_samples=2, method="zscore"))

    def test_invalid_text_without_content_leak(self):
        for key in ("service", "request_id"):
            for value in ("fake\u009b", "fake\ud800"):
                row = {"service": "sample", "latency_ms": 1, key: value}
                report = analyze_incidents([row])
                self.assertEqual(report.accepted, 0)
                self.assertEqual(report.rejected[0].reason, "invalid_" + key)

    def test_cli_preserves_previous_report_on_nonfinite_score(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            source, output = root / "input.jsonl", root / "output.json"
            data = "\n".join(json.dumps({"service": "sample", "latency_ms": v}) for v in (0, 1e-10, 1e308))
            source.write_text(data)
            output.write_bytes(b"previous")
            result = subprocess.run([sys.executable, str(ROOT / "incident_cli.py"), str(source), "--input-format", "jsonl", "--min-samples", "2", "--method", "zscore", "--output", str(output)], capture_output=True, timeout=5)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(output.read_bytes(), b"previous")
            self.assertEqual(source.read_text(), data)

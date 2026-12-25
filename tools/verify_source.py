"""Verify independent source extraction using the public commands."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from package_source import FILES, build

with TemporaryDirectory() as directory:
    root = Path(directory)
    a, b = root / "a.zip", root / "b.zip"
    build(a)
    build(b)
    data = a.read_bytes()
    assert data == b.read_bytes()
    source = root / "source"
    with ZipFile(a) as archive:
        assert archive.testzip() is None
        assert archive.namelist() == sorted(FILES)
        archive.extractall(source)
    subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"], cwd=source, check=True)
    fixture = source / "examples/latencies.csv"
    original = fixture.read_bytes()
    run = subprocess.run([sys.executable, "incident_cli.py", str(fixture), "--fail-on", "critical"], cwd=source, capture_output=True)
    assert run.returncode == 3 and json.loads(run.stdout)["severity_counts"]["critical"] == 1
    subprocess.run([sys.executable, "analyzer.py", str(fixture)], cwd=source, check=True)
    assert fixture.read_bytes() == original
    print(f"Source ZIP: {len(data)} bytes SHA-256 {hashlib.sha256(data).hexdigest()}")

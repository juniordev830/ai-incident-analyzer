"""Build the explicit source bundle, without runtime or personal logs."""
import argparse
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
FILES = (
    '.github/workflows/architecture-map.yml',
    '.github/workflows/ci.yml',
    'CHANGELOG.md',
    'README.md',
    'VERSION',
    'analyzer.py',
    'docs/ENGENHARIA_REVERSA.md',
    'docs/GUIA_DE_VALIDACAO.md',
    'docs/specs/001-invalid-utc-timestamp.md',
    'docs/specs/contagem-de-linhas-filtradas.md',
    'examples/latencies.csv',
    'incident_cli.py',
    'incident_engine.py',
    'input_files.py',
    'tests/test_analyzer.py',
    'tests/test_architecture_map.py',
    'tests/test_incident_cli.py',
    'tests/test_incident_engine.py',
    'tests/test_input_files.py',
    'tests/test_jsonl_line_limit.py',
    'tests/test_jsonl_recursion.py',
    'tests/test_numeric_unicode.py',
    'tests/test_strict_jsonl.py',
    'tests/test_threshold_cli.py',
    'tools/benchmark.py',
    'tools/package_source.py',
    'tools/update_architecture.py',
    'tools/verify_source.py',
)

def build(output):
    assets = []
    for name in FILES:
        path = ROOT / name
        if not path.is_file() or path.resolve() != path:
            raise ValueError(f"expected regular file: {name}")
        assets.append((name, path.read_bytes()))
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "x", compression=ZIP_STORED) as archive:
        for name, data in assets:
            info = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist/ai-incident-analyzer-0.1.0-source.zip")
    build(parser.parse_args().output)

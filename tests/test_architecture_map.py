from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import subprocess
import sys
import unittest

from tools.update_architecture import END, START, update


ROOT = Path(__file__).resolve().parents[1]


class ArchitectureMapTest(unittest.TestCase):
    def test_only_marked_region_changes(self):
        readme = "intro\n" + START + "stale\n" + END + "footer\n"
        sources = {"incident_cli": "import os\nfrom incident_engine import x",
                   "incident_engine": "import os"}
        expected = "intro\n" + START + '    B -->|"importa"| C\n' + END + "footer\n"
        self.assertEqual(update(readme, sources), expected)
        self.assertEqual(update(expected, sources), expected)
        with self.assertRaises(ValueError):
            update(END + START, sources)

    def test_cli_refreshes_added_and_removed_dependency(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "tools").mkdir()
            script = root / "tools/update_architecture.py"
            shutil.copyfile(ROOT / "tools/update_architecture.py", script)
            p = root / "README.md"
            p.write_text("heading\n" + START + END + "footer\n")
            (root / "incident_cli.py").write_text("import incident_engine\n")
            engine = root / "incident_engine.py"
            engine.write_text("")
            def cli(*args):
                return subprocess.run([sys.executable, script, *args], capture_output=True)
            before = p.read_bytes()
            self.assertEqual(cli("--check").returncode, 1)
            self.assertEqual(p.read_bytes(), before)
            self.assertEqual(cli().returncode, 0)
            baseline = p.read_bytes()
            self.assertIn(b'B -->|"importa"| C', baseline)
            (root / "helper.py").write_text("")
            engine.write_text("import helper\n")
            self.assertEqual(cli("--check").returncode, 1)
            self.assertEqual(cli().returncode, 0)
            self.assertIn(b"helper.py", p.read_bytes())
            self.assertEqual(cli("--check").returncode, 0)
            engine.write_text("")
            self.assertEqual(cli().returncode, 0)
            self.assertEqual(p.read_bytes(), baseline)

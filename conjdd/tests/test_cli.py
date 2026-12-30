"""Installed CLI contract: predicate preservation and output on failures."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class CliTests(unittest.TestCase):
    def run_cli(self, directory, predicate, *options):
        script = directory / 'predicate.py'
        script.write_text(predicate)
        output = directory / 'result.json'
        result = subprocess.run([
            sys.executable, '-m', 'conjdd.cli', str(ROOT / 'examples/input.json'),
            '--output', str(output), *options, '--test', sys.executable,
            str(script), '{input}'], capture_output=True, text=True)
        return result, output

    def test_reduces_and_preserves_predicate(self):
        with tempfile.TemporaryDirectory() as tmp:
            result, output = self.run_cli(Path(tmp), (ROOT / 'examples/interesting.py').read_text())
            self.assertEqual(result.returncode, 0, result.stderr)
            tree = json.loads(output.read_text())
            self.assertIn('BUG', json.dumps(tree))
            self.assertLess(output.stat().st_size, (ROOT / 'examples/input.json').stat().st_size)
            self.assertGreater(json.loads(result.stderr)['oracle_calls'], 0)

    def test_test_failure_is_not_an_uninteresting_result(self):
        with tempfile.TemporaryDirectory() as tmp:
            result, output = self.run_cli(Path(tmp), 'raise SystemExit(3)')
            self.assertEqual(result.returncode, 2)
            self.assertFalse(output.exists())

    def test_budget_failure_writes_no_result(self):
        with tempfile.TemporaryDirectory() as tmp:
            result, output = self.run_cli(Path(tmp), 'raise SystemExit(0)', '--max-calls', '1')
            self.assertEqual(result.returncode, 2)
            self.assertFalse(output.exists())

    def test_rejects_non_render_stable_predicate(self):
        with tempfile.TemporaryDirectory() as tmp:
            result, output = self.run_cli(Path(tmp),
                'import sys\nfrom pathlib import Path\nraise SystemExit(0 if ": " in Path(sys.argv[1]).read_text() else 1)')
            self.assertEqual(result.returncode, 2)
            self.assertIn('does not survive rendering', result.stderr)
            self.assertFalse(output.exists())

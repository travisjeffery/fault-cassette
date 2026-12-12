"""Check both the process status and the measurement made by the oracle."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class CliRegression(unittest.TestCase):
    def verdict(self, status, output, *args):
        result = subprocess.run([sys.executable, "-m", "fault_cassette", *args],
                                capture_output=True, text=True, timeout=10)
        self.assertEqual((result.returncode, result.stdout, result.stderr),
                         (status, output, ""))

    def test_seed_reduce_replay(self):
        passed = "pass expected: 1 actual: 1\n"
        mismatch = "failure expected: 1 actual: 2\n"
        self.verdict(0, passed, "healthy", "--seed", "1")
        with tempfile.TemporaryDirectory() as folder:
            case = Path(folder) / "case.json"
            self.verdict(1, "deletion trials: 16\n" + mismatch,
                         "broken", "--seed", "1", "--reduce-to", case)
            self.assertEqual(json.loads(case.read_bytes()),
                             {"schema": 1, "steps": ["retry", "accept"]})
            self.verdict(1, mismatch, "broken", "--replay", case)
            self.verdict(0, passed, "fixed", "--replay", case)

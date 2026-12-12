"""Run from the checkout root with the path of the built native executable."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from fault_cassette import example
from fault_cassette.core import generate, reduce_failure, run

PYTHON = [sys.executable, "-m", "fault_cassette"]
GO = []


class Parity(unittest.TestCase):
    def check(self, cmd, args, code, lines=None):
        result = subprocess.run(cmd + args, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, code, (args, result))
        if lines is not None:
            self.assertEqual((result.stdout.splitlines(), result.stderr), (lines, ""))
        else:
            self.assertEqual(result.stdout, "")
            self.assertTrue(result.stderr)

    def test_seeds(self):
        gold = json.loads(Path("testdata/seeds.json").read_text())
        self.assertEqual(set(gold), {"0", "1", "4294967295"})
        for seed, text in gold.items():
            steps = generate(int(seed))
            self.assertEqual("".join(s[0] for s in steps), text)
            for fixture in ("healthy", "broken", "fixed"):
                mismatch = fixture == "broken" and seed == "1"
                for cmd in (PYTHON, GO):
                    self.check(cmd, [fixture, "--seed", seed], int(mismatch),
                               ["failure expected: 1 actual: 3" if mismatch
                                else "pass expected: 1 actual: 1"])
        evaluate = lambda s: run(s, example.broken, example.oracle)
        s = generate(1)
        for budget, expected, attempts in [(0,s,0),(1,s[1:],1),(64,("retry","accept"),16)]:
            self.assertEqual(reduce_failure(s, evaluate, budget), (expected, attempts))
        for budget in (-1,65):
            with self.assertRaises(ValueError):
                reduce_failure(s, evaluate, budget)

    def test_exchange(self):
        with tempfile.TemporaryDirectory() as tmp:
            for i, (writer, reader) in enumerate(((PYTHON, GO), (GO, PYTHON))):
                case = Path(tmp) / str(i)
                args = ["broken", "--seed", "1", "--reduce-to", case]
                mismatch = "failure expected: 1 actual: 2"
                self.check(writer, args, 1, ["deletion trials: 16", mismatch])
                original = case.read_bytes()
                self.assertEqual(json.loads(original), {"schema":1,"steps":["retry","accept"]})
                self.check(writer, args, 2)
                self.assertEqual(original, case.read_bytes())
                self.check(reader, ["broken", "--replay", case], 1, [mismatch])
                for fixture in ("fixed","healthy"):
                    self.check(reader, [fixture,"--replay",case], 0, ["pass expected: 1 actual: 1"])

    @unittest.skipUnless(sys.platform.startswith("linux"), "Linux output devices")
    def test_output_errors(self):
        for cmd in (PYTHON, GO):
            for fixture in ("healthy", "broken"):
                read_fd, write_fd = os.pipe()
                os.close(read_fd)
                with os.fdopen(write_fd, "wb") as pipe, open("/dev/full", "wb") as full:
                    for sink in (pipe, full):
                        with self.subTest(cmd=cmd, fixture=fixture, sink=sink.name):
                            result = subprocess.run(cmd + [fixture, "--seed", "1"],
                                                    stdout=sink, stderr=subprocess.PIPE,
                                                    text=True, timeout=10)
                            self.assertEqual(result.returncode, 2, result.stderr)
                            self.assertTrue(result.stderr.startswith("harness error:"), result.stderr)
                            self.assertNotIn("Exception ignored", result.stderr)

    def test_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            case = Path(tmp) / "case"
            for cmd in (PYTHON, GO):
                for seed in ("-1","4294967296","abc"):
                    self.check(cmd, ["healthy","--seed",seed], 2)
                self.check(cmd, ["broken","--replay",Path(tmp)/"missing"], 2)
                self.check(cmd, ["healthy","--reduce-to",Path(tmp)/"unused"], 2)
                for blob in ('{}', '{"schema":1,"steps":[]} trailing', '{',
                             '{"schema":true,"steps":[]}', '{"schema":2,"steps":[]}',
                             '{"schema":1,"steps":null}', '{"schema":1,"steps":[42]}',
                             '{"schema":1,"steps":["unknown"]}', '{"schema":1,"steps":[],"x":0}',
                             json.dumps({"schema":1,"steps":["skip"]*65}), ' '*4097):
                    case.write_text(blob)
                    self.check(cmd, ["broken","--replay",case], 2)
                for n in (0,64):
                    case.write_text(json.dumps({"schema":1,"steps":["retry"]*n}))
                    self.check(cmd, ["broken","--replay",case], 3,
                               [f"inconclusive expected: None actual: {n}"])


if __name__ == "__main__":
    GO.append(str(Path(sys.argv.pop(1)).resolve()))
    unittest.main()

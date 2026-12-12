import unittest
from fault_cassette import example
from fault_cassette.core import generate, reduce_failure, run


class RunnerTests(unittest.TestCase):
    def test_seed_contract(self):
        self.assertEqual(generate(1, 3), ("retry", "retry", "skip"))
        for seed in (-1, 2**32, True):
            with self.assertRaises(ValueError):
                generate(seed)

    def test_known_regression(self):
        s = ("retry", "accept")
        self.assertEqual(run(s, example.broken, example.oracle).actual, 2)
        self.assertEqual(run(s, example.broken, example.oracle).status, "failure")
        self.assertEqual(run(s, example.fixed, example.oracle).status, "pass")

    def test_reduction_budget(self):
        evaluate = lambda s: run(s, example.broken, example.oracle)
        steps = generate(1)
        self.assertEqual(reduce_failure(steps, evaluate, 0), (steps, 0))
        reduced, attempts = reduce_failure(steps, evaluate)
        self.assertEqual(reduced, ("retry", "accept"))
        self.assertLessEqual(attempts, len(steps))

    def test_no_commit(self):
        self.assertEqual(run((), example.fixed, example.oracle).status, "inconclusive")

"""Finite dependency schedules and a bounded, order-preserving reducer."""
from dataclasses import dataclass

LIMIT = 64
TOKENS = ("retry", "accept", "skip")


def generate(seed, length=16):
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError("seed outside uint32")
    if type(length) is not int or not 0 <= length <= LIMIT:
        raise ValueError("invalid schedule length")
    steps = []
    for _ in range(length):
        seed = (1664525 * seed + 1013904223) % 2**32
        steps.append(TOKENS[seed % 3])
    return tuple(steps)


@dataclass(frozen=True)
class Result:
    status: str
    expected: int | None
    actual: int


def run(steps, workload, oracle):
    if not isinstance(steps, tuple) or len(steps) > LIMIT or any(x not in TOKENS for x in steps):
        raise ValueError("invalid schedule")
    expected = oracle(steps)
    actual = workload(steps)
    status = "inconclusive" if expected is None else "pass" if expected == actual else "failure"
    return Result(status, expected, actual)


def reduce_failure(steps, evaluate, budget=64):
    if type(budget) is not int or not 0 <= budget <= LIMIT:
        raise ValueError("invalid reduction budget")
    if evaluate(steps).status != "failure":
        raise ValueError("a failing schedule is required")
    i = attempts = 0
    while i < len(steps) and attempts < budget:
        trial = steps[:i] + steps[i+1:]
        attempts += 1
        if evaluate(trial).status == "failure":
            steps = trial
        else:
            i += 1
    return steps, attempts

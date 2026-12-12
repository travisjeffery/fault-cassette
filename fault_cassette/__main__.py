import argparse
import json
import os
import sys
from pathlib import Path

from . import example
from .core import generate, reduce_failure, run


def replay(path):
    with path.open("rb") as f:
        data = f.read(4097)
    if len(data) > 4096:
        raise ValueError("oversized replay")
    obj = json.loads(data)
    if (not isinstance(obj, dict) or set(obj) != {"schema", "steps"} or
        type(obj["schema"]) is not int or obj["schema"] != 1 or
        not isinstance(obj["steps"], list)):
        raise ValueError("invalid replay")
    return tuple(obj["steps"])


def report(*fields):
    try:
        print(*fields, flush=True)
    except OSError:
        # Prevent a second flush at interpreter shutdown from replacing exit 2.
        with open(os.devnull, "wb") as sink:
            os.dup2(sink.fileno(), sys.stdout.fileno())
        raise


def main():
    p = argparse.ArgumentParser()
    p.add_argument("fixture", choices=["healthy", "broken", "fixed"])
    src = p.add_mutually_exclusive_group()
    src.add_argument("--seed", type=int, default=1)
    src.add_argument("--replay", type=Path)
    p.add_argument("--reduce-to", type=Path)
    args = p.parse_args()
    try:
        steps = replay(args.replay) if args.replay else generate(args.seed)
        def evaluate(s):
            return run(s, getattr(example, args.fixture), example.oracle)
        r = evaluate(steps)
        if args.reduce_to:
            steps, attempts = reduce_failure(steps, evaluate)
            with args.reduce_to.open("x", encoding="utf-8") as f:
                f.write(json.dumps({"schema": 1, "steps": steps}) + "\n")
            report("deletion trials:", attempts)
            r = evaluate(steps)
        report(r.status, "expected:", r.expected, "actual:", r.actual)
        return {"pass": 0, "failure": 1, "inconclusive": 3}[r.status]
    except (ValueError, OSError, RecursionError) as exc:
        p.exit(2, f"harness error: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())

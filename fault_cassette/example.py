"""One synthetic operation. A retry is not a committed write."""


def oracle(steps):
    return 1 if "accept" in steps else None


def healthy(steps):
    for outcome in steps:
        if outcome == "accept":
            return 1
    return 0


def broken(steps):
    writes = 0
    for outcome in steps:
        if outcome == "retry":
            writes += 1  # Deliberate bug: counts an uncommitted attempt.
        elif outcome == "accept":
            return writes + 1
    return writes


def fixed(steps):
    return healthy(steps)

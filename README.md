# Fault Cassette

A seeded reliability testing runner.

Does retrying a write count it twice? This local example checks a synthetic
write against a separate oracle: the first acceptance commits exactly once,
regardless of earlier retries. No acceptance means insufficient evidence.
The broken implementation increments on retry; the fixed one delegates to
the healthy implementation. No network, services or installation required.

From the checkout root, using CPython 3.14 on Linux:

```sh
python3 -m unittest -v
python3 -m fault_cassette healthy --seed 1
python3 -m fault_cassette broken --seed 1 --reduce-to case.json  # expected exit 1
python3 -m fault_cassette broken --replay case.json               # expected exit 1
python3 -m fault_cassette fixed --replay case.json                # expected exit 0
```

Exit 0 = pass, 1 = product failure, 2 = usage/input/file error, 3 =
inconclusive. Use a new output filename. Treat replay inputs as trusted local
regular files. Schema 1 stores an ordered list of at most 64 steps in a JSON
object, e.g. `{"schema":1,"steps":["retry","accept"]}`; max input 4096 bytes.

In `fault_cassette/core.py`, generate maps an unsigned 32-bit seed to 16 steps by
default. Each step advances the state modulo 2^32 by multiplying by 1664525
and adding 1013904223, then indexes (retry, accept, skip) modulo 3.
Run takes a tuple, a workload returning a count and a separate oracle returning
a count or None. Both callbacks must be deterministic, reset state on every
call, and avoid time, threads and external inputs. Exceptions in custom
callbacks are not product failures. Replay uses stored steps, not regeneration.

Reduction tries single deletions left to right, preserving order and the
failure status. It performs one initial check and up to 64 deletion trials.
It does not prove global minimality, preserve a specific observed count or
shrink parameters. This toy checks one invariant, not production reliability.

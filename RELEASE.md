# Fault Cassette v0.1.0

Initial source release of a standard-library Python runner for deterministic,
in-process reliability examples. Generate a schedule, evaluate a synthetic
write against a separate oracle, and reduce a failing schedule to a JSON
cassette. The bundled retry example replays as two writes instead of one on
the broken fixture and one write on the fixed fixture.

See the README for the CPython 3.14 Linux quickstart and limits. No package
installation, network target or service is needed. MIT licensed.

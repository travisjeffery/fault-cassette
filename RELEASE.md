# Fault Cassette v0.1.0

Initial source release of standard-library Go and Python runners for deterministic,
in-process reliability examples. Generate a schedule, evaluate a synthetic
write against a separate oracle, and reduce a failing schedule to a JSON
cassette. The bundled retry example replays as two writes instead of one on
the broken fixture and one write on the fixed fixture.

Cassettes written by either runner replay in the other. The native Go CLI needs no Python.
See the README for Go 1.26 and CPython 3.14 Linux quickstarts and limits. No package
installation, network target or service is needed. MIT licensed.

# Reproducing

The commands are in the section "Reproducing" of [README.md](../README.md#reproducing).

## In a container

Vampire has no package in most distributions, so the artefact ships a
Dockerfile that pins both provers: the Vampire 5.0.1 release binary,
checked against its hash, and Debian bookworm's Z3 4.8.12.

The platform is named because the pinned Vampire is an x86-64 binary.

This prints the prover versions the image holds, recorded in
`/benchmark/ENVIRONMENT`, and runs `full-run.sh`, so the container
checks exactly what a local run checks and exits with its status.

## On your own machine

A successful run prints `=== done` last and exits with status 0. A
check that fails prints a line that starts with `FAILED`, and the run
exits with status 1.

Exit status 0 means that every check in `full-run.sh` passed. The Lean build
and `tests/test_witness.py` are not part of that run.

Stage 9b compares the numbers of the run with the committed
`suite-numbers.tex` and `NUMBERS.md`. It prints `numbers: unchanged`, or a
line that starts with `FAILED` for each file that changed. With `TIMINGS=1`
it leaves out the numbers of the timing runs, because new times always differ.

The run reads the committed timing runs. `TIMINGS=1 bash full-run.sh`
measures them again.

Needs the variables `VAMPIRE` and `Z3` set to the two provers' binaries, which
are never found through PATH, and `uv` for the Python. The suite was run with
Vampire 5.0.1 (commit 1b13eafde) and Z3 4.8.12; `full-run.sh` prints the
versions it finds, and
`results/timings-runN.csv` records them with the machine the times come from.

Every subset of a resource is rebuilt from the vendored files except two.
The GeoNames subset, `problems/resources/geonames.ttl`, is hand-trimmed
and committed: the GeoNames dump it was cut from is not vendored. The
BCP 47 subset, `problems/resources/bcp47.ttl`, is committed and checked:
`gen_bcp47.py` reads every member against the vendored IANA registry in
`vocabularies/bcp47-20260826` and stops if one fails the scope condition.

Every vendored file is kept byte for byte as its source publishes it.
`vocabularies/MANIFEST` records each one's source URL, upstream commit or
retrieval date, and sha256; stage 0b of `full-run.sh` checks every sha256
and stops the run on any difference, and `.gitattributes` keeps git from
normalising the files.

[BUILDING-PROVERS.md](BUILDING-PROVERS.md) says how to build the pinned provers on macOS.

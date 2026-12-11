# odrl-grounded-benchmark

Test cases with one or two ODRL policies over resources. A test case with
two policies has the verdict that the formal semantics predicts, or is
rejected when a value names no concept. A Compatible or Incompatible
verdict comes with a proof. A test case with one policy tests
well-sortedness.

This is not a workload for policy engines. No engine competes on it.
It exists to test whether the formal semantics can be applied to
resources as their publishers write them, and whether the implementation
produces the verdicts the definitions prescribe.

---

## Check the numbers of the paper

[NUMBERS.md](NUMBERS.md) lists each number with its value, its macro and the
files it is computed from. The paper prints a subset of these numbers. The
tables of the paper are the table macros of `suite-numbers.tex` and are not
repeated in `NUMBERS.md`.

The two docker commands below compute the numbers again. The end of the run
prints `numbers: unchanged`, or a line that starts with `FAILED`. The times,
the machine and the prover versions come from the committed timing runs. To
measure the times again, set `TIMINGS=1`.

---

## Where the evidence is

The commands below need the setup of [Reproducing](#reproducing). Those that
name a file in `results/` write it again.

| Claim | File | Command |
|---|---|---|
| The test cases and their expected results | `cases/*.ttl`; to read them, `cases/catalogue.html` | `uv run generators/validate_cases.py` checks the shape of every file |
| The verdicts | `problems/verdict/`, where each `.p` file states its expected status | `TIMEOUT=300 bash run_verdict.sh` runs Vampire and compares |
| Vampire and Z3 agree | `results/two-provers.json` | `uv run generators/run_certify.py --timeout 300 --json results/two-provers.json`, which also rewrites `certificates/` |
| The proof checker | `results/proof-check.json` | `uv run generators/check_certificates.py --limit 300 --json results/proof-check.json` |
| The end-to-end test | `results/end-to-end.json` | `uv run tests/test_end_to_end.py --json results/end-to-end.json` |
| The closed-world run | `results/closed-world.csv` | `uv run generators/closed_world.py` |
| The timing runs | `results/timings-run*.csv` | `uv run generators/time_queries.py --repeat 10`, with nothing else running |
| The Lean proofs | `lean-semantics/`, with a table from the paper to Lean in `lean-semantics/README.md` | `cd lean-semantics && lake build` |

---

## Reproducing

In a container:

```bash
docker build --platform linux/amd64 -t odrl-benchmark .
docker run --rm --platform linux/amd64 odrl-benchmark
```

On your own machine:

```bash
export VAMPIRE=/path/to/vampire Z3=/path/to/z3
bash full-run.sh
```

---

## More

- [docs/REPRODUCING.md](docs/REPRODUCING.md): what a run checks, what it prints, and what it needs.
- [docs/TEST-CASES.md](docs/TEST-CASES.md): the test cases, their files, and how a verdict follows from the checks.
- [docs/LAYOUT.md](docs/LAYOUT.md): every folder of the repository.
- [lean-semantics/README.md](lean-semantics/README.md): the Lean proofs, and a table from the paper to Lean.
- [docs/LICENCES.md](docs/LICENCES.md): code and generated artefacts are under CC BY 4.0, and the vendored resources keep their own terms.
- [GLOSSARY.md](GLOSSARY.md): each term, and its name in the code.
- [docs/REPORTS.md](docs/REPORTS.md): the verdict reports and the proofs.
- [docs/OBSERVATIONS.md](docs/OBSERVATIONS.md): what the test cases show about ODRL 2.2.
- [docs/REFERENCES.md](docs/REFERENCES.md): the reference list.
- [docs/BUILDING-PROVERS.md](docs/BUILDING-PROVERS.md): how to build the pinned provers on macOS.

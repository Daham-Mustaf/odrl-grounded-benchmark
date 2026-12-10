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

## Where the evidence is

The numbers of the paper are in `suite-numbers.tex`, written by
`generators/table_data.py --suite-numbers`. The commands below need the
setup of [Reproducing](#reproducing). Those that name a file in `results/`
write it again.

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

[docs/REPORTS.md](docs/REPORTS.md) describes the verdict reports and the proofs.
[docs/FINDINGS.md](docs/FINDINGS.md) says what the benchmark found.

---

## Reproducing

### In a container

Vampire has no package in most distributions, so the artefact ships a
Dockerfile that pins both provers: the Vampire 5.0.1 release binary,
checked against its hash, and Debian bookworm's Z3 4.8.12.

```bash
docker build --platform linux/amd64 -t odrl-benchmark .
docker run --rm --platform linux/amd64 odrl-benchmark
```

The platform is named because the pinned Vampire is an x86-64 binary.

This prints the prover versions the image holds, recorded in
`/benchmark/ENVIRONMENT`, and runs `full-run.sh`, so the container
checks exactly what a local run checks and exits with its status.

### On your own machine

```bash
export VAMPIRE=/path/to/vampire Z3=/path/to/z3
bash full-run.sh
```

A successful run prints `=== done` last and exits with status 0. A
check that fails prints a line that starts with `FAILED`, and the run
exits with status 1. Five stages do not set the exit status, so read
their output as well:

- Stage 2 prints `ok` for every generator.
- Stage 4b prints `0 errors`.
- Stage 6 prints `fail 0`.
- Stage 6b prints `the two encodings agree on every problem.`
- Stage 7 prints no line with `STATUS DISAGREEMENT` or
  `STATUS INCONCLUSIVE`.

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

[docs/BUILDING-PROVERS.md](docs/BUILDING-PROVERS.md) says how to build the pinned provers on macOS.

---

## The files for one test case

Take KGC310. Six files, in three directories.

```
cases/KGC310.ttl                 the two policies, and the verdict
                                 the semantics predicts for them

problems/verdict/KGC310-1.p      check (iii), TPTP
problems/verdict/KGC310-1.smt2   check (iii), SMT-LIB
problems/verdict/KGC310-2.p      check (ii), TPTP
problems/verdict/KGC310-2.smt2   check (ii), SMT-LIB

certificates/KGC310-2.tstp       Vampire's proof
certificates/KGC310-2.core       the formulas Z3's proof uses
```

The suffix `-1` marks the file for check (iii): some model satisfies W.
The suffix `-2` marks the file for check (ii): some model does not
satisfy W. The formula W states that some use satisfies the constraints
of both policies. Check (i), whether the statements and the declarations
are consistent, has no file of its own: they are consistent exactly when
check (ii) or check (iii) has a model.

Only a check that has no model has a proof, and the suffix says which
check it is. KGC310's proof is for check (ii), so no model fails W and
the verdict is Compatible. A test case with the verdict Unknown has no
proof, because both checks have a model.

The test case file references its proof, so a reader can follow one
link from the verdict to the evidence.

[docs/TEST-CASES.md](docs/TEST-CASES.md) says how the verdict follows from the checks.

---

## The test cases

```
KGC100-112   well-sortedness: nine constraints, six rejected by
             the well-sortedness check
KGC123       well-sortedness: an xone that combines an isAllOf
             constraint, rejected by the well-sortedness check
KGC301-302   the running example: a variant of the purpose row, and the
             spatial row
KGC303-304   spatial: exactly one of two alternatives, over GeoNames
KGC308-309   spatial: one country within another, over GeoNames
KGC310-319   purpose, over DPV purposes, in a mobility data space
KGC320-323   fileFormat, over the EU file type table
KGC331-337   spatial, over DPV Locations
KGC340-343   consent status, over the DPV consent module
KGC348-349   consent status, under declared distinctness
KGC360-366   technical and organisational measures
KGC370-379   language, over a subset of BCP 47
KGC380-392   spatial: composition, subdivisions, exclusion
KGC393-397   purpose: the set operators
KGC398       language: isAnyOf against isAllOf
KGC399       purpose: or against a purpose under neither branch
KGC403-404   purpose: the declared twin of KGC316, and a category against a
             category
```

Start with KGC310, KGC313 and KGC314: one published statement, then the
same operand where the resource states nothing that decides the pair,
then the same pair once the participants declare the concepts distinct.

The paper's running example is KGC310 (purpose), KGC302 (spatial), KGC371
(language), and KGC370 (language with the declaration).
KGC301 is a variant of the purpose row.

[docs/TEST-CASES.md](docs/TEST-CASES.md) says how the test cases are assigned to the paper's choke points.

---

## Lean proofs

The folder `lean-semantics/` holds a Lean 4 development of the semantics. The
toolchain is `leanprover/lean4:v4.34.1`, pinned in `lean-semantics/lean-toolchain`.
It uses core Lean only, without Mathlib. With elan installed, build from that
folder:

    cd lean-semantics
    lake build

Then check the axioms:

    lake build OdrlGrounded.Audit 2>&1 | grep -E "axioms|error|sorry"

Each audited theorem should show only `propext`, `Classical.choice` and
`Quot.sound`, or fewer. There is no `sorry`, no `admit` and no axiom of the
project's own.

What is proved: the results of the paper on the verdict. These are Verdict by
left operand, Adding statements, Soundness, Formula and valuations, and the
verdict rule of Three checks, including the Unknown case and consistency.

What is not mechanised: the termination of the three checks, the encoding of
the checks into TPTP and SMT-LIB, and the reading of policies and resources into
constraint sets and statements. The benchmark and `lean-semantics/crosscheck/`
check these outside Lean.

The theorems hold for any set of statements, and the paper's binding is a
special case (see the header of `lean-semantics/OdrlGrounded/Model.lean`).
`lean-semantics/README.md` maps each definition and result of the paper to its
Lean name.

---

## Layout

```
vocabularies/     the published files of the resources, vendored at a stated
                  version; the DPV-ODRL mapping is there too, at a fixed commit,
                  because the usage-note remark in a test case's profile note is
                  checked against it
generators/       builders (published files to subsets of the resources) and
                  generators (test case data to test cases and checks)
problems/
  resources/      one subset per resource, plus its bindings
  background/     the declarations of the participants, as Turtle
  axioms/         the statements of the resources, the declarations and the
                  requirement that the order is a partial order, as TPTP
  verdict/        checks (iii) and (ii) of each test case, .p and .smt2
cases/            one file per test case: the policies and the expected report
certificates/     the proofs, and the formulas they use
results/          what the runs wrote: the times, the proof checker's report,
                  the two provers' counts, the end-to-end test, the closed world
lean-semantics/   the Lean proofs, and brute-force checks of the same claims
tests/            the end-to-end test, and tests of the formula W
tools/            the patch that lets Z3 build on macOS
tptp/             the checks and the statements as an export for the TPTP library
docs/             the longer notes this file links to
vocab/            the binding vocabulary and the report vocabulary of the
                  benchmark, and the concept types of the subsets
probes/           statements each binding must and must not entail
design/           modules written against the definitions and not yet
                  wired into the pipeline
GLOSSARY.md       one definition per term, with its name in the code
UPSTREAM-ISSUES.md  the issues filed upstream, and what the benchmark does about each
suite-numbers.tex the figures and the tables the paper includes,
                  written by generators/table_data.py --suite-numbers
```

The names `problems/`, `certificates/`, `problems/background/` and
`vocabularies/`, the field `background_theory`, and the suffixes `-1` and
`-2` are older names that the generators still use.

[GLOSSARY.md](GLOSSARY.md) defines each term and gives its name in the code.

---

## Licence

The code and the artefacts generated solely from this project's own
source material are released under **CC BY 4.0**.

The vendored resources are not ours and retain their own terms.

**Data Privacy Vocabulary 2.3 and its extensions.** The vendored files
carry licence information in their metadata and source distribution.
`vocabularies/` holds the DPV files unchanged, and the subsets of DPV in
`problems/resources/` are derived from them.
Until permission or other clearance from the DPV Community Group is
recorded, treat the DPV-derived subsets as review artefacts rather than
cleared redistributable material.

**EU file type authority table**, Publications Office of the European
Union. Reuse is subject to the terms the Publications Office states for
the dataset. Retain the required source acknowledgement.

**IANA Language Subtag Registry.** IANA and IETF state that the
protocol registries may be freely used and that applicable rights held
by IANA or IETF are subject to the CC0 1.0 dedication. That statement
does not eliminate possible third-party rights. See
https://www.iana.org/help/licensing-terms

**GeoNames.** The GeoNames dump is not vendored, so `vocabularies/MANIFEST`
has no entry for it, and the header of `problems/resources/geonames.ttl`
records no licence. The header of `tptp/Axioms/KGC000+5.ax`, the export of
that subset, records: "Licence of the source: CC BY 4.0, credit GeoNames,
https://www.geonames.org".

**IPTC Media Topic.** `vocabularies/IPTC/Media/medtop.ttl` is vendored
unchanged. `vocabularies/MANIFEST` records the release, 2026-07-02, and no
licence. The file itself records the rights holder, "IPTC, International
Press Telecommunications Council - https://iptc.org", and the licence link
http://creativecommons.org/licenses/by/4.0/

Each generated resource file carries the source, version, retrieval
date and licence information where available. Those headers are the
authoritative record for the snapshots actually used.

---

[docs/REFERENCES.md](docs/REFERENCES.md) is the reference list.

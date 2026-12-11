# Layout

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
docs/             the longer notes README.md links to
vocab/            the binding vocabulary and the report vocabulary of the
                  benchmark, and the concept types of the subsets
probes/           statements each binding must and must not entail
design/           modules written against the definitions and not yet
                  wired into the pipeline
GLOSSARY.md       one definition per term, with its name in the code
UPSTREAM-ISSUES.md  the issues filed upstream, and what the benchmark does about each
NUMBERS.md        each number of suite-numbers.tex, its value and its source,
                  written by generators/table_data.py --numbers-md
suite-numbers.tex the figures and the tables the paper includes,
                  written by generators/table_data.py --suite-numbers
```

The names `problems/`, `certificates/`, `problems/background/` and
`vocabularies/`, the field `background_theory`, and the suffixes `-1` and
`-2` are older names that the generators still use.

[GLOSSARY.md](../GLOSSARY.md) defines each term and gives its name in the code.

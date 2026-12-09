# odrl-grounded-benchmark

Constraint pairs over published vocabularies, each with the verdict a
formal semantics for ODRL predicts, and a certificate saying what that
verdict rests on.

This is not a workload for policy engines. No engine competes on it and
no performance is reported. It exists to test whether the formal
semantics can be instantiated on vocabularies as their publishers write
them, and whether the implementation produces the verdicts the
definitions prescribe.

The terms used below are defined in [GLOSSARY.md](GLOSSARY.md), each
with the name it replaced or still carries inside the code. 

---

## What a problem is

Two ODRL policies whose constraints share one left operand. A binding
says which resource that operand is read against, at which sort, under
which grounding rule, and with which declarations. From these the
generator derives two satisfiability queries, and the verdict follows
from the pair:

```
query 1 unsatisfiable, query 2 satisfiable    Incompatible
query 1 satisfiable, query 2 unsatisfiable    Compatible
both satisfiable                              Unknown
```

A constraint is rejected before any query is built when it is ill sorted
or when one of its values does not ground. A rejected constraint has no
verdict, and its case gets an input check report instead.

Each completed query is written independently as TPTP and SMT-LIB and
checked by Vampire and Z3. Where a verdict is definite, the two
encodings are compared by the premises their proofs cite, not only by
the status they return. TPTP is the reference encoding and includes
whole axiom files; SMT-LIB carries the slice the tree reaches;
`full-run.sh` checks that both give the same status.

---

## The files for one problem

Take KGC310. Six files, in three directories.

```
cases/KGC310.ttl                 the two policies, and the verdict
                                 the semantics predicts for them

problems/verdict/KGC310-1.p      query 1, TPTP
problems/verdict/KGC310-1.smt2   query 1, SMT-LIB
problems/verdict/KGC310-2.p      query 2, TPTP
problems/verdict/KGC310-2.smt2   query 2, SMT-LIB

certificates/KGC310-2.tstp       Vampire's proof
certificates/KGC310-2.core       Z3's named unsat core
```

Query 1 asserts the witness condition, the claim that some use
satisfies both constraints. Query 2 negates it.

Only the refuted query has a certificate, and the suffix says which.
KGC310's certificate is for query 2, so query 2 was unsatisfiable and
the verdict is Compatible. An Unknown problem has no certificate: both
queries were satisfiable, so neither was refuted.

The case file references its certificate, so a reader can follow one
link from the verdict to the evidence.

---

## Layout

```
vocabularies/     the published files, vendored at a stated version; the DPV-ODRL
                  mapping is there too, at a fixed commit, because the usage-note
                  remark in a case's profile note is checked against it
generators/       builders (vocabulary to resource) and generators
                  (problem data to queries and cases)
problems/
  resources/      one slice per resource, plus its profile entry
  background/     the declarations: what the parties declared, as Turtle
  axioms/         the same, as TPTP
  verdict/        the queries, .p and .smt2
cases/            one file per problem: the two policies and the
                  expected report
certificates/     what the provers produced, and what they cited
results/          what the runs wrote: the times, the proof checker's report,
                  the two provers' counts, the end-to-end test, the closed world
vocab/            the schemas for the terms this project mints
probes/           statements each binding must and must not entail
design/           modules written against the definitions and not yet
                  wired into the pipeline
GLOSSARY.md       one definition per term, with its former or internal names
UPSTREAM-ISSUES.md  the issues filed upstream, and what the benchmark does about each
suite-numbers.tex the figures and the tables the paper includes,
                  written by generators/table_data.py --suite-numbers
```

---

## The problems

```
KGC100-112   well-sortedness: nine constraints, six rejected at
             drafting time by the signature alone
KGC123       well-sortedness: an xone that combines an isAllOf
             constraint, rejected at drafting time
KGC301-302   the motivating example: purpose and spatial
KGC303-304   spatial: exactly one of two alternatives, over GeoNames
KGC308-309   spatial: one country within another, over GeoNames
KGC310-319   purpose, over DPV purposes, in a mobility data space
KGC320-323   fileFormat, over the EU file type table
KGC331-337   spatial, over DPV Locations
KGC340-343   consent status, over the DPV consent module
KGC348-349   consent status, under declared distinctness
KGC360-366   technical and organisational measures
KGC370-379   language, over a BCP 47 slice
KGC380-392   spatial: composition, subdivisions, exclusion
KGC393-397   purpose: the set operators
KGC398       language: isAnyOf against isAllOf
KGC399       purpose: or against a purpose under neither branch
KGC403-404   purpose: the declared twin of KGC316, and a category against a
             category
```

Start with KGC310, KGC313 and KGC314: one published statement, then the
same operand where the vocabulary settles nothing, then the same pair
once the parties declare the concepts distinct.

The paper's running example is KGC310 (purpose), KGC302 (spatial), KGC371
(language), and KGC370 (language with the declaration).
KGC301 is a variant of the purpose row.

`generators/table_data.py` assigns the test cases to the paper's seven
challenges from the authored data, and a test case may fall under several.
*Order in the resource*: the expected output is Compatible or Incompatible, and
the authored premises hold an order statement of the resource. *Unstated
distinctness*: the output is Compatible or Incompatible and the authored
premises hold a declared distinctness, or it is Unknown and the `open` field is
`distinctness` or `identity`. *Unstated order*: the output is Unknown and the
`open` field is `order`. *Declarations*: the declarations are not empty.
*Choice of binding*: the binding is the jurisdictional one of DPV Locations or
the primary-subtag one of BCP 47. *Ill-formed constraints*: the output is a
rejection or an accepted control. *Combined constraints*: the operators and
connectives of the policies include `isAnyOf`, `isAllOf`, `isNoneOf`, `or` or
`xone`. `results/challenges.json` compares this with the premises the proofs
cite and with the closed-world run, and lists every difference; the last four
rules read the same fields on both sides.

---

## Release v1.1

The numbers are those of `suite-numbers.tex` at the tag `v1.1`:

```
cases                72
queries              122
definite verdicts    45   (28 Compatible, 17 Incompatible)
Unknown              16
rejected             8    (6 ill sorted, 2 ungrounded)
accepted controls    3
bindings             9
```

What changed since v1.0:

- 72 cases. The review covered 76; four were retired after it, KGC311,
  KGC330, KGC386 and KGC387. Their cases and queries are kept at the tag
  `pre-final` (4d01069), and their IDs are never reused.
- The witness ranges over the whole vocabulary, as the paper defines it:
  the value of a use can be any concept, not only one the two policies
  name. Trying only the named concepts was a defect. The end-to-end test
  (`tests/test_end_to_end.py`) decides 2,004 random problems from the
  definitions and through the generator; it found 107 disagreements at
  commit c8cdcdf and finds none now.
- File types are declared distinct over the whole table: every pair of its
  224 current entries, with the four deprecated or replaced ones left out.
- KGC404 now sets research and development against non-commercial
  purposes.
- Every vendored file is checked byte for byte against
  `vocabularies/MANIFEST`, in stage 0b of `full-run.sh`.
- The provers are pinned: the Vampire 5.0.1 release binary and Z3 4.8.12.
  The Docker image builds and runs `full-run.sh`, in about 6 minutes.
- The query times are in `results/timings.csv`, and the figures for the
  paper in `suite-numbers.tex`.

## Release v1.0

The suite was frozen at the tag `v1.0` with these numbers, those of
`suite-numbers.tex` at that tag (`generators/table_data.py --suite-numbers`
writes the file):

```
cases                70
queries              124
definite verdicts    46   (30 Compatible, 16 Incompatible)
Unknown              16
rejected             5   (3 ill sorted, 2 ungrounded)
accepted controls    3
bindings             10
```

Retired: KGC307, KGC384, KGC385, KGC389 and KGC390. A retired ID is never
reused, and the list stays in `cases/cases-README.md`.

Two tags keep earlier states of the repository:

- `pre-glossary` (7687a17) is the state before the terminology change. It
  keeps the former names (assertion, background theory, the `bt:`
  vocabulary) and the three larger GeoNames slices (`d1-55`, `d2-1157` and
  `d3-13050`), with their resources, declarations, axioms and profiles.
- `pre-retire` (609e9ef) is the state before the final case set. It keeps
  the five retired cases with their queries and certificates, and the first
  KGC316, which asked isA recruitment interview scheduling against eq
  Purpose. The ID now holds a different case.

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

## Running it

Vocabularies first, then problems, then the harnesses.

```bash
export VAMPIRE=/path/to/vampire Z3=/path/to/z3

# the framework axioms every query includes
uv run generators/gen_primitives.py

# resources, from the vendored files.  The declarations are not options:
# each set is a file in problems/background, and the builders write the
# axioms from it.
uv run generators/build_dpv.py \
  --purposes vocabularies/dpv-2.3/modules/purposes.ttl \
  --retrieved 2026-08-19 --out problems

uv run generators/build_dpvloc.py \
  --loc vocabularies/dpv-2.3/loc/loc.ttl \
  --retrieved 2026-08-19 --out problems

uv run generators/build_consent.py \
  --module vocabularies/dpv-2.3/modules/consent_status.ttl \
  --retrieved 2026-10-29 --out problems

uv run generators/build_tom.py \
  --tom vocabularies/dpv-2.3/modules/TOM.ttl \
  --measures vocabularies/dpv-2.3/modules/technical_measures.ttl \
  --out problems

uv run generators/build_filetype.py \
  --table vocabularies/eu-file-type-20260715/filetypes-skos-ap-act.rdf \
  --retrieved 2026-08-18 --out problems

# the BCP 47 slice, checked against the vendored registry; writes its
# two axiom files
uv run generators/gen_bcp47.py \
  --ttl problems/resources/bcp47.ttl \
  --background problems/background/bcp47-distinct.ttl \
  --registry vocabularies/bcp47-20260826/language-subtag-registry.txt \
  --out problems/axioms

# problems
for g in gen_motivating gen_geonames gen_dpv gen_dpvloc gen_filetype \
         gen_consent gen_tom gen_bcp47_problems gen_wellsorted; do
  uv run generators/$g.py || echo "FAILED $g"
done

# verdicts, and what the refutations cite
bash run_verdict.sh
uv run generators/run_certify.py
uv run generators/check_certificates.py

# the timing pass: ten runs of every check, each query alone, one at a time
# -> results/timings-run1.csv to -run10.csv
uv run generators/time_queries.py --repeat 10

# the figures, the times and the bindings table for the paper
uv run generators/table_data.py --suite-numbers
```

Needs the variables `VAMPIRE` and `Z3` set to the two provers' binaries, which
are never found through PATH, and `uv` for the Python. The suite was run with
Vampire 5.0.1 (commit 1b13eafde) and Z3 4.8.12; `full-run.sh` prints the
versions it finds, and
`results/timings-runN.csv` records them with the machine the times come from.

Every resource is rebuilt from a vendored vocabulary except two slices.
The GeoNames slice, `problems/resources/geonames.ttl`, is hand-trimmed
and committed: the GeoNames dump it was cut from is not vendored. The
BCP 47 slice, `problems/resources/bcp47.ttl`, is committed and checked:
`gen_bcp47.py` reads every member against the vendored IANA registry in
`vocabularies/bcp47-20260826` and stops if one fails the scope condition.

Every vendored file is kept byte for byte as its source publishes it.
`vocabularies/MANIFEST` records each one's source URL, upstream commit or
retrieval date, and sha256; stage 0b of `full-run.sh` checks every sha256
and stops the run on any difference, and `.gitattributes` keeps git from
normalising the files.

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

### Building the pinned provers on macOS

The binaries the Dockerfile pins are for Linux. On a Mac the two provers and
tptp4X are built from source, outside the repository, with the Xcode command
line tools and CMake.

Vampire 5.0.1, from source at commit 1b13eaf, built without the Z3 link: the
`z3` submodule stays out, and a static link does not work on macOS, so
`BUILD_SHARED_LIBS` keeps its default. 44 of the 44 proofs are identical to the
release binary's apart from the lines that give the version, the time and the
memory.

```bash
git clone https://github.com/vprover/vampire.git
cd vampire
git checkout 1b13eaf
git submodule update --init --depth 1 cadical viras
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DCMAKE_POLICY_VERSION_MINIMUM=3.5
cmake --build build -j "$(sysctl -n hw.ncpu)"
```

The binary is `build/vampire`.

Z3 4.8.12, from the tag `z3-4.8.12` with `tools/z3-4.8.12-clang21.patch`. Apple
clang 21 rejects four places in templates that are never instantiated, so the
patch changes no code that runs. No z3-solver 4.8.12 wheel exists for arm64.

```bash
git clone --depth 1 --branch z3-4.8.12 https://github.com/Z3Prover/z3.git z3-4.8.12
cd z3-4.8.12
git apply /path/to/odrl-grounded-benchmark/tools/z3-4.8.12-clang21.patch
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DZ3_BUILD_LIBZ3_SHARED=OFF -DZ3_ENABLE_EXAMPLE_TARGETS=OFF -DZ3_BUILD_TEST_EXECUTABLES=OFF -DCMAKE_POLICY_VERSION_MINIMUM=3.5
cmake --build build -j "$(sysctl -n hw.ncpu)" --target shell
```

The binary is `build/z3`.

tptp4X, from TPTP4X at ce83fd4 and JJParser at 94a781a.

```bash
git clone https://github.com/TPTPWorld/JJParser.git
git -C JJParser checkout 94a781a
git clone https://github.com/TPTPWorld/TPTP4X.git
git -C TPTP4X checkout ce83fd4
cd TPTP4X
make JJPARSER=../JJParser CC=clang CFLAGS="-w -I../JJParser -DTPTP_HOME=\\\"$HOME/tptp\\\"" LFLAGS="-lcurl -lm"
```

The binary is `tptp4X`.

Three environment variables name them. `full-run.sh`, the timing stage and the
TPTP runner read `VAMPIRE` and `Z3` and never search PATH, so a newer prover on
the PATH cannot stand in; Vampire 5.1.0, for one, rejects
`--output_axiom_names`, which stage 7 needs. `generators/run_tptp.py check`
reads `TPTP4X`.

```bash
export VAMPIRE=/path/to/vampire/build/vampire
export Z3=/path/to/z3-4.8.12/build/z3
export TPTP4X=/path/to/TPTP4X/tptp4X
```

---

## Verdict reports

Each case file holds two policies and the expected report. Both
policies are `odrl:Set`, named `drk:policy-NNN-1` and `drk:policy-NNN-2`,
each with `odrl:uid` and, when it uses a DPV-ODRL left operand,
`odrl:profile dpv-odrl:`. Set-based operators take an RDF list, one-element
lists included.

The report uses `vrep:`, defined in `vocab/verdict-report.ttl`. It does
not extend the [Compliance Report Model](https://w3id.org/force/compliance-report),
which records the evaluation of a policy against a request. Here there is
no request and no state of the world: two policies are compared before
any use.

```
vrep:referencePolicy, vrep:comparedPolicy   the two policies, in order;
                                            the verdict is symmetric
vrep:referenceConstraint,                   the constraint on each rule
vrep:comparedConstraint
vrep:binding                                the reading the verdict is
                                            relative to
vrep:declarations                           what the parties declared,
                                            the empty declarations included
vrep:compatibilityState                     vrep:Compatible,
                                            vrep:Incompatible or
                                            vrep:Unknown
vrep:certificate                            the refutation, on a
                                            definite verdict
vrep:readAgainst                            the case this one pairs with
```

What the parties declared is a set of declarations, typed
`bind:Declarations`, one file per set under `problems/background/`. A
set with statements records where they come from with `bind:origin`,
which takes one of two values: `bind:practiceRule`, a rule of the
resource's practice, such as the BCP 47 distinctness rule; or
`bind:proseDefinition`, a prose definition the resource's RDF does not
state. The empty set records none. `validate_cases.py` checks this.

An input check report is about one constraint. It carries no verdict,
declarations or certificate:

```
vrep:WellSortednessReport                   whether the operator and the
  vrep:constraint, vrep:binding,            arity fit the binding's sort,
  vrep:wellSorted                           and whether an xone combines
                                            an isAllOf constraint; false
                                            in KGC100 to KGC105 and KGC123
vrep:GroundingReport                        whether every value names a
  vrep:constraint, vrep:binding,            concept of the bound resource;
  vrep:grounded, vrep:ungroundedValue       false in KGC372 and KGC381
```

The case files are generated. `validate_cases.py` checks every file
against this shape, and `validate_terms.py` fails any file using a
`vrep:` term the schema does not define. `lint_cases.py` checks the wording
and the parties of each family, `check_trees.py` that the policies of each
file, read as a tree, are the authored tree its queries are built from,
`check_policies.py` that each policy alone admits a use and that both
policies share action and target, and `check_coverage.py` that every cell
of the operator-by-sort grid has a case.
`generators/catalogue.py` writes `cases/catalogue.html`, one entry per case,
and `cases/catalogue-blind.html` without the lesson, the verdict and the
reason. What makes a case worth keeping is in `cases/cases-README.md`.

---

## Certificates

A definite verdict carries a certificate recording the premises and the
proof artefact it was obtained from. What the certificate is depends on
the result:

```
Incompatible   a refutation of query 1: no use satisfies both
               constraints

Compatible     a refutation of query 2: no admissible structure lacks
               such a use

Unknown        both queries complete satisfiable; the case is open
               under what is published and declared
```

A grounding report needs no certificate. The value it names is the
evidence, and applying the binding's grounding rule to it checks it.

A refutation names the premises it uses, and the prefix says where each
came from:

```
res_      published by the resource
bg_       declared by the parties
ax_       an order axiom: reflexivity, antisymmetry, transitivity
w_        the witness condition, generated from the two constraints
```

So a certificate records what a verdict rests on. KGC310 rests on a
published statement. KGC314 rests on a party declaration, and
withdrawing that declaration returns the pair to Unknown, which is
KGC313.

`check_certificates.py` reads each refutation and checks whether each
supported step follows from its parent formulas in ground first-order
logic with equality, and that every cited premise occurs in the query.
It invokes no prover. It reports one of:

```
FULLY_CHECKED       every supported step was verified
PARTIALLY_CHECKED   the proof uses machinery the checker does not
                    verify, such as Vampire's AVATAR splitting; the
                    verified steps are still reported
REJECTED            a checked step does not follow, or a cited premise
                    is not in the query
```

Under `certificates/`:

```
<id>-1.tstp / <id>-2.tstp   Vampire's proof for query 1 or 2
<id>-<q>.core               Z3's named unsat core for query q
<id>-observed.ttl           the premises, by provenance class
```

An Unknown verdict's certificate is a pair of satisfying structures.
`run_certify.py` computes the pair and reports which constant the two
models differ on; it does not yet serialise them, so no file is written
and the report names none.

The two encodings are an additional cross-check. TPTP and SMT-LIB are
generated from the same problem data and checked separately, so their
statuses and cited premises can be compared. A disagreement is an
encoding or implementation fault to investigate, not evidence about the
semantics.

---

## What the benchmark found

**An exclusion clause admits a part of what it excludes.** `isNoneOf`
compares values by identity, so "anywhere except Wallis and Futuna"
permits use in Uvea, which the resource places within Wallis and
Futuna. KGC392, and KGC397 for the same over purposes.

**One intention drafted two ways behaves differently.** Enumerating the
accepted values and naming the branch that holds them are both
legitimate, but `isAnyOf` checks the listed values by identity while
the taxonomic branches read the published order. KGC393 against KGC395.

**"Only these purposes" is not expressible for a multi-valued use.**
`isAnyOf` is existential, and `isAllOf` requires the listed denotation
to be contained in the valuation. Neither says what the drafter meant.
KGC396.

**A verdict is relative to its semantic inputs.** DPV places Bonaire
under the Netherlands and the Netherlands in the EU; under the selected
binding, transitivity gives Bonaire in the EU. That is not a statement
about EU territorial law. KGC380, with KGC383 as the control where the
same composition holds.

Questions for the publishers are in [UPSTREAM-ISSUES.md](UPSTREAM-ISSUES.md).

---

## Licence

The code and the artefacts generated solely from this project's own
source material are released under **CC BY 4.0**.

The vendored vocabularies are not ours and retain their own terms.

**Data Privacy Vocabulary 2.3 and its extensions.** The vendored files
carry licence information in their metadata and source distribution.
The benchmark contains derived resource slices, not verbatim copies.
Before public release of those slices, record the applicable permission
or other clearance from the DPV Community Group. Until that is
recorded, treat the DPV-derived slices as review artefacts rather than
cleared redistributable material.

**EU file type authority table**, Publications Office of the European
Union. Reuse is subject to the terms the Publications Office states for
the dataset. Confirm the applicable terms for the vendored snapshot
before public release and retain the required source acknowledgement.

**IANA Language Subtag Registry.** IANA and IETF state that the
protocol registries may be freely used and that applicable rights held
by IANA or IETF are subject to the CC0 1.0 dedication. That statement
does not eliminate possible third-party rights. See
https://www.iana.org/help/licensing-terms

Each generated resource file carries the source, version, retrieval
date and licence information where available. Those headers are the
authoritative record for the snapshots actually used.

*Before publication, record here who reviewed the reuse terms, on what
basis, and when.*

---

## References

### Standards and vocabularies

* R. Iannella, S. Villata (eds.). *ODRL Information Model 2.2.* W3C
  Recommendation, 15 February 2018.
  https://www.w3.org/TR/odrl-model/

* R. Iannella, M. Steidl, S. Myles, V. Rodríguez-Doncel (eds.).
  *ODRL Vocabulary & Expression 2.2.* W3C Recommendation, 15 February
  2018.
  https://www.w3.org/TR/odrl-vocab/

* A. Miles, S. Bechhofer (eds.). *SKOS Simple Knowledge Organization
  System Reference.* W3C Recommendation, 18 August 2009.
  https://www.w3.org/TR/skos-reference/

* H. J. Pandit, B. Esteves, G. P. Krog, P. Ryan, D. Golpayegani,
  J. Flake. *Data Privacy Vocabulary (DPV), Version 2.0.* In
  *The Semantic Web, ISWC 2024*, LNCS, Springer, 2024, pp. 171-193.
  https://doi.org/10.1007/978-3-031-77847-6_10
  Version 2.3 is used here: https://w3id.org/dpv/2.3

* B. Esteves, H. J. Pandit. *Bridging DPV and ODRL for
  Legally-Oriented Usage Control in Data Spaces.* In *Semantics in
  Dataspaces (SDS)*, CEUR Workshop Proceedings.
  Mapping: https://w3id.org/dpv/mappings/odrl

* W. Slabbinck, B. Esteves. *Compliance Report Model*, Version 0.9.0,
  2024. https://doi.org/10.5281/zenodo.14193486
  The verdict-report vocabulary in `vocab/` extends this model.

* A. Phillips, M. Davis (eds.). *Tags for Identifying Languages.*
  BCP 47, RFC 5646, IETF, September 2009.
  https://www.rfc-editor.org/rfc/rfc5646
  Registry: https://www.iana.org/assignments/language-subtag-registry

* Publications Office of the European Union. *Named Authority List:
  File type.*
  http://publications.europa.eu/resource/authority/file-type

### Tools and formats

* L. Kovács, A. Voronkov. *First-Order Theorem Proving and Vampire.*
  In *CAV 2013*, LNCS 8044, Springer, 2013, pp. 1-35.

* L. de Moura, N. Bjørner. *Z3: An Efficient SMT Solver.* In
  *TACAS 2008*, LNCS 4963, Springer, 2008, pp. 337-340.

* G. Sutcliffe. *The TPTP Problem Library and Associated
  Infrastructure: From CNF to TH0, TPTP v6.4.0.* *Journal of Automated
  Reasoning* 59(4), 2017, pp. 483-502.

* G. Sutcliffe. *The SZS Ontologies for Automated Reasoning Software.*
  In *LPAR 2008 Workshops*, CEUR Vol. 418, 2008.

* C. Barrett, P. Fontaine, C. Tinelli. *The SMT-LIB Standard: Version
  2.6.* 2017. https://smt-lib.org

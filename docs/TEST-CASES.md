# The test cases in detail

## What a test case is

One or two ODRL policies with constraints on one left operand. A test
case with one policy tests well-sortedness: it expects either an
acceptance or a rejection. The rest of this section is about a test case
with two policies.

A binding, written in the binding vocabulary of the benchmark, says
which resource that operand is read against, at which sort and under
which grounding function. The test case also names the declarations. From
these the generator writes two checks, and the verdict follows from the
pair:

```
check (iii): some model satisfies W
check (ii):  some model does not satisfy W

check (iii) has no model, check (ii) has a model    Incompatible
check (iii) has a model, check (ii) has no model    Compatible
both checks have a model                            Unknown
```

The formula W states that some use satisfies the constraints of both
policies. If neither check has a model, the statements and the
declarations are inconsistent. This is why check (i), consistency, has
no run of its own.

A constraint is rejected before any check is written when it is ill
sorted or when one of its values names no concept. A rejected constraint
has no verdict, and its test case gets an input check report instead.

Each check is written independently as TPTP and SMT-LIB, and Vampire and
Z3 answer it. For a Compatible or Incompatible verdict, the two encodings
are compared by the formulas their proofs use, not only by the answers.
TPTP is the reference encoding and includes whole axiom files. SMT-LIB
carries only the statements about the concepts that the constraints
name. `full-run.sh` checks that both give the same answer.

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

---

## How the choke points are assigned

`generators/table_data.py` assigns the test cases to the paper's seven
choke points from the authored data, and a test case may fall under several.
*Order in the resource*: the expected output is Compatible or Incompatible, and
the authors expect the proof to use an order statement of the resource. *Unstated
distinctness*: the output is Compatible or Incompatible and the authors
expect the proof to use a declared distinctness, or it is Unknown and the `open` field is
`distinctness` or `identity`. *Unstated order*: the output is Unknown and the
`open` field is `order`. *Declarations*: the declarations are not empty.
*Choice of binding*: the binding is the jurisdictional one of DPV Locations or
the primary-subtag one of BCP 47. *Ill-formed constraints*: the output is a
rejection or an accepted control. *Combined constraints*: the operators and
connectives of the policies include `isAnyOf`, `isAllOf`, `isNoneOf`, `or` or
`xone`. `results/challenges.json` compares this with the formulas the proofs
use and with the closed-world run, and lists every difference; the last four
rules read the same fields on both sides.

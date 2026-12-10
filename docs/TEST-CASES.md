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

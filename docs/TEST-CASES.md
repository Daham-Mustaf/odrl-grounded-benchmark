# The test cases in detail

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

## How the challenges are assigned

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

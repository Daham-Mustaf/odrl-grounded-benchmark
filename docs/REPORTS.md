# Verdict reports and certificates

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
evidence.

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
By default it runs Vampire on each query to get the refutation. With
`--proofs` it reads saved proofs and runs no prover. The check of the
steps is its own code and uses no prover. It reports one of:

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

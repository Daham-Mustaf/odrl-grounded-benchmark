# Verdict reports and proofs

## Verdict reports

Each test case file holds one or two policies and the expected report. A
test case with one policy tests well-sortedness, and its report is an
input check report. Each policy is an `odrl:Set`, named `drk:policy-NNN-1`
or `drk:policy-NNN-2`, with `odrl:uid` and, when it uses a DPV-ODRL left
operand, `odrl:profile dpv-odrl:`. Set-based operators take an RDF list,
one-element lists included.

The report is written in the report vocabulary of the benchmark, `vrep:`,
defined in `vocab/verdict-report.ttl`. This vocabulary does not
extend the [Compliance Report Model](https://w3id.org/force/compliance-report),
which records the evaluation of a policy against a request. Here there is
no request and no state of the world: two policies are compared before
any use. A verdict report has these properties:

```
vrep:referencePolicy, vrep:comparedPolicy   the two policies, in order;
                                            the verdict is symmetric
vrep:referenceConstraint,                   the constraint on each rule
vrep:comparedConstraint
vrep:binding                                the reading the verdict is
                                            relative to
vrep:declarations                           what the participants declared,
                                            the empty declarations included
vrep:compatibilityState                     vrep:Compatible,
                                            vrep:Incompatible or
                                            vrep:Unknown
vrep:certificate                            the proof, on a Compatible or
                                            Incompatible verdict
vrep:readAgainst                            the test case this one pairs with
```

What the participants declared is a set of declarations, typed
`bind:Declarations`, one file per set under `problems/background/`. A
set with statements records where they come from with `bind:origin`,
which takes one of two values: `bind:practiceRule`, a rule of the
resource's practice, such as the BCP 47 distinctness rule; or
`bind:proseDefinition`, a prose definition the resource's RDF does not
state. The empty set records none. `validate_cases.py` checks this.

An input check report is about one constraint. It carries no verdict,
declarations or proof:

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

The test case files are generated. `validate_cases.py` checks every file
against this shape, and `validate_terms.py` fails any file using a
`vrep:` term the schema does not define. `lint_cases.py` checks the wording
and the participants of each family, `check_trees.py` that the policies of each
file, read as a tree, are the authored tree its checks are built from,
`check_policies.py` that each policy alone admits a use and that two
policies of one test case share action and target, and `check_coverage.py` that every cell
of the operator-by-sort grid has a test case.
`generators/catalogue.py` writes `cases/catalogue.html`, one entry per test case,
and `cases/catalogue-blind.html` without the lesson, the verdict and the
reason. What makes a test case worth keeping is in `cases/cases-README.md`.

---

## Proofs

A Compatible or Incompatible verdict has a proof. The proofs and the
formulas they use are in `certificates/`. What is proved depends on
the verdict:

```
Incompatible   check (iii) has no model: no model satisfies W

Compatible     check (ii) has no model: every model satisfies W

Unknown        both checks have a model; what is published and
               declared does not decide the test case
```

The formula W states that some use satisfies the constraints of both
policies.

A grounding report needs no proof. The value it names is the
evidence.

A proof names the formulas it uses, and the prefix says which kind each
one is:

```
res_      a statement of the resource
gn_       a statement of the GeoNames subset, which uses gn_ in place of res_
bg_       a declaration of the participants
ax_       the requirement that the order is a partial order:
          reflexivity, antisymmetry, transitivity
w_        the formula W, generated from the constraints
```

So a proof records what a verdict rests on. KGC310 rests on a published
statement. KGC314 rests on a declaration of the participants, and
withdrawing that declaration returns the pair to Unknown, which is
KGC313.

`check_certificates.py` reads each proof that a check has no model. It
checks whether each supported step follows from its parent formulas in
ground first-order logic with equality, and that every formula the
proof uses occurs in the file of the check. By default it runs Vampire
on each check to get the proof. With `--proofs` it reads saved proofs
and runs no prover. It verifies the steps with its own code and uses no
prover for that. It reports one of:

```
FULLY_CHECKED       the checker confirmed every step of the proof
PARTIALLY_CHECKED   the checker found no error, but it cannot confirm
                    some steps, such as those of AVATAR, the method by
                    which Vampire splits a proof into cases; the proof
                    may be correct, but it is not fully confirmed
REJECTED            the checker found an error: a step does not follow
                    from its parent formulas, a formula the proof uses
                    is not in the file of the check or differs from it,
                    or no confirmed step ends the proof with a
                    contradiction
```

Under `certificates/`:

```
<id>-1.tstp                 Vampire's proof that check (iii) has no model
<id>-2.tstp                 Vampire's proof that check (ii) has no model
<id>-1.core, <id>-2.core    the formulas Z3's proof uses, for the same checks
<id>-observed.ttl           the formulas Vampire's proof uses, by source
```

An Unknown verdict has no proof. Its evidence is a pair of models: one
satisfies W and the other does not. `run_certify.py` computes the pair
and reports which constant the two models differ on. It does not yet
serialise them, so no file is written and the report names none.

The two encodings are an additional cross-check. TPTP and SMT-LIB are
generated from the same test case data and checked separately, so their
answers and the formulas their proofs use can be compared. A
disagreement is an encoding or implementation fault to investigate, not
evidence about the semantics.

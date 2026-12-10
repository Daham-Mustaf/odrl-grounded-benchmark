# Glossary

One definition per term. The terms are those of the paper. The third column
gives the name in the code and the files, where it differs, and the former name.

| Term | Meaning | Name in the code |
|---|---|---|
| test case | One or two policies with constraints on one left operand, the binding for that operand, any declarations, and the expected outcome. | `problem`, or case. Directories: `problems/`, `cases/`. |
| resource | A published source of concepts and of statements about them. Example: the IANA Language Subtag Registry. | vocabulary. Directory: `vocabularies/`. |
| subset of a resource | The versioned part of a resource that a binding reads, with its provenance. Example: fifteen language subtags of the IANA Language Subtag Registry. | slice. Directory: `problems/resources/`. |
| binding | The pairing of an ODRL left operand with a resource, the sort at which the resource's statements are read, and the grounding function that maps a policy value to a concept. The sort belongs to the binding, not to the operand or to the resource. | `bind:OperandBinding`. |
| grounding function | The partial function of a binding that maps a policy value to the concept it names, if there is one. | grounding rule. Property: `bind:grounding`. |
| well-sortedness check | The check that the sort of the left operand allows the operator, that the right operand has the right number of values, and that an `odrl:xone` combines no `isAllOf` constraint. A constraint that fails it is ill sorted and is rejected. | `vrep:WellSortednessReport`. Some texts say: rejected at drafting time by the signature. |
| statement | One thing a resource or a set of declarations says about its concepts: that one lies below another, that two are the same, that two are distinct, or that two are disjoint. | Former name: assertion. Lean: `Statement`. |
| participants | The provider and the consumer. | parties. |
| declarations | Statements the participants declare over and above what the resource publishes, and may withdraw. Declarations come in sets, one set per file, and a set is RDF: distinctness is one `owl:AllDifferent` whose members are the concepts, disjointness is `bind:disjointFrom` between two concepts, and the axiom files and the statements in the checks are written from it. Every set with statements records its origin: a practice rule, which is a rule of the resource's practice such as the BCP 47 distinctness rule, or a prose definition, which is a definition the resource's RDF does not state. A report names the set it was computed under with `vrep:declarations`. The empty set has no statements and no origin. | Field: `background_theory`. Directory: `problems/background/`. Lean: B. Former name: background theory. |
| formula W | The formula that states that some use satisfies the constraints of both policies. | witness condition. Prefix: `w_`. |
| check (ii) | Whether some model does not satisfy W. If it has no model and check (iii) has one, the verdict is Compatible. | query 2. Suffix: `-2`. |
| check (iii) | Whether some model satisfies W. If it has no model and check (ii) has one, the verdict is Incompatible. | query 1. Suffix: `-1`. |
| verdict | The result of comparing the constraints two policies place on one left operand, relative to a binding and its declarations. Compatible: every model of the statements and the declarations has a use satisfying both. Incompatible: none has. Unknown: some have and some do not. A constraint that is ill sorted, or whose value names no concept, is rejected and has no verdict. | |
| proof | The evidence for a Compatible or Incompatible verdict: a proof that check (ii) or check (iii) has no model. Each formula the proof uses is of one of four kinds: a statement of the resource, a declaration, the requirement that the order is a partial order, or the formula W. An Unknown verdict has no proof. | certificate, refutation. Directory: `certificates/`. Terms: `vrep:certificate`, `vrep:Refutation`. |
| choke point | One of the seven difficulties the test cases are designed to exercise. | challenge. File: `results/challenges.json`. |
| running example | The example the paper uses throughout: purpose, spatial and language. | motivating example. Generator: `generators/gen_motivating.py`. |
| provider | The participant of the first policy of a test case, `drk:policy-NNN-1`, written with `odrl:assigner`. The verdict is symmetric, so provider and consumer only fix the order in which a report names the policies. | offer (`compile.py`). |
| consumer | The participant of the second policy of a test case, `drk:policy-NNN-2`, written with `odrl:assignee`. The participant IRIs name the role the test case texts use, one pair and one target per family. Both policies of a test case are `odrl:Set`, and the test case files use neither `odrl:Offer` nor `odrl:Request`. | request (`compile.py`). |

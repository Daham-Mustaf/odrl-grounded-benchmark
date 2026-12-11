# Lean mechanization of the grounded ODRL semantics

This folder holds the Lean 4 proofs of the paper's results on the
verdict. The toolchain is Lean 4.34.1, with core Lean only and no
Mathlib. In Lean, the theorems use a preorder on the concepts in which
mutual order is identity, and the statements and the declarations form
one list. The grounding function is a separate argument, and the
theorems hold for any grounding function. On this basis, Lean defines
well-sortedness, the denotation and the satisfaction of constraints,
models, and the verdict. Lean proves the five results of the paper:
Verdict by left operand, Adding statements, Soundness, Formula and
valuations, and the verdict rule of Three checks, including the Unknown
case and consistency. `Collapse.lean` proves that the Lean form gives
the same consistency and the same verdicts as the structure of the
paper, for one left operand. The running example and all three verdicts
are proved as examples. These parts are not proved in Lean: the
termination of the three checks, the translation of the checks into
TPTP and SMT-LIB, and the reading of policies and resources into
constraint sets and statements. The benchmark tests the translation and
the reading outside Lean. The paper proves termination. The folder
`crosscheck/` tests the semantics by enumeration on small examples. No
proof uses `sorry`, `admit`, or an axiom of the project's own.

## Build

The toolchain is `leanprover/lean4:v4.34.1`, pinned in `lean-toolchain`. With
[elan](https://github.com/leanprover/elan) installed, the right version is
fetched on first use. There are no other dependencies. Build from this folder:

    lake build

Then check the axioms:

    lake build OdrlGrounded.Audit 2>&1 | grep -E "axioms|error|sorry"

Each audited theorem should show only `propext`, `Classical.choice` and
`Quot.sound`, or fewer. A clean build takes under a minute.

## Paper to Lean

| Paper item | Lean theorem or definition | File |
|---|---|---|
| Well-sortedness | `Srt`, `Atom.wellSorted`, `Item.wellSorted`, `ConstraintSet.wellSorted`, `Item.xoneOk`, `ConstraintSet.xoneOk_of_wellSorted` | Syntax.lean |
| Binding | Statements and declarations: `Statement` (an order, identity, distinctness or disjointness statement); a list `T` holds the statements R together with the declarations B. Grounding function: `Grounding`, `Grounding.range` (the concept set), `ConstraintSet.ground`, `groundedVerdict`, `groundedVerdict_of_left_none`, `groundedVerdict_of_right_none` | Model.lean, Grounding.lean |
| Structure | `Structure`, `Structure.sat`; as an order on the concepts, `ConceptOrder`, `ConceptOrder.sat` | Collapse.lean, Model.lean |
| Correctness (assumption) | The hypothesis that the intended structure `I` is a model of the statements: `hI : Mod T I` in `sound_compatible` and `sound_incompatible`, and `hI : I.Models T` in `Structure.sound_compatible` and `Structure.sound_incompatible` | VerdictProperties.lean, Collapse.lean |
| Denotation | `Atom.denot`, `Structure.sem` | Semantics.lean, Collapse.lean |
| Satisfaction of constraints | `ConceptOrder.satAtom`, `ConceptOrder.satItem`, `ConceptOrder.satSet`, `ConceptOrder.admits` | Semantics.lean |
| Models | `Mod`, `Consistent`, `Structure.Models`, `StructConsistent`, `consistent_iff_structConsistent` | Model.lean, Collapse.lean |
| Verdict | `Compatible`, `Incompatible`, `verdict`, `verdict_eq_compatible_iff`, `verdict_eq_incompatible_iff`, `verdict_eq_unknown_iff`, `not_compatible_and_incompatible` | Verdict.lean, VerdictProperties.lean |
| Verdict for several left operands | `MCompatible`, `MIncompatible`, `mverdict` | Factoring.lean |
| Formula of a case | `ConceptOrder.witness`, the formula W(K) of a case K; `ConceptOrder.cand`; `ConceptOrder.pairWitness`, the formula W of the two constraint sets | Witness.lean, Decision.lean |
| Verdict by left operand | `factoring` | Factoring.lean |
| Adding statements | `verdict_compatible_mono`, `verdict_incompatible_mono`, `groundedVerdict_compatible_mono`, `groundedVerdict_incompatible_mono` | VerdictProperties.lean |
| Soundness | `sound_compatible`, `sound_incompatible`; for a structure `I`, `Structure.sound_compatible`, `Structure.sound_incompatible` | VerdictProperties.lean, Collapse.lean |
| Formula and valuations | `ConceptOrder.witness_iff`, `admits_atoms_iff`, `admits_iff_exists_witness`, `admits_iff_pairWitness` | Witness.lean, Disjuncts.lean, Decision.lean |
| Three checks | `verdict_compatible_iff_witness`, `verdict_incompatible_iff_witness`, `verdict_unknown_iff_witness` (the verdict rule); `consistent_iff_witness_or_not` (check (i)); `checkedVerdict_eq_none_iff` | Decision.lean, Verdict.lean |

[DETAILS.md](DETAILS.md) lists the files, the form of the Lean statements, the hypotheses of the theorems, further results, and the recorded axiom check.

Folder `crosscheck/` holds the brute-force Python checks of the same
claims, with a table of which Lean theorem covers which check.

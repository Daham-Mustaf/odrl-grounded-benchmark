# What the test cases show about ODRL 2.2

**ODRL 2.2 has no negated order operator.** Under the semantics of the
paper, `isNoneOf` and `neq` exclude each listed concept itself. The two
operators do not exclude a narrower concept or a part of a listed
concept. In KGC392, the constraint excludes Germany. Bavaria is declared
distinct from Germany, so the constraint admits Bavaria, which the
resource states as a part of Germany. The same holds for purposes
(KGC397).

**`isAnyOf` and `isA` are not interchangeable.** `isAnyOf` holds when a
value of the use is one of the listed concepts. `isA` holds when every
value of the use is the named concept or a narrower concept, by the
order statements of the resource. The same two purposes can therefore
give different verdicts: Unknown with `isAnyOf` (KGC393), and Compatible
with `isA` (KGC395).

**`isAnyOf` and `isAllOf` do not restrict a use to the listed
concepts.** `isAnyOf` holds when at least one value of the use is
listed. `isAllOf` holds when every listed concept is a value of the
use. Each of the two operators therefore admits a use with a further
value that is not listed. In KGC398, `isAnyOf` (de, fr) is Compatible
with `isAllOf` (nl, fr), although nl is not listed in the first
constraint.

**A verdict depends on the resource and the binding.** DPV Locations
uses `skos:broader` both from Bonaire to the Netherlands and from the
Netherlands to the EU, although the second step is membership in a
union. The binding of KGC380 reads both steps as "is a part of", so by
transitivity Bonaire is a part of the EU in every model, and the verdict
Compatible follows. The verdict is no statement about EU law. In KGC383,
the statements on North Rhine-Westphalia, Germany, and the EU give the
verdict Compatible in the same way, and there the result is also true in
law.

Questions for the publishers are in [UPSTREAM-ISSUES.md](../UPSTREAM-ISSUES.md).

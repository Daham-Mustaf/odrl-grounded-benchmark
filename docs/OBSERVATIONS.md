# What the test cases show about ODRL 2.2

**ODRL 2.2 has no negated form of `isA`, `isPartOf`, or `hasPart`.**
Under the semantics of the paper, `isNoneOf` and `neq` exclude each
listed concept itself. The two operators do not exclude a narrower
concept or a part of a listed concept. In KGC392, the constraint
excludes Germany. Bavaria is declared distinct from Germany, so the
constraint admits Bavaria, which is a part of Germany under the binding
of KGC392. The same holds for purposes (KGC397). With `isNoneOf`, a
constraint that excludes Germany and every part of Germany therefore has
to list each part.

**`isAnyOf` and `isA` are not interchangeable.** `isAnyOf` holds when
at least one value of the use is one of the listed concepts. `isA`
holds when every value of the use is the named concept or a narrower
concept, by the order statements of the resource. In KGC393 and KGC395,
one policy names public benefit and non-commercial research, and the
other policy names improving transport mobility, which is narrower than
public benefit under the binding of the two test cases. With `isAnyOf`,
the verdict is Unknown, because no statement or declaration says
whether improving transport mobility is identical to a listed purpose
(KGC393). With an `or` of two `isA` constraints, the verdict is
Compatible (KGC395).

**`isAnyOf` and `isAllOf` do not restrict a use to the listed
concepts.** `isAnyOf` holds when at least one value of the use is
listed. `isAllOf` holds when every listed concept is a value of the
use. Each of the two operators therefore admits a use with a further
value that is not listed. In KGC398, `isAnyOf` (de, fr) is Compatible
with `isAllOf` (nl, fr): a use in Dutch and French satisfies the two
constraints, although Dutch is not listed in the first constraint.

**A verdict depends on the resource and the binding.** DPV Locations
uses `skos:broader` for the step from Bonaire to the Netherlands and
for the step from the Netherlands to the EU, although the second step
is membership in a union. The binding of KGC380 reads each step as "is
a part of". By transitivity, Bonaire is then a part of the EU in every
model, and the verdict is Compatible. The verdict is no statement about
EU law. In KGC383, the steps from North Rhine-Westphalia to Germany and
from Germany to the EU give the verdict Compatible in the same way, and
there the result also holds in law.

Questions for the publishers are in [UPSTREAM-ISSUES.md](../UPSTREAM-ISSUES.md).

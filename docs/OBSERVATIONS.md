# What the test cases show about ODRL 2.2

**ODRL 2.2 has no negated order operator.** Under the semantics of the
paper, `isNoneOf` and `neq` exclude each listed concept itself. The two
operators do not exclude a narrower concept or a part of a listed
concept. A constraint that excludes Wallis and Futuna therefore admits
Uvea, which the resource states as a part of Wallis and Futuna
(KGC392). The same holds for purposes (KGC397).

**`isAnyOf` and `isA` are not interchangeable.** `isAnyOf` holds when a
value of the use is one of the listed concepts. `isA` holds when a
value of the use is the named concept or a narrower concept, by the
order statements of the resource. A list of purposes and the concept
above these purposes can therefore give different verdicts (KGC393 and
KGC395).

**ODRL 2.2 has no operator for "only the listed concepts" when a use
has several values.** `isAnyOf` holds when at least one value of the
use is listed. `isAllOf` holds when every listed concept is a value of
the use. No operator requires that every value of the use is listed
(KGC396).

**A verdict depends on the resource and the binding.** DPV Locations
states that Bonaire is a part of the Netherlands, and that the
Netherlands is a part of the EU. By transitivity, Bonaire is a part of
the EU in every model, and the verdict of KGC380 follows. The verdict
is no statement about EU law. In KGC383, the statements on North
Rhine-Westphalia, Germany, and the EU give the verdict Compatible in the
same way, and there the result is also true in law.

Questions for the publishers are in [UPSTREAM-ISSUES.md](../UPSTREAM-ISSUES.md).

#!/usr/bin/env python3
"""
table_data.py
=============
Every figure the evaluation table needs, measured rather than recalled.

    uv run generators/table_data.py                 # readable
    uv run generators/table_data.py --tex > tab.tex # LaTeX rows
    uv run generators/table_data.py --macros        # \newcommand lines
    uv run generators/table_data.py --suite-numbers # writes suite-numbers.tex
    uv run generators/table_data.py --numbers-md    # writes NUMBERS.md
    uv run generators/table_data.py --challenges    # the rows, and any case in none

Each row is one binding, not one resource: a file read under two
profiles produces two rows, which is the table's point. Counts come from
the generated artefacts, so a figure that moves when a builder changes
moves here too.

--suite-numbers writes suite-numbers.tex: the macros of counts, those of the
timing pass and the tables, for the paper to include. It refuses to
write when the numbers do not add up: the rows must sum to the case files,
every case must fall in exactly one of definite, Unknown, rejected and
accepted, and every binding a case cites must have a row. A file that is
written is therefore one whose figures agree.

--numbers-md writes NUMBERS.md: one row per scalar macro of suite-numbers.tex,
with its value and the files it is computed from.  The tables are not repeated
there.  It makes the same checks as --suite-numbers and reads the same list of
macros, so the two files cannot disagree.

The challenges and their counts come from the authored data, the problem_data
modules: the open statement of an Unknown case, the authored expected premises
of a definite one, and for the rest what the test case states.  The rules on
proofs and on the closed world are kept as a check.  --suite-numbers also
writes results/challenges.json, per challenge the authored and the derived
members and what differs.

The time macros come from the runs generators/time_queries.py writes,
results/timings-runN.csv.  A check is one query under one prover.  The macros
are the number of runs, suiteTime (the mean of the run totals without the
fastest and the slowest run), the median and the 95th percentile (nearest rank)
over the checks of each check's median, the slowest check by its median, the
limit, the machine, and the two prover versions.  Every run must time every
current query under its prover and nothing else, or suite-numbers.tex is not
written.

The proof checker, the two-provers stage and the end-to-end test each leave a
JSON file in results/: proof-check.json, two-provers.json, end-to-end.json.
The macros for the certificates, the agreement of the provers and the
end-to-end test are read from them, and suite-numbers.tex is not written when
one is missing or does not fit the case files and certificates.

What is counted, per row:

    concepts     subjects the resource file types as its concept class
    order        kge_leq statements in the resource's .ax file
    test cases   case files whose binding is this one
    C, I, U      those with that verdict
    R            those rejected as ill sorted or ungrounded
    A            the accepted controls; C, I, U, R and A sum to the test cases
    reads        the relation the profile's prose says the sort takes

The last is the only field not measured. It is read from the profile
file's header comment, since no triple states it: the profile declares
bind:sort and bind:resource, and which published relation that sort is
taken from is a claim the header makes in prose.
"""
import argparse
import csv
import importlib
import json
import math
import re
import statistics
import sys
from collections import Counter
from pathlib import Path

from rdflib import Graph, Literal, Namespace, RDF
from rdflib.collection import Collection

sys.path.insert(0, str(Path(__file__).parent))

import declarations
from operator_notes import beyond
from signature import SIGNATURE, NOM, TAX, MER

ODRL = Namespace("http://www.w3.org/ns/odrl/2/")
VREP = Namespace("https://w3id.org/odrl-kb/verdict-report#")
BIND = Namespace("https://w3id.org/odrl-kb/binding#")

# One entry per binding. The resource tag is the builder's; the binding
# IRI is what the case files cite.
BINDINGS = [
    ("DPV purposes",                 "dpv-purposes",   "tax", "b-purpose"),
    ("DPV consent status",           "consent",        "tax", "b-consent-status"),
    ("DPV measures",                 "tom",            "tax", "b-tom"),
    ("DPV Locations, geographic",    "dpvloc-geo",     "mer", "b-spatial-dpvloc-geo"),
    ("DPV Locations, jurisdictional","dpvloc-juris",   "mer", "b-spatial-dpvloc-juris"),
    ("GeoNames subset",              "geonames",       "mer", "b-spatial-geonames"),
    ("EU file type table",           "filetype",       "nom", "b-fileformat"),
    ("BCP 47 subtags, exact",        "bcp47",          "nom", "b-language-bcp47"),
    ("BCP 47 subtags, primary",      "bcp47",          "nom", "b-language-bcp47-primary"),
]

# The names the bindings table shows.  A left operand loses its prefix; the
# two longest resource names and the longest operand are abbreviated, so that
# the table fits the text width.  suite-numbers.tex says so in a comment.
SHORT_OPERAND = {
    "dpv-odrl:Purpose": "Purpose", "dpv-odrl:Status": "Status",
    "dpv-odrl:TechnicalOrganisationalMeasure": "Measure",
    "dpv-odrl:Location": "Location", "odrl:spatial": "spatial",
    "odrl:fileFormat": "fileFormat", "odrl:language": "language",
}
SHORT_LABEL = {
    "DPV Locations, geographic": "DPV Locations (geogr.)",
    "DPV Locations, jurisdictional": "DPV Locations (juris.)",
}

# The rows of the left operand table, in order, and the word for each sort.
LEFT_OPERANDS = (
    "odrl:language", "odrl:fileFormat", "dpv-odrl:Purpose", "dpv-odrl:Status",
    "dpv-odrl:TechnicalOrganisationalMeasure", "odrl:spatial",
    "dpv-odrl:Location",
)
SORT_NAME = {NOM: "nominal", TAX: "taxonomic", MER: "mereological"}


def short_operand(name: str) -> str:
    return SHORT_OPERAND[name]


def short_label(label: str) -> str:
    return SHORT_LABEL.get(label, label)


# The axiom file each resource writes, since the naming is not uniform.
AXIOMS = {
    "dpv-purposes":   "DPV-dpv-purposes.ax",
    "consent":        "DPV-consent.ax",
    "tom":            "DPV-tom.ax",
    "dpvloc-geo":     "LOC-dpvloc-geo.ax",
    "dpvloc-juris":   "LOC-dpvloc-juris.ax",
    "geonames":       "GN000-0.ax",
    "filetype":       "EUFT-filetype.ax",
    "bcp47":          "BCP47000-0.ax",
}


def count_order(ax_path: Path) -> int:
    """kge_leq statements in a resource axiom file.

    Ground facts only: the label is the builder's and varies (res_ for
    most resources, gn_ for GeoNames), and the first argument is a constant,
    which keeps the quantified order axioms out of the count.
    """
    if not ax_path.exists():
        return -1
    return len(re.findall(r"^fof\(\S+,\s*axiom,\s*\n?\s*kge_leq\(\s*[a-z]",
                          ax_path.read_text(encoding="utf-8"), re.M))


def count_concepts(ttl_path: Path) -> int:
    """Subjects the resource types as its concept class.

    Counted from the Turtle rather than from the axioms: a concept the
    resource lists and no statement mentions is still a concept, and the
    nominal resources are exactly the ones where that matters.

    The class is odrlkb: for the builders' own resources, skos:Concept for
    the BCP 47 slice and gn:Feature for GeoNames.
    """
    if not ttl_path.exists():
        return -1
    text = ttl_path.read_text(encoding="utf-8")
    return len(re.findall(
        r"^\S+\s+a\s+(?:odrlkb:\w+|skos:Concept|gn:Feature)\s*[;.]",
        text, re.M))


def profile_reads(profile_path: Path) -> str:
    """The relation the profile's header says the sort reads.

    Prose, not a triple. Returned as the first header line mentioning a
    published property, or the empty string.
    """
    if not profile_path.exists():
        return ""
    for line in profile_path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("#"):
            break
        if "skos:" in line or "identity" in line.lower():
            return line.lstrip("# ").strip()
    return ""


def cases_by_binding(cases_dir: Path) -> Counter:
    """Verdict cases per binding IRI, from the case files themselves."""
    c = Counter()
    for f in sorted(cases_dir.rglob("*.ttl")):
        if f.name == "README.md":
            continue
        m = re.search(r"vrep:binding\s+<([^>]+)>", f.read_text(encoding="utf-8"))
        if m:
            c[m.group(1).rsplit("/", 1)[-1]] += 1
    return c


def suite_totals(cases_dir: Path, verdict_dir: Path) -> dict:
    """The counts the results paragraph needs."""
    files = [f for f in cases_dir.rglob("*.ttl")]
    states = Counter()
    ungrounded = ill_sorted = accepted = 0
    cited = set()
    for f in files:
        t = f.read_text(encoding="utf-8")
        m = re.search(r"vrep:compatibilityState\s+vrep:(\w+)\s*[;.]", t)
        if m:
            states[m.group(1)] += 1
        if re.search(r"vrep:grounded\s+false", t):
            ungrounded += 1
        if re.search(r"vrep:wellSorted\s+false", t):
            ill_sorted += 1
        elif re.search(r"vrep:wellSorted\s+true", t):
            accepted += 1
        b = re.search(r"vrep:binding\s+<([^>]+)>", t)
        if b:
            cited.add(b.group(1).rsplit("/", 1)[-1])
    queries = len(list(verdict_dir.glob("*-[12].p")))
    return {
        "files": len(files),
        "queries": queries,
        "compatible": states.get("Compatible", 0),
        "incompatible": states.get("Incompatible", 0),
        "unknown": states.get("Unknown", 0),
        # Every Unknown is epistemic now; the macro is kept for the paper.
        "epistemic": states.get("Unknown", 0),
        # Constraints rejected because a value does not ground.
        "ungrounded": ungrounded,
        # Constraints rejected as ill sorted: the operator does not fit the
        # sort, or an xone combines an isAllOf constraint.
        "ill_sorted": ill_sorted,
        "rejected": ill_sorted + ungrounded,
        # Well-sorted controls: checked, accepted, no verdict asked for.
        "accepted": accepted,
        # The bindings the case files cite, by the last segment of the IRI.
        "cited": sorted(cited),
    }


def local(x) -> str:
    return str(x).rsplit("/", 1)[-1].rsplit("#", 1)[-1]


def constraint_term(g, node):
    """A constraint as a value that compares: the operator and its values, or
    the connective and its members in order."""
    op = next(g.objects(node, ODRL.operator), None)
    if op is not None:
        right = next(g.objects(node, ODRL.rightOperand))
        values = (list(Collection(g, right))
                  if (right, RDF.first, None) in g else [right])
        return (local(op), tuple(str(v) for v in values))
    for conn in ("or", "xone", "and", "andSequence"):
        head = next(g.objects(node, ODRL[conn]), None)
        if head is not None:
            return (conn, tuple(constraint_term(g, m)
                                for m in Collection(g, head)))
    raise ValueError(f"{node} is neither a constraint nor a logical constraint")


def read_cases(cases_dir: Path) -> list:
    """Every test case: what it asks and its outcome.

    The outcome is C, I, U, rejected, or control (a constraint checked and
    accepted, for which no verdict is asked).
    """
    out = []
    for f in sorted(cases_dir.glob("KGC*.ttl")):
        g = Graph().parse(f, format="turtle")
        report = next(s for s in g.subjects(VREP.binding, None))
        state = next(g.objects(report, VREP.compatibilityState), None)
        if state is not None:
            outcome = {"Compatible": "C", "Incompatible": "I",
                       "Unknown": "U"}[local(state)]
        elif (report, VREP.wellSorted, None) in g:
            well = next(g.objects(report, VREP.wellSorted)).toPython()
            outcome = "control" if well else "rejected"
        elif next(g.objects(report, VREP.grounded)).toPython() is False:
            outcome = "rejected"
        else:
            raise ValueError(f"{f.name}: no outcome in its report")
        declarations = next(g.objects(report, VREP.declarations), None)
        pair = [next(g.objects(report, p), None)
                for p in (VREP.referenceConstraint, VREP.comparedConstraint)]
        conflicts = []
        for c in g.subjects(RDF.type, ODRL.Constraint):
            op = local(next(g.objects(c, ODRL.operator)))
            for lo in g.objects(c, ODRL.leftOperand):
                if beyond(lo, op):
                    conflicts.append((local(lo), op))
        out.append({
            "id": f.stem,
            "outcome": outcome,
            "ill_sorted": (report, VREP.wellSorted, Literal(False)) in g,
            "read_against": {local(o).removesuffix("-report")
                             for o in g.objects(report, VREP.readAgainst)},
            "note_conflicts": conflicts,
            "binding": local(next(g.objects(report, VREP.binding))),
            "declarations": str(declarations) if declarations else "",
            "operators": {local(o) for o in g.objects(None, ODRL.operator)},
            "connectives": {c for c in ("or", "xone", "and", "andSequence")
                            if any(True for _ in g.subject_objects(ODRL[c]))},
            "constraints": tuple(constraint_term(g, c) for c in pair
                                 if c is not None),
        })
    return out


def left_operand(profile: Path, binding: str) -> str:
    """The binding's left operand, as the case files write it."""
    g = Graph().parse(profile, format="turtle")
    for b, o in g.subject_objects(BIND.leftOperand):
        if local(b) == binding:
            return ("odrl:" if str(o).startswith(str(ODRL))
                    else "dpv-odrl:") + local(o)
    return ""


def rows(root: Path):
    cases = cases_by_binding(root / "cases")
    tests = read_cases(root / "cases")
    out = []
    for label, tag, sort, binding in BINDINGS:
        outcomes = Counter(c["outcome"] for c in tests
                           if c["binding"] == binding)
        profile = root / "problems" / "resources" / f"profile-{tag}.ttl"
        out.append({
            "operand":  left_operand(profile, binding),
            "outcomes": outcomes,
            "label":    label,
            "sort":     sort,
            "concepts": count_concepts(root / "problems" / "resources" / f"{tag}.ttl"),
            "order":    count_order(root / "problems" / "axioms" / AXIOMS[tag]),
            "cases":    cases.get(binding, 0),
            "reads":    profile_reads(
                            root / "problems" / "resources" / f"profile-{tag}.ttl"),
            "binding":  binding,
        })
    return out


def suite_problems(rs, totals) -> list:
    """Why the figures do not add up, or an empty list when they do."""
    out = []
    n = sum(r["cases"] for r in rs)
    if n != totals["files"]:
        out.append(f"the rows sum to {n} cases but there are "
                   f"{totals['files']} case files")
    rowed = {r["binding"] for r in rs}
    for b in sorted(set(totals["cited"]) - rowed):
        out.append(f"cases cite {b}, which has no row in BINDINGS")
    for b in sorted(rowed - set(totals["cited"])):
        out.append(f"BINDINGS has a row for {b}, which no case cites")
    classes = (totals["compatible"] + totals["incompatible"]
               + totals["unknown"] + totals["rejected"] + totals["accepted"])
    if classes != totals["files"]:
        out.append(f"definite + Unknown + rejected + accepted is {classes}, "
                   f"not {totals['files']}: some case is in no class or two")
    for r in rs:
        if r["concepts"] < 0 or r["order"] < 0:
            out.append(f"{r['label']}: resource or axiom file not found")
        o = r["outcomes"]
        if sum(o.values()) != r["cases"]:
            out.append(f"{r['label']}: C, I, U, R and A sum to "
                       f"{sum(o.values())}, not its {r['cases']} test cases")
    return out


RESULTS = Path("results")
PROVER = {"vampire": "Vampire", "z3": "Z3"}


# What each of a case's two queries asks.
CHECK_IN_WORDS = {"1": "a use that meets the policies",
                  "2": "no use that meets the policies"}


def read_timing_file(path: Path):
    """(header, rows) of one run."""
    header, body = {}, []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            key, sep, value = line[1:].strip().partition(": ")
            if sep:
                header[key] = value
        elif line.strip():
            body.append(line)
    return header, list(csv.DictReader(body))


def read_timings(results: Path):
    """Each run time_queries.py wrote, as (path, header, rows), in run order."""
    number = lambda p: int(re.search(r"run(\d+)", p.name).group(1))
    return [(p, *read_timing_file(p))
            for p in sorted(results.glob("timings-run*.csv"), key=number)]


def timing_problems(timings, verdict_dir: Path) -> list:
    """Why the runs do not fit the suite, or an empty list."""
    if not timings:
        return ["no timing runs in results/: run generators/time_queries.py"]
    out = []
    if len(timings) < 3:
        out.append(f"{len(timings)} timing run(s): suiteTime leaves out the "
                   f"fastest and the slowest, so it needs at least three")
    want = {(q.stem, "vampire") for q in verdict_dir.glob("*-[12].p")} \
        | {(q.stem, "z3") for q in verdict_dir.glob("*-[12].smt2")}
    for path, header, rows in timings:
        out += [f"{path.name} has no {k} line in its header"
                for k in ("vampire", "z3", "cpu", "ram", "os", "date", "limit")
                if k not in header]
        have = [(r["query"], r["prover"]) for r in rows]
        if len(have) != len(set(have)):
            out.append(f"{path.name} times a query twice")
        for what, runs in (("has no time for", want - set(have)),
                           ("times what is not a query of the suite:",
                            set(have) - want)):
            if runs:
                shown = ", ".join(f"{q} under {PROVER.get(p, p)}"
                                  for q, p in sorted(runs)[:4])
                more = f" and {len(runs) - 4} more" if len(runs) > 4 else ""
                out.append(f"{path.name} {what} {shown}{more}: "
                           f"run generators/time_queries.py")
    for key in ("vampire", "z3", "cpu", "limit"):
        if len({header.get(key) for _, header, _ in timings}) > 1:
            out.append(f"the timing runs differ in {key}")
    return out


def median(values) -> float:
    return statistics.median(values)


def percentile(values, q: int) -> float:
    """Nearest rank: the smallest value with q percent of them at or below."""
    ordered = sorted(values)
    return ordered[math.ceil(q / 100 * len(ordered)) - 1]


def trimmed_mean(totals) -> float:
    """The mean of the run totals without the fastest and the slowest run."""
    ordered = sorted(totals)
    return statistics.fmean(ordered[1:-1])


def time_macros(timings) -> list:
    """The macros of the timing pass, from its runs."""
    header = timings[0][1]
    totals = [sum(float(r["seconds"]) for r in rows) for _, _, rows in timings]
    per_check = {}
    for _, _, rows in timings:
        for r in rows:
            per_check.setdefault((r["query"], r["prover"]), []).append(
                float(r["seconds"]))
    medians = {check: median(s) for check, s in per_check.items()}
    query, prover = max(medians, key=medians.get)
    # "Intel(R) Core(TM) Ultra 7 165U, 14 logical cores" -> "Intel Core Ultra 7 165U"
    cpu = header["cpu"].split(", ")[0]
    cpu = re.sub(r"\((R|TM)\)|\bCPU\b|\bProcessor\b|@.*", "", cpu)
    cpu = " ".join(cpu.split())

    def version(line, pattern):
        m = re.search(pattern, line)
        return m.group(1) if m else line

    return [
        ("suiteRuns",     str(len(timings))),
        ("suiteTime",     f"{trimmed_mean(totals):.1f}"),
        ("suiteTimeMedian", f"{median(medians.values()):.2f}"),
        ("suiteTimePninetyfive", f"{percentile(medians.values(), 95):.2f}"),
        ("suiteSlowest",  f"{query.rsplit('-', 1)[0]} ({PROVER[prover]}, "
                          f"{medians[(query, prover)]:.1f} s)"),
        ("suiteSlowestCheck", CHECK_IN_WORDS[query.rsplit("-", 1)[1]]),
        ("suiteLimit",    header["limit"]),
        ("suiteHardware", f"{cpu}, {header['ram']} RAM"),
        ("suiteOS",       header.get("os", "").split(", ")[0]),
        ("suiteVampire",  version(header["vampire"], r"Vampire (\S+)")),
        ("suiteZthree",   version(header["z3"], r"version (\S+)")),
    ]


def tex_escape(s: str) -> str:
    for ch in "\\&%$#_{}":
        s = s.replace(ch, "\\" + ch)
    return s


def sort_of_binding() -> dict:
    return {binding: sort for _, _, sort, binding in BINDINGS}


def left_operand_table(rs) -> list:
    """One row per left operand, in the order of LEFT_OPERANDS: its sort and
    its test cases, over the bindings that read it.  A left operand that the
    list does not hold, or one that two bindings read at two sorts, has no row
    and stops the table."""
    merged = {}
    for r in rs:
        operand = r["operand"]
        if operand not in LEFT_OPERANDS:
            raise ValueError(f"left operand {operand!r} is not in LEFT_OPERANDS")
        sort, cases = merged.get(operand, (r["sort"], 0))
        if sort != r["sort"]:
            raise ValueError(f"left operand {operand} is read at two sorts, "
                             f"{sort} and {r['sort']}")
        merged[operand] = (sort, cases + r["cases"])
    lines = [
        "\\newcommand{\\suiteLeftOperandTable}{%",
        "\\begin{tabular}{@{}llr@{}}",
        "\\toprule",
        "left operand & sort & test cases \\\\",
        "\\midrule",
    ]
    for operand in LEFT_OPERANDS:
        if operand in merged:
            sort, cases = merged[operand]
            lines.append(f"\\texttt{{{tex_escape(operand)}}}"
                         f" & {SORT_NAME[sort]} & {cases} \\\\")
    lines += [
        "\\midrule",
        f"all left operands & & {sum(r['cases'] for r in rs)} \\\\",
        "\\bottomrule",
        "\\end{tabular}%",
        "}",
    ]
    return lines


def coverage_table(tests) -> list:
    """Operators by sorts.  An allowed cell holds the C/I/U counts of the test
    cases that use the operator at that sort; a cell the signature does not
    allow says rejected."""
    sorts = (NOM, TAX, MER)
    sort_of = sort_of_binding()
    lines = [
        "\\newcommand{\\suiteCoverageTable}{%",
        "\\begin{tabular}{lccc}",
        "\\hline",
        "operator & " + " & ".join(sorts) + " \\\\",
        "\\hline",
    ]
    for op, (admits, _) in SIGNATURE.items():
        cells = []
        for sort in sorts:
            if sort not in admits:
                cells.append("rejected")
                continue
            n = Counter(c["outcome"] for c in tests
                        if sort_of[c["binding"]] == sort and op in c["operators"])
            cells.append(f"{n['C']}/{n['I']}/{n['U']}")
        lines.append(f"{op} & " + " & ".join(cells) + " \\\\")
    lines += ["\\hline", "\\end{tabular}%", "}"]
    return lines


def read_declarations(background: Path) -> dict:
    """Each set of declarations by IRI: what it states, as (members, disjoint).
    Every pair of members is declared distinct; a disjoint pair is unordered."""
    out = {}
    for path in sorted(background.glob("*.ttl")):
        d = declarations.load(path)
        out[d.iri] = (set(d.members), {frozenset(p) for p in d.disjoint})
    return out


def contains(larger, smaller) -> bool:
    """Whether every statement of one set is a statement of the other.

    A set states the distinctness of every pair of its members, so it holds
    another's pairs when it holds that set's members.  A disjointness and a
    distinctness are different statements, and neither is the other's."""
    (big_m, big_d), (small_m, small_d) = larger, smaller
    return (len(small_m) < 2 or small_m <= big_m) and small_d <= big_d


def declaration_pairs(tests, sets) -> tuple:
    """(contained, neither, same): the test cases with the same policies and the
    same binding, compared two at a time by their declarations.

        contained   (smaller, larger): the declarations of one contain the
                    declarations of the other
        neither     (a, b): neither contains the other
        same        (a, b): the same declarations, so the same inputs twice
    """
    groups = {}
    for c in tests:
        if c["constraints"]:
            key = (c["binding"], tuple(sorted(c["constraints"], key=repr)))
            groups.setdefault(key, []).append(c)
    contained, neither, same = [], [], []
    for group in groups.values():
        for i, a in enumerate(group):
            for b in group[i + 1:]:
                da, db = sets[a["declarations"]], sets[b["declarations"]]
                if da == db:
                    same.append((a, b))
                elif contains(db, da):
                    contained.append((a, b))
                elif contains(da, db):
                    contained.append((b, a))
                else:
                    neither.append((a, b))
    by_id = lambda pair: (pair[0]["id"], pair[1]["id"])
    return (sorted(contained, key=by_id), sorted(neither, key=by_id),
            sorted(same, key=by_id))


def moved_and_reversed(contained) -> tuple:
    """(moved, reversed) over the pairs.  More declarations may take an Unknown
    to a verdict, which is moved.  A verdict under the smaller set that does not
    stand under the larger one is reversed, and adding statements cannot do it."""
    moved = [(a, b) for a, b in contained
             if a["outcome"] == "U" and b["outcome"] != "U"]
    back = [(a, b) for a, b in contained
            if a["outcome"] != "U" and b["outcome"] != a["outcome"]]
    return moved, back


def pair_names(pairs) -> str:
    return ", ".join(f"{a['id']}/{b['id']}" for a, b in pairs) or "none"


CLOSED_WORLD = Path("results") / "closed-world.csv"
CHALLENGES_JSON = Path("results") / "challenges.json"

# The paper's running example comes first when a row holds one of its cases.
RUNNING_EXAMPLE = ("KGC310", "KGC302", "KGC371", "KGC370")
CONSTRAINT_FORMS = {"or", "xone", "isAnyOf", "isAllOf", "isNoneOf"}
BINDING_CHOICE = {"b-spatial-dpvloc-juris", "b-language-bcp47-primary"}

# The seven challenges, in the paper's order and with its names.
CHALLENGES = (ORDER_IN_RESOURCE, UNSTATED_DISTINCTNESS, UNSTATED_ORDER,
              DECLARATIONS, CHOICE_OF_BINDING, ILL_FORMED, COMBINED) = (
    "Order in the resource", "Unstated distinctness", "Unstated order",
    "Declarations", "Choice of binding", "Ill-formed constraints",
    "Combined constraints")

# One module of problem data per resource family, as catalogue.py reads them.
PROBLEM_MODULES = ("motivating", "geonames", "dpv", "dpvloc", "filetype",
                   "consent", "tom", "bcp47", "wellsorted")

# The macro that carries each challenge's count, in the order of CHALLENGES.
CHALLENGE_MACRO = {
    ORDER_IN_RESOURCE: "suiteChallengeOrder",
    UNSTATED_DISTINCTNESS: "suiteChallengeDistinctness",
    UNSTATED_ORDER: "suiteChallengeUnstatedOrder",
    DECLARATIONS: "suiteChallengeDeclarations",
    CHOICE_OF_BINDING: "suiteChallengeBinding",
    ILL_FORMED: "suiteChallengeIllFormed",
    COMBINED: "suiteChallengeCombined",
}

# The authored expected premises are written in words.  A premise of the
# resource is an order statement of it.  A premise of the declarations is a
# distinctness statement or a disjointness statement.
_ORDER_PREMISE = re.compile(
    r"\b(below|lies within|is within|is a member of|order statements?)\b")
_DISTINCT_PREMISE = re.compile(r"\bdistinct\b")
_DISJOINT_PREMISE = re.compile(r"\bdisjoint\b|\bnothing lies within both\b")
# What an Unknown test case leaves open, in its authored "open" field.
OPEN = ("order", "distinctness", "identity")


def read_closed_world(path: Path):
    """Each test case's row of results/closed-world.csv, or None."""
    if not path.exists():
        return None
    with path.open(encoding="utf-8", newline="") as f:
        return {r["case"]: r for r in csv.DictReader(f)}


def cited(certificates: Path, cid: str) -> list:
    """(source, statement) for each premise the case's proof cites."""
    path = certificates / f"{cid}-observed.ttl"
    if not path.exists():
        return []
    return re.findall(r'vrep:premiseSource vrep:(\w+) ;\s*'
                      r'vrep:formulaName "([^"]+)"',
                      path.read_text(encoding="utf-8"))


def cites_order(premises) -> bool:
    """An order statement of the resource.  Identity is written as two order
    statements named _same_, and is not counted."""
    return any(src == "fromResource" and "_same_" not in name
               for src, name in premises)


def cites_distinctness(premises) -> bool:
    return any(name.startswith("bg_dist_") for _, name in premises)


# --- the authored classification ------------------------------------------

def authored_problems() -> dict:
    """Test case ID -> its problem data, as the generators read it."""
    out = {}
    for m in PROBLEM_MODULES:
        for p in importlib.import_module("problem_data_" + m).PROBLEMS:
            out[p["id"]] = p
    return out


def authored_premises(p) -> list:
    """(source, text) of a definite test case's authored expected premises."""
    return [(src, text) for src, text in p["certificate"].get("premises") or []]


def authored_states_order(p) -> bool:
    """Whether the authored expected premises hold an order statement of the
    resource."""
    return any(src == "fromResource" and _ORDER_PREMISE.search(text)
               for src, text in authored_premises(p))


def authored_states_distinctness(p) -> bool:
    """Whether the authored expected premises hold a distinctness statement of
    the declarations, as against a disjointness statement."""
    return any(src == "fromDeclarations" and _DISTINCT_PREMISE.search(text)
               for src, text in authored_premises(p))


def authored_problems_in(tests, problems) -> list:
    """Why the authored data cannot classify these test cases, or []."""
    out = []
    for c in tests:
        p, outcome = problems.get(c["id"]), c["outcome"]
        if p is None:
            out.append(f"{c['id']}: no problem data")
            continue
        if outcome == "U":
            if p.get("open") not in OPEN:
                out.append(f"{c['id']}: Unknown, and its problem data have no "
                           f"open statement ({p.get('open')!r})")
        elif "open" in p:
            out.append(f"{c['id']}: {outcome}, and its problem data have an "
                       f"open statement")
        if outcome in ("C", "I"):
            for src, text in authored_premises(p):
                if src == "fromResource" and not _ORDER_PREMISE.search(text):
                    out.append(f"{c['id']}: premise of the resource not read as "
                               f"an order statement: {text!r}")
                if src == "fromDeclarations" and not (
                        _DISTINCT_PREMISE.search(text)
                        or _DISJOINT_PREMISE.search(text)):
                    out.append(f"{c['id']}: premise of the declarations not read "
                               f"as distinctness or disjointness: {text!r}")
    return out


def challenges(tests, problems) -> list:
    """(name, its test cases), per challenge, from the authored data.

    A test case may fall under several."""
    definite = ("C", "I")

    def order(c):
        return c["outcome"] in definite and authored_states_order(problems[c["id"]])

    def unstated_distinctness(c):
        p = problems[c["id"]]
        return (c["outcome"] == "U" and p["open"] in ("distinctness", "identity")) \
            or (c["outcome"] in definite and authored_states_distinctness(p))

    def unstated_order(c):
        return c["outcome"] == "U" and problems[c["id"]]["open"] == "order"

    rules = (
        (ORDER_IN_RESOURCE, order),
        (UNSTATED_DISTINCTNESS, unstated_distinctness),
        (UNSTATED_ORDER, unstated_order),
        (DECLARATIONS, declares),
        (CHOICE_OF_BINDING, lambda c: c["binding"] in BINDING_CHOICE),
        (ILL_FORMED, lambda c: c["outcome"] in ("rejected", "control")),
        (COMBINED, lambda c: bool((c["operators"] | c["connectives"])
                                  & CONSTRAINT_FORMS)),
    )
    return [(name, [c for c in tests if rule(c)]) for name, rule in rules]


def declares(c) -> bool:
    return bool(c["declarations"]) and not c["declarations"].endswith("/empty")


# --- the check: the same challenges from proofs and the closed world ------

def derived_challenges(tests, closed, certificates: Path) -> list:
    """(name, its test cases), per challenge, as the rules on proofs and on the
    closed world classify them.  The last four rules read the test case, so
    they are the same as in challenges()."""
    definite = ("C", "I")

    def kind(c):
        return closed[c["id"]]["kind"]

    def proof(c):
        return cited(certificates, c["id"])

    rules = (
        (ORDER_IN_RESOURCE,
         lambda c: c["outcome"] in definite and cites_order(proof(c))),
        (UNSTATED_DISTINCTNESS,
         lambda c: (c["outcome"] == "U" and kind(c) in ("distinctness", "identity"))
         or (c["outcome"] in definite and cites_distinctness(proof(c)))),
        (UNSTATED_ORDER,
         lambda c: c["outcome"] == "U" and kind(c) == "order"),
        (DECLARATIONS, declares),
        (CHOICE_OF_BINDING, lambda c: c["binding"] in BINDING_CHOICE),
        (ILL_FORMED, lambda c: c["outcome"] in ("rejected", "control")),
        (COMBINED, lambda c: bool((c["operators"] | c["connectives"])
                                  & CONSTRAINT_FORMS)),
    )
    return [(name, [c for c in tests if rule(c)]) for name, rule in rules]


def challenge_check(authored, derived) -> list:
    """Per challenge, the members of each classification and what differs."""
    out = []
    for (name, a), (name2, d) in zip(authored, derived):
        assert name == name2
        ids_a, ids_d = [c["id"] for c in a], [c["id"] for c in d]
        out.append({
            "challenge": name,
            "authored": ids_a,
            "derived": ids_d,
            "authored_only": sorted(set(ids_a) - set(ids_d)),
            "derived_only": sorted(set(ids_d) - set(ids_a)),
        })
    return out


def example_of(name, members) -> str:
    """The case a row of the challenge table shows: the running example when
    the row holds one of its cases, else the first case with a verdict.  The
    input checks give no verdict, so the row of the ill-formed constraints
    shows the first rejected case."""
    want = ("rejected",) if name == ILL_FORMED else ("C", "I", "U")
    ids = [c["id"] for c in members if c["outcome"] in want]
    for cid in RUNNING_EXAMPLE:
        if cid in ids:
            return cid
    return ids[0] if ids else "none"


def challenge_table(rows) -> list:
    """Rows of challenges, in booktabs; columns sum to the test cases."""
    lines = [
        "\\newcommand{\\suiteChallengeTable}{%",
        "\\begin{tabular}{@{}lrrrrrrl@{}}",
        "\\toprule",
        "challenge & test cases & C & I & U & R & A & example \\\\",
        "\\midrule",
    ]
    for name, members in rows:
        n = Counter(c["outcome"] for c in members)
        lines.append(f"{name} & {len(members)} & {n['C']} & {n['I']}"
                     f" & {n['U']} & {n['rejected']} & {n['control']}"
                     f" & {example_of(name, members)} \\\\")
    lines += ["\\bottomrule", "\\end{tabular}%", "}"]
    return lines


def challenge_cw_table(rows, closed) -> list:
    """The same rows, and how many expected outcomes the closed world keeps."""
    lines = [
        "\\newcommand{\\suiteChallengeCWTable}{%",
        "\\begin{tabular}{lrr}",
        "\\hline",
        "challenge & test cases & reproduced \\\\",
        "\\hline",
    ]
    for name, members in rows:
        # The closed-world checker keeps the input checks, so it reproduces the
        # ill-formed constraints by construction.
        if name == ILL_FORMED:
            continue
        same = sum(1 for c in members if closed[c["id"]]["reproduced"] == "yes")
        lines.append(f"{name} & {len(members)} & {same} \\\\")
    lines += ["\\hline", "\\end{tabular}%", "}"]
    return lines


def under_no_challenge(rows, tests) -> list:
    inside = {c["id"] for _, members in rows for c in members}
    return [c for c in tests if c["id"] not in inside]


def plain_term(term) -> str:
    head, rest = term
    if head in ("or", "xone", "and", "andSequence"):
        return f"{head}(" + ", ".join(plain_term(m) for m in rest) + ")"
    return f"{head} " + " ".join(local(v) for v in rest)


def print_challenges(rows, tests) -> None:
    for name, members in rows:
        print(f"{name}: {len(members)}: "
              + " ".join(c["id"] for c in members))
    outside = under_no_challenge(rows, tests)
    print(f"\nunder no challenge: {len(outside)}")
    for c in outside:
        print(f"  {c['id']}  {c['outcome']}  "
              + " against ".join(plain_term(t) for t in c["constraints"]))


def write_challenge_check(path: Path, check) -> None:
    """results/challenges.json: the two classifications, side by side."""
    path.write_text(json.dumps({
        "about": "Written by generators/table_data.py. Per challenge: the test "
                 "cases the authored data place in it (problem_data_*.py), the "
                 "test cases the rules on proofs and on the closed world place "
                 "in it, and the IDs only one of them has.",
        "challenges": check,
        "differences": sum(len(c["authored_only"]) + len(c["derived_only"])
                           for c in check),
    }, indent=2) + "\n", encoding="utf-8")


def print_challenge_check(check) -> None:
    """The differences, if any, for a reader of the run."""
    for c in check:
        if c["authored_only"] or c["derived_only"]:
            print(f"challenge {c['challenge']}: authored {len(c['authored'])}, "
                  f"derived {len(c['derived'])}; only authored: "
                  f"{' '.join(c['authored_only']) or 'none'}; only derived: "
                  f"{' '.join(c['derived_only']) or 'none'}")
    if not any(c["authored_only"] or c["derived_only"] for c in check):
        print("challenges: the authored and the derived classification agree")


def closed_world_problems(closed, tests) -> list:
    if closed is None:
        return [f"{CLOSED_WORLD} not found: run generators/closed_world.py"]
    out = []
    have, want = set(closed), {c["id"] for c in tests}
    if have != want:
        out.append(f"{CLOSED_WORLD} does not cover the test cases: "
                   + ", ".join(sorted(have ^ want)[:4]))
    moved = Counter(r["closed_world"] for r in closed.values()
                    if r["expected"] == "U")
    if set(moved) - {"C", "I"}:
        out.append(f"{CLOSED_WORLD}: an Unknown test case has no closed-world "
                   f"verdict")
    for c in tests:
        row = closed.get(c["id"])
        if row and c["outcome"] != "U" and row["reproduced"] != "yes":
            out.append(f"{CLOSED_WORLD}: {c['id']} is {c['outcome']}, and the "
                       f"closed world gives {row['closed_world']}")
        if row and row["expected"] != c["outcome"]:
            out.append(f"{CLOSED_WORLD}: {c['id']} expected {row['expected']}, "
                       f"its case file says {c['outcome']}")
        if row and c["outcome"] == "U" and row["kind"] not in (
                "distinctness", "identity", "order"):
            out.append(f"{CLOSED_WORLD}: {c['id']} has no kind")
    return out


PROOF_CHECK = RESULTS / "proof-check.json"
TWO_PROVERS = RESULTS / "two-provers.json"
END_TO_END = RESULTS / "end-to-end.json"


def read_outputs(root: Path) -> dict:
    """The JSON files the proof checker, the two-provers stage and the
    end-to-end test write.  A file that is not there is None."""
    out = {}
    for key, rel in (("proof", PROOF_CHECK), ("provers", TWO_PROVERS),
                     ("e2e", END_TO_END)):
        path = root / rel
        out[key] = (json.loads(path.read_text(encoding="utf-8"))
                    if path.exists() else None)
    return out


def coverage_cells(tests) -> tuple:
    """(admitted, excluded): the cells of the grid the case files fill.  An
    admitted cell has a test case with a verdict, an excluded one a test case
    rejected as ill sorted for that operator at that sort."""
    sort_of = sort_of_binding()
    admitted = excluded = 0
    for op, (admits, _) in SIGNATURE.items():
        for sort in (NOM, TAX, MER):
            at = [c for c in tests
                  if sort_of[c["binding"]] == sort and op in c["operators"]]
            if sort in admits:
                admitted += any(c["outcome"] in ("C", "I", "U") for c in at)
            else:
                excluded += any(c["ill_sorted"] for c in at)
    return admitted, excluded


def read_against_links(tests) -> set:
    """Every read-against link, once, whichever case states it."""
    return {frozenset((c["id"], other)) for c in tests
            for other in c["read_against"]}


def note_conflicts(tests) -> tuple:
    """(constraints in test cases with a verdict, rejected test cases): the
    constraints whose operator the DPV-ODRL notes do not list."""
    verdict = sum(len(c["note_conflicts"]) for c in tests
                  if c["outcome"] in ("C", "I", "U"))
    rejected = [c["id"] for c in tests
                if c["outcome"] == "rejected" and c["note_conflicts"]]
    return verdict, rejected


CITES = (("constraints and order axioms only", False, False),
         ("statements of the resource", True, False),
         ("declarations", False, True),
         ("statements of the resource and declarations", True, True))


def cites_counts(tests, certificates: Path) -> list:
    """(label, Compatible, Incompatible) for what each Vampire proof cites."""
    n = Counter()
    for c in tests:
        if c["outcome"] in ("C", "I"):
            sources = {src for src, _ in cited(certificates, c["id"])}
            n[("fromResource" in sources, "fromDeclarations" in sources,
               c["outcome"])] += 1
    return [(label, n[(res, decl, "C")], n[(res, decl, "I")])
            for label, res, decl in CITES]


def cites_table(rows) -> list:
    lines = [
        "\\newcommand{\\suiteCitesTable}{%",
        "\\begin{tabular}{lrrr}",
        "\\hline",
        "the proof cites & Compatible & Incompatible & total \\\\",
        "\\hline",
    ]
    for label, comp, inc in rows:
        lines.append(f"{label} & {comp} & {inc} & {comp + inc} \\\\")
    lines += ["\\hline",
              f"total & {sum(r[1] for r in rows)} & {sum(r[2] for r in rows)}"
              f" & {sum(r[1] + r[2] for r in rows)} \\\\",
              "\\hline", "\\end{tabular}%", "}"]
    return lines


def certificate_ids(certificates: Path) -> set:
    return {p.name.removesuffix("-observed.ttl")
            for p in certificates.glob("*-observed.ttl")}


def output_problems(outputs, tests, certificates: Path) -> list:
    """Why the run outputs do not fit the case files, or an empty list."""
    out = [f"{rel} not found: run full-run.sh"
           for key, rel in (("proof", PROOF_CHECK), ("provers", TWO_PROVERS),
                            ("e2e", END_TO_END)) if outputs[key] is None]
    definite = {c["id"] for c in tests if c["outcome"] in ("C", "I")}
    have = certificate_ids(certificates)
    for cid in sorted(definite - have):
        out.append(f"{cid} has a definite verdict and no observed certificate")
    for cid in sorted(have - definite):
        out.append(f"{cid} has an observed certificate and no definite verdict")
    if outputs["proof"] is not None:
        s = outputs["proof"]["summary"]
        checked = (s.get("FULLY_CHECKED", 0) + s.get("PARTIALLY_CHECKED", 0)
                   + s.get("REJECTED", 0))
        if checked != len(definite):
            out.append(f"{PROOF_CHECK} checked {checked} proofs, and "
                       f"{len(definite)} verdicts are definite")
        if set(s) - {"FULLY_CHECKED", "PARTIALLY_CHECKED", "REJECTED",
                     "SATISFIABLE"}:
            out.append(f"{PROOF_CHECK}: a query got no status: {s}")
    if outputs["provers"] is not None:
        v = outputs["provers"]
        if v["refutations"] != len(definite):
            out.append(f"{TWO_PROVERS} has {v['refutations']} refutations, and "
                       f"{len(definite)} verdicts are definite")
        if v["provenance_agree"] + len(v["provenance_differ"]) != v["refutations"]:
            out.append(f"{TWO_PROVERS}: agree and differ do not sum to the "
                       f"refutations")
        if v["status_disagreement"]:
            out.append(f"{TWO_PROVERS}: the provers disagree on "
                       + ", ".join(v["status_disagreement"]))
    if outputs["e2e"] is not None and outputs["e2e"]["disagreements"]:
        out.append(f"{END_TO_END}: the pipeline and the definitions disagree "
                   f"on {outputs['e2e']['disagreements']} problems")
    admitted, excluded = coverage_cells(tests)
    if admitted + excluded != len(SIGNATURE) * 3:
        out.append(f"the case files fill {admitted} admitted and {excluded} "
                   f"excluded cells of {len(SIGNATURE) * 3}")
    links = read_against_links(tests)
    stated = sum(len(c["read_against"]) for c in tests)
    if stated != 2 * len(links):
        out.append(f"{stated} read-against statements for {len(links)} links: "
                   f"a link is not stated from both sides")
    if sum(a + b for _, a, b in cites_counts(tests, certificates)) != len(definite):
        out.append("the proofs cited do not sum to the definite verdicts")
    return out


def scalar_macros(rs, totals, timings, tests, closed, certificates,
                  outputs, sets, rows) -> list:
    """Every scalar macro as (name, value), in the order of suite-numbers.tex.
    Both suite-numbers.tex and NUMBERS.md are written from this list.  rows is
    the authored classification, per challenge."""
    admitted, excluded = coverage_cells(tests)
    conflicts, _ = note_conflicts(tests)
    checked = outputs["proof"]["summary"]
    contained, _, _ = declaration_pairs(tests, sets)
    moved, back = moved_and_reversed(contained)
    closed_unknown = Counter(r["closed_world"] for r in closed.values()
                             if r["expected"] == "U")
    macros = [
        ("suiteCases",        totals["files"]),
        ("suiteQueries",      totals["queries"]),
        ("suiteDefinite",     totals["compatible"] + totals["incompatible"]),
        ("suiteCompatible",   totals["compatible"]),
        ("suiteIncompatible", totals["incompatible"]),
        ("suiteUnknown",      totals["unknown"]),
        ("suiteRejected",     totals["rejected"]),
        ("suiteIllSorted",    totals["ill_sorted"]),
        ("suiteUngrounded",   totals["ungrounded"]),
        ("suiteBindings",     len(rs)),
        ("suiteControls",        totals["accepted"]),
        ("suiteCellsAdmitted",   admitted),
        ("suiteCellsExcluded",   excluded),
        ("suiteNoteConflicts",   conflicts),
        ("suiteCertificates",    len(certificate_ids(certificates))),
        ("suiteFullyChecked",    checked.get("FULLY_CHECKED", 0)),
        ("suitePartlyChecked",   checked.get("PARTIALLY_CHECKED", 0)),
        ("suiteProofRejected",   checked.get("REJECTED", 0)),
        ("suiteProvenanceAgree", outputs["provers"]["provenance_agree"]),
        ("suiteEtoEProblems",    outputs["e2e"]["problems"]),
        ("suiteEtoEDisagree",    outputs["e2e"]["disagreements"]),
        ("suiteReadAgainst",     len(read_against_links(tests))),
        ("suiteEtoERandom",      outputs["e2e"]["random"]),
        ("suiteEtoEFixed",       outputs["e2e"]["fixed"]),
    ]
    macros += [(CHALLENGE_MACRO[name], len(members)) for name, members in rows]
    macros += [
        ("suiteCWToCompatible",      closed_unknown["C"]),
        ("suiteCWToIncompatible",    closed_unknown["I"]),
        ("suiteReadAgainstDecl",     len(contained)),
        ("suiteReadAgainstMoved",    len(moved)),
        ("suiteReadAgainstReversed", len(back)),
    ]
    return macros + time_macros(timings)


# NUMBERS.md: what each scalar macro counts, in the terms of GLOSSARY.md, and
# the files it is computed from.  It holds no value: the values come from
# scalar_macros.
_CASES = "`cases/*.ttl`"
_CHECKS = "`problems/verdict/*.p`"
_PROOFS = "`certificates/`"
_PROOF_CHECK = "`results/proof-check.json`"
_TWO_PROVERS = "`results/two-provers.json`"
_END_TO_END = "`results/end-to-end.json`"
_CLOSED = "`results/closed-world.csv`"
_AUTHORED = "`generators/problem_data_*.py`"
_DECLARED = "`problems/background/*.ttl`"
_TIMINGS = "`results/timings-run*.csv`"
NUMBER_LABELS = {
    "suiteCases": ("Test cases", _CASES),
    "suiteQueries": ("Checks (ii) and (iii) of all test cases", _CHECKS),
    "suiteDefinite": ("Test cases with the verdict Compatible or Incompatible",
                      _CASES),
    "suiteCompatible": ("Test cases with the verdict Compatible", _CASES),
    "suiteIncompatible": ("Test cases with the verdict Incompatible", _CASES),
    "suiteUnknown": ("Test cases with the verdict Unknown", _CASES),
    "suiteRejected": ("Rejected test cases", _CASES),
    "suiteIllSorted": ("Test cases rejected by the well-sortedness check",
                       _CASES),
    "suiteUngrounded": ("Test cases rejected because a value names no concept",
                        _CASES),
    "suiteBindings": ("Bindings",
                      f"{_CASES}, `problems/resources/profile-*.ttl`"),
    "suiteControls": ("Test cases accepted by the well-sortedness check, "
                      "without a verdict", _CASES),
    "suiteCellsAdmitted": ("Pairs of operator and sort that well-sortedness "
                           "allows and a test case with a verdict uses",
                           _CASES),
    "suiteCellsExcluded": ("Pairs of operator and sort that well-sortedness "
                           "does not allow and a rejected test case uses",
                           _CASES),
    "suiteNoteConflicts": ("Constraints, in test cases with a verdict, whose "
                           "operator the usage note of the DPV-ODRL left "
                           "operand does not list",
                           f"{_CASES}, `generators/operator_notes.py`"),
    "suiteCertificates": ("Test cases with a proof", _PROOFS),
    "suiteFullyChecked": ("Vampire proofs in which the proof checker confirms "
                          "every step", _PROOF_CHECK),
    "suitePartlyChecked": ("Vampire proofs in which the proof checker confirms "
                           "every step it supports, and some steps are not "
                           "supported", _PROOF_CHECK),
    "suiteProofRejected": ("Vampire proofs that the proof checker rejects",
                           _PROOF_CHECK),
    "suiteProvenanceAgree": ("Test cases in which the proofs of Vampire and Z3 "
                             "use the same number of statements of the "
                             "resource, declarations and formulas W",
                             _TWO_PROVERS),
    "suiteEtoEProblems": ("Generated inputs of the end-to-end test",
                          _END_TO_END),
    "suiteEtoEDisagree": ("Generated inputs on which a prover and the "
                          "definitions give different verdicts", _END_TO_END),
    "suiteReadAgainst": ("Pairs of test cases that the reports compare with "
                         "each other", _CASES),
    "suiteEtoERandom": ("Random inputs of the end-to-end test", _END_TO_END),
    "suiteEtoEFixed": ("Fixed inputs of the end-to-end test", _END_TO_END),
    "suiteChallengeOrder": ("Choke point: order in the resource", _AUTHORED),
    "suiteChallengeDistinctness": ("Choke point: unstated distinctness",
                                   _AUTHORED),
    "suiteChallengeUnstatedOrder": ("Choke point: unstated order", _AUTHORED),
    "suiteChallengeDeclarations": ("Choke point: declarations", _CASES),
    "suiteChallengeBinding": ("Choke point: choice of binding", _CASES),
    "suiteChallengeIllFormed": ("Choke point: ill-formed constraints", _CASES),
    "suiteChallengeCombined": ("Choke point: combined constraints", _CASES),
    "suiteCWToCompatible": ("Test cases with the verdict Unknown that are "
                            "Compatible in the closed world", _CLOSED),
    "suiteCWToIncompatible": ("Test cases with the verdict Unknown that are "
                              "Incompatible in the closed world", _CLOSED),
    "suiteReadAgainstDecl": ("Pairs of test cases that differ only in added "
                             "declarations", f"{_CASES}, {_DECLARED}"),
    "suiteReadAgainstMoved": ("Pairs in which the added declarations change "
                              "Unknown to Compatible or Incompatible",
                              f"{_CASES}, {_DECLARED}"),
    "suiteReadAgainstReversed": ("Pairs in which the added declarations change "
                                 "a Compatible or Incompatible verdict",
                                 f"{_CASES}, {_DECLARED}"),
    "suiteRuns": ("Timing runs", _TIMINGS),
    "suiteTime": ("Time of all checks together, each under its prover, in "
                  "seconds: the mean of the runs without the fastest and the "
                  "slowest run", _TIMINGS),
    "suiteTimeMedian": ("Median time of one check under one prover, in seconds", _TIMINGS),
    "suiteTimePninetyfive": ("95th percentile of the time of one check under one "
                             "prover, in seconds", _TIMINGS),
    "suiteSlowest": ("Slowest check: test case, prover and time", _TIMINGS),
    "suiteSlowestCheck": ("What the slowest check asks", _TIMINGS),
    "suiteLimit": ("Time limit of one check under one prover, in seconds", _TIMINGS),
    "suiteHardware": ("Machine of the timing runs", _TIMINGS),
    "suiteOS": ("Operating system of the timing runs", _TIMINGS),
    "suiteVampire": ("Version of Vampire in the timing runs", _TIMINGS),
    "suiteZthree": ("Version of Z3 in the timing runs", _TIMINGS),
}


def label_problems(macros) -> list:
    """Why NUMBERS.md cannot list every macro once, or an empty list."""
    names = [name for name, _ in macros]
    return [f"{n} has no label in NUMBER_LABELS"
            for n in names if n not in NUMBER_LABELS] + \
        [f"NUMBER_LABELS has {n}, which is not a macro"
         for n in NUMBER_LABELS if n not in names]


def numbers_md(macros) -> str:
    """NUMBERS.md: one row per scalar macro of suite-numbers.tex."""
    cell = lambda s: str(s).replace("|", "\\|")
    lines = [
        "Generated by generators/table_data.py --numbers-md. Do not edit.",
        "",
        "# Numbers",
        "",
        "| Number | Value | Macro | Computed from |",
        "|---|---|---|---|",
    ]
    for name, value in macros:
        label, source = NUMBER_LABELS[name]
        lines.append(f"| {cell(label)} | {cell(value)} | `\\{name}` | {source} |")
    return "\n".join(lines) + "\n"


def suite_numbers_tex(rs, totals, timings, tests, closed, certificates,
                      outputs, sets, rows) -> str:
    """suite-numbers.tex: the macros and the tables.  rows is the authored
    classification, per challenge."""
    definite = totals["compatible"] + totals["incompatible"]
    lines = [
        "% suite-numbers.tex",
        "% Written by generators/table_data.py --suite-numbers. Do not edit.",
        f"% {totals['files']} cases = {definite} definite"
        f" + {totals['unknown']} Unknown + {totals['rejected']} rejected"
        f" + {totals['accepted']} accepted controls.",
        "% Rejected is ill sorted plus ungrounded.",
        "% Times: " + ", ".join(
            f"{path.as_posix().split('/')[-1]} of {head['date']}"
            for path, head, _ in timings) +
        f"; each query alone, one at a time, at most"
        f" {timings[0][1]['limit']} s.",
        "% suiteTime is the mean of the run totals (the sum of the times of every"
        " check) over the runs, without the fastest and the slowest run.",
    ]
    _, rejected_conflicts = note_conflicts(tests)
    lines.append(f"% suiteNoteConflicts counts constraints in test cases with a"
                 f" verdict. Rejected test cases hold"
                 f" {len(rejected_conflicts)} more: "
                 + ", ".join(rejected_conflicts) + ".")
    contained, neither, _ = declaration_pairs(tests, sets)
    moved, _ = moved_and_reversed(contained)
    lines.append("% suiteReadAgainstDecl: same policies, same binding, and the "
                 "declarations of the second contain those of the first: "
                 + pair_names(contained) + ".")
    lines.append("% suiteReadAgainstMoved: Unknown under the first, a verdict "
                 "under the second: " + pair_names(moved) + ".")
    lines.append("% Same policies and binding, neither set of declarations "
                 "contains the other, disjointness against distinctness: "
                 + pair_names(neither) + ".")
    lines += [f"\\newcommand{{\\{name}}}{{{tex_escape(str(value))}}}"
              for name, value in scalar_macros(
                  rs, totals, timings, tests, closed, certificates, outputs,
                  sets, rows)]
    outcome_total = Counter()
    for r in rs:
        outcome_total.update(r["outcomes"])
    lines.append("% suiteBindingsTable: a left operand without its odrl: or "
                 "dpv-odrl: prefix (Measure is dpv-odrl:TechnicalOrganisational"
                 "Measure); DPV Locations (geogr.) and (juris.) are geographic "
                 "and jurisdictional.")
    lines += [
        "\\newcommand{\\suiteBindingsTable}{%",
        "{\\setlength{\\tabcolsep}{2.5pt}%",
        "\\begin{tabular}{@{}lllrrrrrrrr@{}}",
        "\\toprule",
        "\\shortstack{left\\\\operand} & resource & sort & concepts"
        " & \\shortstack{order\\\\statements} & \\shortstack{test\\\\cases}"
        " & C & I & U & R & A \\\\",
        "\\midrule",
    ]
    for r in rs:
        o = r["outcomes"]
        lines.append(f"{tex_escape(short_operand(r['operand']))}"
                     f" & {tex_escape(short_label(r['label']))}"
                     f" & {r['sort']} & {r['concepts']} & {r['order']}"
                     f" & {r['cases']} & {o['C']} & {o['I']} & {o['U']}"
                     f" & {o['rejected']} & {o['control']} \\\\")
    lines += [
        "\\midrule",
        f"total & & & & & {sum(r['cases'] for r in rs)}"
        f" & {outcome_total['C']} & {outcome_total['I']}"
        f" & {outcome_total['U']} & {outcome_total['rejected']}"
        f" & {outcome_total['control']} \\\\",
        "\\bottomrule",
        "\\end{tabular}}%",
        "}",
    ]
    lines += left_operand_table(rs)
    lines += coverage_table(tests)
    lines += cites_table(cites_counts(tests, certificates))
    outside = under_no_challenge(rows, tests)
    lines.insert(6, "% Under no challenge: "
                 + (", ".join(c["id"] for c in outside) or "none") + ".")
    lines += challenge_table(rows)
    lines += challenge_cw_table(rows, closed)
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".", type=Path)
    ap.add_argument("--tex", action="store_true", help="table rows only")
    ap.add_argument("--macros", action="store_true",
                    help="\\newcommand lines for the results paragraph")
    ap.add_argument("--suite-numbers", nargs="?", const="suite-numbers.tex",
                    metavar="FILE",
                    help="write the macros and the bindings table "
                         "(default suite-numbers.tex, under --root)")
    ap.add_argument("--numbers-md", nargs="?", const="NUMBERS.md",
                    metavar="FILE",
                    help="write the scalar macros as a Markdown table "
                         "(default NUMBERS.md, under --root)")
    ap.add_argument("--timings", type=Path, default=None,
                    help="the directory of the timing runs (default results)")
    ap.add_argument("--challenges", action="store_true",
                    help="each challenge's test cases, and those under none")
    args = ap.parse_args()

    if args.challenges:
        tests = read_cases(args.root / "cases")
        closed = read_closed_world(args.root / CLOSED_WORLD)
        problems = closed_world_problems(closed, tests)
        if problems:
            print("\n".join(problems), file=sys.stderr)
            return 1
        authored = authored_problems()
        problems = authored_problems_in(tests, authored)
        if problems:
            print("\n".join(problems), file=sys.stderr)
            return 1
        classified = challenges(tests, authored)
        print_challenges(classified, tests)
        print()
        print_challenge_check(challenge_check(
            classified, derived_challenges(tests, closed,
                                           args.root / "certificates")))
        return 0

    rs = rows(args.root)
    totals = suite_totals(args.root / "cases",
                          args.root / "problems" / "verdict")

    if args.suite_numbers or args.numbers_md:
        timings = read_timings(args.timings or args.root / RESULTS)
        tests = read_cases(args.root / "cases")
        closed = read_closed_world(args.root / CLOSED_WORLD)
        problems = suite_problems(rs, totals) + timing_problems(
            timings, args.root / "problems" / "verdict") + \
            closed_world_problems(closed, tests)
        outputs = read_outputs(args.root)
        problems += output_problems(outputs, tests, args.root / "certificates")
        sets = read_declarations(args.root / "problems" / "background")
        contained, _, same = declaration_pairs(tests, sets)
        for a, b in same:
            problems.append(f"{a['id']} and {b['id']} have the same policies, "
                            f"binding and declarations")
        for a, b in moved_and_reversed(contained)[1]:
            problems.append(f"{a['id']} is {a['outcome']}, and {b['id']}, with "
                            f"more declarations, is {b['outcome']}: reversed")
        authored = authored_problems()
        problems += authored_problems_in(tests, authored)
        if not problems:
            classified = challenges(tests, authored)
            figures = (rs, totals, timings, tests, closed,
                       args.root / "certificates", outputs, sets, classified)
            macros = scalar_macros(*figures)
            problems += label_problems(macros)
        if problems:
            print("not written, the figures do not add up:", file=sys.stderr)
            for pr in problems:
                print(f"  {pr}", file=sys.stderr)
            return 1
        if args.suite_numbers:
            check = challenge_check(classified, derived_challenges(
                tests, closed, args.root / "certificates"))
            write_challenge_check(args.root / CHALLENGES_JSON, check)
            print_challenge_check(check)
            out = args.root / args.suite_numbers
            out.write_text(suite_numbers_tex(*figures), encoding="utf-8")
            print(f"wrote {out}: {totals['files']} cases, {len(rs)} bindings")
        if args.numbers_md:
            out = args.root / args.numbers_md
            out.write_text(numbers_md(macros), encoding="utf-8")
            print(f"wrote {out}: {len(macros)} numbers")
        return 0

    if args.tex:
        for r in rs:
            print(f"{r['label']:32} & {r['sort']} & {r['concepts']:5} & "
                  f"{r['order']:5} & {r['cases']:3} & \\\\")
        print(f"% cases sum: {sum(r['cases'] for r in rs)}")
        return 0

    if args.macros:
        print(f"\\newcommand{{\\suiteCases}}{{{totals['files']}}}")
        print(f"\\newcommand{{\\suiteQueries}}{{{totals['queries']}}}")
        print(f"\\newcommand{{\\suiteDefinite}}"
              f"{{{totals['compatible'] + totals['incompatible']}}}")
        print(f"\\newcommand{{\\suiteCompatible}}{{{totals['compatible']}}}")
        print(f"\\newcommand{{\\suiteIncompatible}}{{{totals['incompatible']}}}")
        print(f"\\newcommand{{\\suiteUnknown}}{{{totals['unknown']}}}")
        # Old name, kept until the paper stops using it.
        print("\\newcommand{\\suiteUndetermined}{\\suiteUnknown}")
        print(f"\\newcommand{{\\suiteEpistemic}}{{{totals['epistemic']}}}")
        print(f"\\newcommand{{\\suiteUngrounded}}{{{totals['ungrounded']}}}")
        return 0

    w = max(len(r["label"]) for r in rs)
    print(f"{'resource and binding':{w}}  sort  concepts  order  test cases")
    for r in rs:
        print(f"{r['label']:{w}}  {r['sort']:4}  {r['concepts']:8}  "
              f"{r['order']:5}  {r['cases']:5}")
    print(f"{'':{w}}  {'':4}  {'':8}  {'':5}  "
          f"{sum(r['cases'] for r in rs):5}   total")

    print("\nwhat each profile says it reads")
    for r in rs:
        print(f"  {r['label']:{w}}  {r['reads'] or 'NO HEADER LINE FOUND'}")

    print("\nthe suite")
    for k, v in totals.items():
        print(f"  {k:14} {v}")

    missing = [r["label"] for r in rs if r["concepts"] < 0 or r["order"] < 0]
    if missing:
        print(f"\nfiles not found for: {', '.join(missing)}")
        print("check the tag and axiom names at the top of this script")
    if totals["files"] != sum(r["cases"] for r in rs):
        print(f"\ncase files {totals['files']} but rows sum to "
              f"{sum(r['cases'] for r in rs)}: some case file carries no "
              f"binding, or carries one not in BINDINGS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
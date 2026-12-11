"""
run_certify.py
==============
Runs both queries of each problem under both provers, derives the verdict,
compares what the two refutations rest on, and writes the observed
certificate beside the expected one.

    uv run generators/run_certify.py
    uv run generators/run_certify.py --problem KGC310
    uv run generators/run_certify.py --prover vampire     # one only
    uv run generators/run_certify.py --json results/two-provers.json

--json writes the counts the figures for the paper read: the refutations, how
many of them the two provers agree on by provenance, and any status they differ
on.

Exit status 1 when the provers disagree on a check, when one gives no answer
within the limit, when a proof cannot be read, when a proof does not match the
expected one, or when the two proofs differ for no reason EXPLAINED records.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import provers
from certificate import (premises_from_vampire, premises_from_z3, classify,
                         to_turtle, withdrawable, model_literals,
                         compare_models, compare, NoAxiomNames, NoProof)

# --mode vampire rather than casc: the schedule mode does not always
# propagate --output_axiom_names to its child strategies, and without names
# no premise can be attributed.  --include makes the run independent of the
# working directory, so anyone can reproduce it from anywhere.
VAMPIRE = ["--mode", "vampire", "--proof", "tptp",
           "--output_axiom_names", "on"]

# Problems where the two provers cite different kinds of statements for a
# reason that is understood, with the reason.  The difference is still
# counted, and the reason is printed with it; no prover option changes.
EXPLAINED = {
    "KGC309": "Z3's unsat cores are not minimal, and the GeoNames binding "
              "keeps every statement, so Z3's core also cites an order "
              "statement Vampire's proof does not use",
}


def run_vampire(path: Path, timeout: int, root: Path) -> tuple[str, str]:
    """Returns (normalised status, raw output)."""
    try:
        r = subprocess.run(
            [provers.vampire()] + VAMPIRE + ["--include", str(root), "--time_limit", str(timeout),
                       str(path)],
            capture_output=True, text=True, timeout=timeout + 10)
    except (subprocess.TimeoutExpired, FileNotFoundError) as e:
        return ("timeout" if isinstance(e, subprocess.TimeoutExpired)
                else "not-installed"), ""
    out = r.stdout + r.stderr
    for line in out.splitlines():
        if "SZS status" in line:
            s = line.split()[3]
            if s in ("Unsatisfiable", "Theorem", "ContradictoryAxioms"):
                return "unsat", out
            if s in ("Satisfiable", "CounterSatisfiable"):
                return "sat", out
            return s, out
    return "no-status", out


def run_z3(path: Path, timeout: int) -> tuple[str, str]:
    """Returns (status, raw output).

    The file asks for both a core and a model.  Whichever does not apply
    produces an error line that Z3 prints and steps over, so both requests
    are always emitted and the reader takes what arrived.
    """
    try:
        r = subprocess.run([provers.z3(), f"-T:{timeout}", str(path)],
                           capture_output=True, text=True,
                           timeout=timeout + 10)
    except (subprocess.TimeoutExpired, FileNotFoundError) as e:
        return ("timeout" if isinstance(e, subprocess.TimeoutExpired)
                else "not-installed"), ""
    out = r.stdout + r.stderr
    status, _ = premises_from_z3(out)
    return status, out


def verdict_of(q1: str, q2: str) -> str:
    if q1 == "unsat" and q2 == "unsat":
        return "INCONSISTENT"
    if q1 == "unsat":
        return "Incompatible"
    if q2 == "unsat":
        return "Compatible"
    if q1 == "sat" and q2 == "sat":
        return "Unknown"
    return f"undecided({q1},{q2})"


def profile(classified: dict) -> dict:
    """Count case-specific provenance classes.

    Constitutive order axioms are excluded because they are part of the
    semantic theory, not case-specific premises attributable to a party.
    """
    return {
        k: len(v)
        for k, v in classified.items()
        if v and k != "fromOrderAxiom"
    }


def constants_of(smt2: Path) -> list[str]:
    """The problem's concept constants, for reading a model."""
    text = smt2.read_text(encoding="utf-8")
    return re.findall(r"\(declare-fun (\w+) \(\) Concept\)", text)


def read_expected(path: Path) -> dict:
    """The premise classes the expected certificate names, by class.

    Returns the shape compare() takes: class name to list. The
    descriptions are prose and are not compared; what is compared is how
    many premises of each class the problem says the refutation needs.
    """
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r'\s*vrep:(\w+)\s+"', line)
        if m:
            out.setdefault(m.group(1), []).append(line)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--problems-dir", default="problems/verdict")
    ap.add_argument("--out-dir", default="certificates")
    ap.add_argument("--problem", default=None, help="one problem id")
    ap.add_argument("--prover", choices=("both", "vampire", "z3"),
                    default="both")
    ap.add_argument("--timeout", type=int, default=30)
    ap.add_argument("--json", type=Path, help="write the counts here")
    args = ap.parse_args()

    pdir, odir = Path(args.problems_dir), Path(args.out_dir)
    odir.mkdir(parents=True, exist_ok=True)
    root = pdir.parent

    pattern = f"{args.problem}-1.p" if args.problem else "*-1.p"
    problems = sorted(pdir.glob(pattern))
    if not problems:
        print(f"no problems matching {pdir}/{pattern}", file=sys.stderr)
        return 1

    use_v = args.prover in ("both", "vampire")
    use_z = args.prover in ("both", "z3")
    agree = disagree = matched = mismatched = 0
    explained, inconclusive, clashes, differ = [], [], [], []
    failed = []         # no verdict, or no proof to attribute

    for q1path in problems:
        pid = q1path.name[:-4]
        q2path = q1path.with_name(f"{pid}-2.p")

        s1 = s2 = None
        vout1 = vout2 = zout1 = zout2 = ""
        if use_v:
            s1, vout1 = run_vampire(q1path, args.timeout, root)
            s2, vout2 = run_vampire(q2path, args.timeout, root)
        if use_z:
            z1, zout1 = run_z3(q1path.with_suffix(".smt2"), args.timeout)
            z2, zout2 = run_z3(q2path.with_suffix(".smt2"), args.timeout)
            if s1 is None:
                s1, s2 = z1, z2
            elif (s1, s2) != (z1, z2):
                definite = ("sat", "unsat")
                clash = any(a in definite and b in definite and a != b
                            for a, b in ((s1, z1), (s2, z2)))
                # A prover that returns no status has not disagreed: it has
                # not answered.  Only sat against unsat is a disagreement.
                # Vampire runs one strategy here (--mode vampire, for axiom
                # names), which can miss a model that the casc schedule of
                # the verdict step finds.
                label = "STATUS DISAGREEMENT" if clash else "STATUS INCONCLUSIVE"
                print(f"{pid}  {label}  "
                      f"vampire=({s1},{s2}) z3=({z1},{z2})")
                (clashes if clash else inconclusive).append(pid)
                if not clash:
                    s1 = s1 if s1 in definite else z1
                    s2 = s2 if s2 in definite else z2

        v = verdict_of(s1, s2)
        print(f"{pid}  q1={s1:8s} q2={s2:8s} -> {v}")

        # The refutation is whichever query came back unsatisfiable.
        which = 1 if s1 == "unsat" else 2 if s2 == "unsat" else None
        if which is None:
            if s1 not in ("sat", "unsat") or s2 not in ("sat", "unsat"):
                print(f"    no verdict: provers returned {s1} and {s2}")
                failed.append(pid)
                continue
            # Unknown.  Both queries have models; report what they differ on.
            if use_z and zout1 and zout2:
                syms = constants_of(q1path.with_suffix(".smt2"))
                m1 = model_literals(zout1, syms)
                m2 = model_literals(zout2, syms)
                diff = compare_models(m1, m2)
                if diff:
                    print(f"    two models, differing on: {', '.join(diff)}")
                    print(f"    that difference is the question the resource "
                          f"leaves open")
                else:
                    print("    two models; they agree on the constants, so "
                          "the difference lies in the order relation")
            else:
                print("    Unknown: two models; no refutation to attribute.")
            continue

        if v == "INCONSISTENT":
            failed.append(pid)

        # --- a refutation: attribute it under each prover available -----
        profiles, classified_v = {}, None
        if use_v:
            raw = vout1 if which == 1 else vout2
            try:
                names = premises_from_vampire(raw)
                classified_v = classify(names)
                profiles["Vampire"] = profile(classified_v)
                (odir / f"{pid}-{which}.tstp").write_text(raw, encoding="utf-8")
            except (NoAxiomNames, NoProof) as e:
                print(f"    Vampire: {e}")
                failed.append(pid)
        if use_z:
            zraw = zout1 if which == 1 else zout2
            _, znames = premises_from_z3(zraw)
            if znames:
                cz = classify(znames)
                profiles["Z3"] = profile(cz)
                (odir / f"{pid}-{which}.core").write_text(
                    "\n".join(znames) + "\n", encoding="utf-8")

        if classified_v is not None:
            for source, ns in classified_v.items():
                if ns and source != "unclassified":
                    print(f"    {source:24s} {', '.join(ns)}")
            if classified_v["unclassified"]:
                print(f"    UNCLASSIFIED             "
                      f"{', '.join(classified_v['unclassified'])}")
            w = withdrawable(classified_v)
            print(f"    withdrawable             "
                  f"{', '.join(w) if w else 'none'}")
            ttl = to_turtle(pid, "Refutation", classified_v,
                            artefact=f"proofs/{pid}-{which}.tstp",
                            prover="Vampire")
            (odir / f"{pid}-observed.ttl").write_text(ttl + "\n",
                                                      encoding="utf-8")
            print(f"    -> {odir / f'{pid}-observed.ttl'}")

        # The problem's own claim about what the refutation needs, against
        # what the prover used. Two provers agreeing with each other and
        # both disagreeing with the problem is a verdict right for the
        # wrong reason, and it is invisible without this.
        exp_path = odir / f"{pid}-expected.ttl"
        if classified_v is not None and exp_path.exists():
            expected = read_expected(exp_path)
            diffs = compare(expected, classified_v)
            if diffs:
                print(f"    CERTIFICATE MISMATCH  {'; '.join(diffs)}")
                mismatched += 1
            else:
                matched += 1

        if use_v and use_z and len(profiles) < 2 and pid not in failed:
            print("    one prover gave no proof to compare")
            failed.append(pid)

        # Provenance-level comparison.  Not names: see the module docstring.
        if len(profiles) == 2:
            a, b = profiles["Vampire"], profiles["Z3"]
            if a == b:
                agree += 1
                shape = ", ".join(f"{k.replace('from','').lower()} {v}"
                                  for k, v in sorted(a.items()))
                print(f"    both provers: {shape}")
            else:
                disagree += 1
                differ.append(pid)
                print(f"    PROVERS DIFFER  {pid}  vampire={a}  z3={b}")
                if pid in EXPLAINED:
                    explained.append(pid)
                    print(f"    PROVERS DIFFER  {pid}  explained: "
                          f"{EXPLAINED[pid]}")

    if use_v and use_z:
        print(f"\nprovenance agreement: {agree} agree, {disagree} differ"
              + (f" (explained: {', '.join(explained)})" if explained else ""))
    if use_v:
        print(f"certificate agreement: {matched} match, "
              f"{mismatched} differ from the problem's declaration")
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps({
            "problems": len(problems),
            "refutations": agree + disagree,
            "provenance_agree": agree,
            "provenance_differ": differ,
            "explained": explained,
            "status_inconclusive": inconclusive,
            "status_disagreement": clashes,
        }, indent=2) + "\n", encoding="utf-8")
    unexplained = [pid for pid in differ if pid not in explained]
    return 1 if (clashes or inconclusive or failed or unexplained
                 or mismatched) else 0


if __name__ == "__main__":
    sys.exit(main())
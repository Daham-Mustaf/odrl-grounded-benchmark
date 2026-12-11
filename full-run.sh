#!/usr/bin/env bash
# Rebuild everything from the vendored vocabularies and check it.
#
#     export VAMPIRE=/path/to/vampire Z3=/path/to/z3
#     bash full-run.sh 2>&1 | tee /tmp/run.log
#     TIMINGS=1 bash full-run.sh     # and rewrite the timing runs in results/
#
# Stops with exit status 1 at the first failure that would leave later stages
# checking stale files, such as a builder that fails.  After any other failed
# check the run goes on, and the exit status is 1 at the end.  Each failure
# prints a line that starts with FAILED.  Exit status 0 means that every check
# of this script passed.

set -u
cd "$(dirname "$0")"

hdr() { echo; echo "=== $1"; }
die() { echo "FAILED: $1" >&2; exit 1; }

# The provers are named by the environment, and never found through PATH.
for p in VAMPIRE Z3; do
  [ -x "${!p:-}" ] || die "set $p to the path of the binary; PATH is not searched"
done
export VAMPIRE Z3

# A check that fails sets this and the run goes on, so one run reports every
# failure; the exit status at the end says whether there was one.
FAILED=0

# Seconds a prover may take on one query, for the verdict run (stage 6), the
# encodings check (6b), the two provers (7), the proof checker (8) and the
# timing pass (8b) alike.  Set PROVER_LIMIT to change it.
PROVER_LIMIT="${PROVER_LIMIT:-300}"

RETRIEVED=2026-08-19

# The committed numbers, which stage 9b compares with the ones this run
# computes.  Where there is no git history, as in the container, they are the
# files as delivered, kept before stage 9 rewrites them.
NUMBERS="suite-numbers.tex NUMBERS.md"
KEPT=$(mktemp -d)
trap 'rm -rf "$KEPT"' EXIT
for f in $NUMBERS; do
  git show "HEAD:./$f" > "$KEPT/$f" 2>/dev/null || cp "$f" "$KEPT/$f" \
    || die "$f is missing"
done

# The provers, as they ran.  Their versions and modes are not changed here.
hdr "0. provers"
echo "  $("$VAMPIRE" --version 2>&1 | head -1)"
echo "  $("$Z3" --version 2>&1 | head -1)"

# Every builder reads a vendored file; each must be byte for byte the file
# its source publishes, as vocabularies/MANIFEST records it.
hdr "0b. vendored files: every sha256 in vocabularies/MANIFEST"
uv run generators/check_vendored.py || die "a vendored file differs from vocabularies/MANIFEST"

# --- 1. resources, from the vendored files -----------------------------
hdr "1. builders"

# The framework axioms every query includes.  Regenerated here so the file
# cannot drift from its generator.
uv run generators/gen_primitives.py >/dev/null || die gen_primitives
echo "  framework axioms"

uv run generators/build_dpvloc.py \
  --loc vocabularies/dpv-2.3/loc/loc.ttl \
  --retrieved "$RETRIEVED" --out problems >/dev/null || die build_dpvloc
echo "  dpvloc"

uv run generators/build_dpv.py \
  --purposes vocabularies/dpv-2.3/modules/purposes.ttl \
  --retrieved "$RETRIEVED" --out problems >/dev/null || die build_dpv
echo "  dpv purposes"

uv run generators/build_consent.py \
  --module vocabularies/dpv-2.3/modules/consent_status.ttl \
  --retrieved 2026-10-29 --out problems >/dev/null || die build_consent
echo "  consent"

uv run generators/build_tom.py \
  --tom vocabularies/dpv-2.3/modules/TOM.ttl \
  --measures vocabularies/dpv-2.3/modules/technical_measures.ttl \
  --out problems >/dev/null || die build_tom
echo "  measures"

uv run generators/build_filetype.py \
  --table vocabularies/eu-file-type-20260715/filetypes-skos-ap-act.rdf \
  --retrieved 2026-08-18 --out problems >/dev/null || die build_filetype
echo "  file type"

# The BCP 47 slice is a committed file.  This checks every member against
# the vendored registry, stops if one fails the scope condition, and writes
# the slice's two axiom files.  The GeoNames slice is hand-trimmed and
# committed; the dump it was cut from is not vendored, so it is not rebuilt.
uv run generators/gen_bcp47.py \
  --ttl problems/resources/bcp47.ttl \
  --background problems/background/bcp47-distinct.ttl \
  --registry vocabularies/bcp47-20260826/language-subtag-registry.txt \
  --out problems/axioms >/dev/null || die gen_bcp47
echo "  bcp47, checked against the registry"

# --- 2. problems -------------------------------------------------------
hdr "2. generators"
for g in gen_motivating gen_geonames gen_dpv gen_dpvloc gen_filetype \
         gen_consent gen_tom gen_bcp47_problems gen_wellsorted; do
  if uv run "generators/$g.py" >/dev/null 2>&1; then
    echo "  ok     $g"
  else
    echo "  FAILED $g"
    uv run "generators/$g.py" 2>&1 | tail -3 | sed 's/^/         /'
    echo "FAILED: $g did not write its checks and test cases" >&2
    FAILED=1
  fi
done

# --- 3. what the policies constrain ------------------------------------
hdr "3. the constraint survey"
uv run generators/survey_constraints.py 2>/dev/null | tail -25
[ "${PIPESTATUS[0]}" -eq 0 ] || { echo "FAILED: the constraint survey did not finish" >&2; FAILED=1; }

# --- 4. lint -----------------------------------------------------------
hdr "4. terms: every controlled namespace against its schema"
uv run generators/validate_terms.py --schemas vocab \
  --instances problems cases probes 2>&1 | tail -30
[ "${PIPESTATUS[0]}" -eq 0 ] || { echo "FAILED: a term in a controlled namespace is not defined" >&2; FAILED=1; }

hdr "4b. case files: the agreed shape"
uv run generators/validate_cases.py 2>&1 | tail -40
[ "${PIPESTATUS[0]}" -eq 0 ] || { echo "FAILED: a test case file does not have the agreed shape" >&2; FAILED=1; }

hdr "4c. no placeholders left in generated files"
if grep -rIn -E 'GENERATOR_|TODO' cases problems certificates; then
  die "GENERATOR_ or TODO left in a generated file (listed above)"
fi
echo "  none"

hdr "4d. declarations: the RDF of each set, its axioms and the queries that carry it"
uv run generators/check_declarations.py || die "a set of declarations disagrees with its axioms or queries"

hdr "4e. cases: shape lint, policies against trees, what each policy asks, coverage of the grid"
cases_ok=0
lint_out=$(uv run generators/lint_cases.py 2>&1) || cases_ok=1
echo "$lint_out" | sed -n '/^FAILURES:/,$p;/^lint clean/p'
uv run generators/check_trees.py || cases_ok=1
uv run generators/check_policies.py || cases_ok=1
uv run generators/check_coverage.py || cases_ok=1
if [ "$cases_ok" != 0 ]; then
  echo "FAILED: a case did not pass 4e (listed above, by case ID)" >&2
  FAILED=1
fi

hdr "4f. regression tests: the witness ranges over the whole vocabulary"
uv run tests/test_candidates.py || { echo "FAILED: a regression test did not pass" >&2; FAILED=1; }

hdr "4g. end to end: the pipeline against the definitions, on random problems"
uv run tests/test_end_to_end.py --json results/end-to-end.json 2>&1 | tail -8
[ "${PIPESTATUS[0]}" -eq 0 ] || { echo "FAILED: the pipeline and the definitions disagree" >&2; FAILED=1; }

hdr "5. bindings: do the probes hold"
uv run generators/validate_bindings.py --probes probes \
  --axioms problems/axioms 2>&1 | tail -5
[ "${PIPESTATUS[0]}" -eq 0 ] || { echo "FAILED: a binding probe does not hold" >&2; FAILED=1; }

# --- 6. verdicts -------------------------------------------------------
hdr "6. verdicts"
TIMEOUT="$PROVER_LIMIT" bash run_verdict.sh 2>/dev/null | tail -3
[ "${PIPESTATUS[0]}" -eq 0 ] || { echo "FAILED: a verdict is not the expected one, or a check got no answer" >&2; FAILED=1; }

# --- 6b. the two encodings agree ---------------------------------------
hdr "6b. encodings: TPTP and SMT-LIB give the same status"
uv run generators/check_encodings.py --limit "$PROVER_LIMIT" 2>&1 | tail -4
[ "${PIPESTATUS[0]}" -eq 0 ] || { echo "FAILED: the two encodings of a test case differ" >&2; FAILED=1; }

# --- 6c. the closed world ----------------------------------------------
hdr "6c. the closed world: what a checker reproduces that reads the resource as complete"
uv run generators/closed_world.py --limit "$PROVER_LIMIT" \
  || { echo "FAILED: the closed world disagrees with a verdict, or a check of its structure failed" >&2; FAILED=1; }

# --- 7. provers agree --------------------------------------------------
hdr "7. two provers, and what they cite"
uv run generators/run_certify.py --timeout "$PROVER_LIMIT" \
  --json results/two-provers.json 2>&1 | grep -E \
  "STATUS DISAGREEMENT|STATUS INCONCLUSIVE|PROVERS DIFFER|provenance agreement" | tail -10
[ "${PIPESTATUS[0]}" -eq 0 ] || { echo "FAILED: the two provers disagree, or one gave no answer or no proof" >&2; FAILED=1; }

hdr "8. proof checking"
cert_out=$(mktemp)
uv run generators/check_certificates.py --limit "$PROVER_LIMIT" \
  --json results/proof-check.json > "$cert_out" 2>&1
grep -E "^(suite summary|  (FULLY_CHECKED|PARTIALLY_CHECKED|REJECTED|other) )" "$cert_out"
echo
grep -E -A40 "^(unsupported mechanisms|premise classes)" "$cert_out"
if ! grep -qE "^  REJECTED +0$" "$cert_out"; then
  echo "FAILED: the checker rejected a refutation, or did not finish" >&2
  FAILED=1
fi
if grep -E "^  other " "$cert_out" | grep -qE "NO-STATUS|TIMEOUT|PARSE"; then
  echo "FAILED: a query got no status within ${PROVER_LIMIT} seconds" >&2
  FAILED=1
fi
rm -f "$cert_out"

# --- 8b. timing pass, when asked -------------------------------------
# TIMINGS=1 rewrites the runs in results/: ten independent runs of every
# check, each query alone, one at a time, at PROVER_LIMIT, with nothing else
# running.  Without it stage 9 reads the committed runs, and refuses them when
# they do not time the current queries.
if [ "${TIMINGS:-0}" = 1 ]; then
  hdr "8b. timing pass: ten runs of every check, each query alone"
  uv run generators/time_queries.py --repeat 10 --limit "$PROVER_LIMIT" \
    || { echo "FAILED: the timing pass did not finish, or a query got no status" >&2; FAILED=1; }
fi

hdr "9. figures for the paper"
written=1
uv run generators/table_data.py --suite-numbers 2>&1 | tail -6
[ "${PIPESTATUS[0]}" -eq 0 ] || { echo "FAILED: suite-numbers.tex was not written" >&2; FAILED=1; written=0; }
uv run generators/table_data.py --numbers-md 2>&1 | tail -6
[ "${PIPESTATUS[0]}" -eq 0 ] || { echo "FAILED: NUMBERS.md was not written" >&2; FAILED=1; written=0; }

# A new timing pass measures new times, so with TIMINGS=1 the numbers that come
# from results/timings-run*.csv are left out of the comparison.
compared() {
  if [ "${TIMINGS:-0}" = 1 ]; then
    grep -vE '^% Times: |suite(Runs|Time|Slowest|Limit|Hardware|OS|Vampire|Zthree)[A-Za-z]*[}`]' "$1"
  else
    cat "$1"
  fi
}

hdr "9b. numbers: the ones computed here against the committed ones"
if [ "$written" = 0 ]; then
  echo "FAILED: numbers: not compared, since stage 9 did not write them" >&2
else
  [ "${TIMINGS:-0}" != 1 ] || echo "the numbers of the timing runs are new, and not compared"
  same=1
  for f in $NUMBERS; do
    diff <(compared "$KEPT/$f") <(compared "$f") || { echo "FAILED: numbers: $f changed" >&2; FAILED=1; same=0; }
  done
  [ "$same" = 0 ] || echo "numbers: unchanged"
fi

hdr "10. catalogue of the cases"
uv run generators/catalogue.py || FAILED=1
uv run generators/catalogue.py --blind || FAILED=1

echo
echo "=== done"
if [ "$FAILED" != 0 ]; then
  echo "FAILED: a check above did not pass" >&2
  exit 1
fi
#!/usr/bin/env bash
# Witness check (agent-review pilot): every case through scripts/sandbox_verify.py `witness`, the
# existing compile / replay / export / canonical form / nanoda / verify_export path. Each case must
# end with its expected verdict and reason. Fixture ids only (L9xxxxx); nothing here is a file of the
# record. The rejection fixtures necessarily contain `sorry`, `axiom` or an extra `False` premise:
# they exist to be refused.
#
#   tests/witness/run_witness_cases.sh [--no-sandbox] [WORK_ROOT]
#
# With bubblewrap (CI on Linux) the steps are sandboxed; --no-sandbox is for machines without it,
# where the fixtures' Lean code runs unisolated. Exit 0 only if every case gives its expected result.
set -uo pipefail
cd "$(dirname "$0")/../.."
SANDBOX=()
if [ "${1:-}" = "--no-sandbox" ]; then SANDBOX=(--no-sandbox); shift; fi
WORK_ROOT="${1:-$(mktemp -d "${RUNNER_TEMP:-${TMPDIR:-/tmp}}/qpcp-witness-XXXXXXXX")}"
mkdir -p "$WORK_ROOT"
W=tests/witness
fails=0
# The verifier's exit statuses (scripts/sandbox_verify.py): 0 ACCEPTED, 1 REJECTED, 2 FAULT. Each case must give
# its verdict line AND the matching status: 0 for an accepted case, 1 for a rejected one. A fault, any other status,
# a timeout (status 124 from `timeout`) or a missing verdict line fails the case.
CASE_TIMEOUT="${QPCP_WITNESS_CASE_TIMEOUT:-3600}"
TIMEOUT=()
if command -v timeout > /dev/null; then TIMEOUT=(timeout "$CASE_TIMEOUT"); fi
case_() {  # name expected-prefix expected-substring args...
  local name=$1 want=$2 why=$3; shift 3
  local raw out status expect
  case "$want" in ACCEPTED*) expect=0 ;; REJECTED*) expect=1 ;; *) expect=none ;; esac
  raw=$(QPCP_WORK="$WORK_ROOT/$name" "${TIMEOUT[@]}" python3 -I scripts/sandbox_verify.py "${SANDBOX[@]}" "$@" 2>"$WORK_ROOT/$name.stderr")
  status=$?
  out=$(printf '%s\n' "$raw" | grep -E '^(ACCEPTED|REJECTED|FAULT)' | tail -1)
  if [[ "$status" == "$expect" && "$out" == "$want"* && "$out" == *"$why"* ]]; then
    echo "  ok    $name: [exit $status] $out"
  else
    echo "  FAIL  $name: got [exit $status] [$out], want [exit $expect] [$want … $why]"
    tail -5 "$WORK_ROOT/$name.stderr" 2>/dev/null | sed 's/^/          /'
    fails=$((fails + 1))
  fi
}
L1=(witness L900901); L2=(witness L900902)
case_ honest            "ACCEPTED: witness L900901" "" "${L1[@]}" $W/L900901.honest.lean $W/L900901.lemma.lean
case_ extra-false       "REJECTED" "binder 1 of the statement is not an existential" "${L1[@]}" $W/L900901.extra-false.lean $W/L900901.lemma.lean
case_ missing-binder    "REJECTED" "binder 3 of the statement is not an existential" "${L1[@]}" $W/L900901.missing-binder.lean $W/L900901.lemma.lean
case_ separate-and      "REJECTED" "binder 1 of the statement is not an existential" "${L2[@]}" $W/L900902.separate-and.lean $W/L900902.lemma.lean
case_ separate-theorems "REJECTED" "QPCP.Witness.L900902" "${L2[@]}" $W/L900902.separate-theorems.lean $W/L900902.lemma.lean
case_ not-forall        "REJECTED" "not a top-level ∀" witness L900903 $W/L900903.any.lean $W/L900903.lemma.lean
case_ conclusion-false  "REJECTED" "its conclusion is False" witness L900904 $W/L900904.any.lean $W/L900904.lemma.lean
case_ circular-scan     "REJECTED" "is not allowed in a witness file" "${L1[@]}" $W/L900901.circular.lean $W/L900901.lemma.lean
case_ circular-kernel   "REJECTED" "(circular)" --skip-scan-for-tests "${L1[@]}" $W/L900901.circular.lean $W/L900901.lemma.lean
case_ sorry-scan        "REJECTED" "sorry" "${L1[@]}" $W/L900901.sorry.lean $W/L900901.lemma.lean
case_ sorry-kernel      "REJECTED" "sorryAx" --skip-scan-for-tests "${L1[@]}" $W/L900901.sorry.lean $W/L900901.lemma.lean
case_ axiom-scan        "REJECTED" "axiom" "${L1[@]}" $W/L900901.axiom.lean $W/L900901.lemma.lean
case_ axiom-kernel      "REJECTED" "feasible" --skip-scan-for-tests "${L1[@]}" $W/L900901.axiom.lean $W/L900901.lemma.lean
case_ wrong-statement   "REJECTED" "binder 2 has a different type" "${L2[@]}" $W/L900902.wrong-statement.lean $W/L900902.lemma.lean
# The shape of the open steps: a type, its instances and matrix hypotheses (a fixture, then S113 itself
# through the founding-statement branch, whose statement comes from main's trusted build).
case_ instances-honest  "ACCEPTED: witness L900905" "" witness L900905 $W/L900905.honest.lean $W/L900905.lemma.lean
case_ instances-wrong   "REJECTED" "binder 4 has a different type" witness L900905 $W/L900905.wrong-instance.lean $W/L900905.lemma.lean
case_ s113-honest       "ACCEPTED: witness S113" "" witness S113 $W/S113.honest.lean
case_ s113-wrong        "REJECTED" "binder 10 has a different type" witness S113 $W/S113.wrong-hypothesis.lean
echo "witness cases: $fails failure(s)"
exit $((fails > 0))

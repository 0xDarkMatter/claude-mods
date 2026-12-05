#!/usr/bin/env bash
# Offline self-test for statecraft: the model checker's labels and exit codes on the
# template model and on small models built here.
#
# Usage:   tests/run.sh
# Input:   none. Builds temp models; no network, no model calls.
# Output:  TAP-ish progress on stderr; final PASS/FAIL line.
# Exit:    0 all pass (or skipped when no python exists), 1 any failure.
#
# Examples:
#   tests/run.sh
#   bash skills/statecraft/tests/run.sh
set -uo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
fail=0; pass=0
note() { printf '  %s %s\n' "$1" "$2" >&2; }
ok()   { pass=$((pass+1)); note "ok  " "$1"; }
bad()  { fail=$((fail+1)); note "FAIL" "$1"; }

# A *working* python: on Windows `python3` can be a Store stub that exits nonzero.
PY=""
for cand in python3 python; do
  if command -v "$cand" >/dev/null 2>&1 && "$cand" --version >/dev/null 2>&1; then PY="$cand"; break; fi
done
if [ -z "$PY" ]; then echo "SKIP: no working python interpreter on this platform" >&2; exit 0; fi

EXP="$here/scripts/explore.py"
TPL="$here/assets/model-template.py"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

ec() { local want="$1" lbl="$2"; shift 2; "$@" >"$tmp/out" 2>"$tmp/err"; local got=$?
  if [ "$got" = "$want" ]; then ok "$lbl (exit $got)"; else bad "$lbl: exit $got, wanted $want: $(head -c 300 "$tmp/out") $(tail -c 300 "$tmp/err")"; fi; }
has()   { if grep -qF -- "$2" "$tmp/out"; then ok "$1"; else bad "$1: no '$2' in: $(head -c 400 "$tmp/out")"; fi; }
hasnt() { if grep -qF -- "$2" "$tmp/out"; then bad "$1: found '$2'"; else ok "$1"; fi; }

# --- structure ---
# CONTRACT: these require `name: statecraft`, `license: MIT` and `metadata.author:
# claude-mods`. A trim lane editing the frontmatter must keep them or change these assertions.
skill="$here/SKILL.md"
grep -q '^name: statecraft$' "$skill" && ok "name matches directory" || bad "name != statecraft"
grep -q '^license: MIT$' "$skill" && ok "license: MIT" || bad "missing license"
grep -q '^  author: claude-mods$' "$skill" && ok "metadata.author" || bad "missing metadata.author"
for f in "$here"/references/*.md "$here"/assets/* "$here"/scripts/*.py; do
  [ -f "$f" ] || continue
  base="$(basename "$(dirname "$f")")/$(basename "$f")"
  grep -qF "$base" "$skill" && ok "cited: $base" || bad "uncited resource: $base"
done
for s in "$EXP"; do
  ec 0 "$(basename "$s") --help" "$PY" "$s" --help
  has "$(basename "$s") --help lists examples" "Examples:"
done

# --- explore: the label comes from what the search did ---
ec 10 "template_model_has_a_double_refund" "$PY" "$EXP" "$TPL"
has "counterexample_label" "counterexample"
has "trace_is_printed" "#trace"
sed 's/^ATOMIC = False/ATOMIC = True/' "$TPL" > "$tmp/atomic.py"
grep -q '^ATOMIC = True' "$tmp/atomic.py" || bad "template has no ATOMIC toggle to flip"
ec 0 "atomic_claim_makes_the_rule_hold" "$PY" "$EXP" "$tmp/atomic.py"
has "holds_label_names_the_state_count" "holds	all "
ec 11 "state_limit_reports_bounded_not_holds" "$PY" "$EXP" --max-states 3 "$tmp/atomic.py"
has "bounded_label" "bounded"
hasnt "bounded_search_never_says_holds" "holds"
ec 11 "depth_limit_reports_bounded" "$PY" "$EXP" --max-depth 1 "$tmp/atomic.py"
ec 10 "mermaid_keeps_the_exit_code" "$PY" "$EXP" --mermaid "$TPL"
has "mermaid_diagram_header" "stateDiagram-v2"
has "mermaid_marks_the_violating_state" "violates"
full_edges="$(grep -c -- '-->' "$tmp/out")"
ec 10 "mermaid_trace_keeps_the_exit_code" "$PY" "$EXP" --mermaid=trace "$TPL"
has "trace_diagram_header" "stateDiagram-v2"
has "trace_diagram_marks_the_violating_state" "violates"
trace_edges="$(grep -c -- '-->' "$tmp/out")"
# The template's counterexample is 4 steps: the entry arrow plus 4 transitions.
[ "$trace_edges" = 5 ] && ok "trace_diagram_draws_only_the_counterexample_path" || bad "trace diagram has $trace_edges arrows, wanted 5"
[ "$full_edges" -gt "$trace_edges" ] && ok "trace_diagram_is_smaller_than_the_full_graph" || bad "full graph ($full_edges arrows) is no larger than the trace ($trace_edges)"
ec 0 "mermaid_trace_of_a_model_that_holds" "$PY" "$EXP" --mermaid=trace "$tmp/atomic.py"
grep -qF "no counterexample" "$tmp/err" && ok "trace_diagram_says_when_there_is_nothing_to_draw" || bad "no 'no counterexample' note on stderr"
ec 2 "unknown mermaid mode is a usage error" "$PY" "$EXP" --mermaid=tree "$TPL"
printf 'def init(): return [0]\ndef actions(s): return [("inc", s + 1)] if s < 99 else []\nINVARIANTS = {"small": lambda s: s < 99}\n' > "$tmp/big.py"
ec 10 "full diagram of a 100-state model" "$PY" "$EXP" --mermaid "$tmp/big.py"
grep -qF -- "--mermaid=trace" "$tmp/err" && ok "large_full_diagram_points_at_the_trace_mode" || bad "no hint towards --mermaid=trace on a 100-state diagram"
ec 0 "json envelope" "$PY" "$EXP" --json "$tmp/atomic.py"
"$PY" -c "import json,sys; d=json.load(open(sys.argv[1])); assert d['data']['exhaustive'] is True and d['meta']['schema'].endswith('explore/v1')" \
  "$tmp/out" 2>/dev/null && ok "json says exhaustive when no bound was hit" || bad "json envelope wrong"

cat > "$tmp/deadlock.py" <<'PYEOF'
def init(): return ["start"]
def actions(s): return [("go", "stuck")] if s == "start" else []
def done(s): return s == "finished"
INVARIANTS = {}
PYEOF
ec 10 "state_with_no_actions_and_not_done_is_a_deadlock" "$PY" "$EXP" "$tmp/deadlock.py"
has "deadlock_rule_named" "no-deadlock	counterexample"

cat > "$tmp/goal.py" <<'PYEOF'
def init(): return ["a"]
def actions(s): return {"a": [("ok", "goal"), ("trap", "pit")], "pit": [("spin", "pit")], "goal": [("stay", "goal")]}[s]
INVARIANTS = {}
REACHABLE_GOALS = {"can-finish": lambda s: s == "goal"}
PYEOF
ec 10 "state_that_cannot_reach_the_goal_is_a_counterexample" "$PY" "$EXP" "$tmp/goal.py"
has "goal_rule_named" "can-finish	counterexample"
ec 11 "goal_is_unchecked_when_the_search_is_bounded" "$PY" "$EXP" --max-states 2 "$tmp/goal.py"
has "unchecked_label" "can-finish	unchecked"

printf 'def init(): return [[1]]\ndef actions(s): return []\nINVARIANTS = {"x": lambda s: True}\n' > "$tmp/unhashable.py"
ec 4 "unhashable_state_is_a_model_error" "$PY" "$EXP" "$tmp/unhashable.py"
printf 'def init(): return [0]\ndef actions(s): return []\nINVARIANTS = {}\n' > "$tmp/norule.py"
ec 4 "model_with_no_rule_is_rejected" "$PY" "$EXP" "$tmp/norule.py"
printf 'def init(): return [0]\n' > "$tmp/noactions.py"
ec 4 "model_without_actions_is_rejected" "$PY" "$EXP" "$tmp/noactions.py"
ec 3 "missing model exits 3" "$PY" "$EXP" "$tmp/nope.py"
ec 2 "zero max-states is a usage error" "$PY" "$EXP" --max-states 0 "$TPL"


echo >&2
if [ "$fail" -eq 0 ]; then echo "PASS: statecraft ($pass checks)" >&2; exit 0
else echo "FAIL: statecraft ($fail failed, $pass passed)" >&2; exit 1; fi

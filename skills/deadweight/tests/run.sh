#!/usr/bin/env bash
# Offline self-test for deadweight: the inventory's load classes, the budget ratchet,
# the dead-reference scan, the ledger checker and the eval sizing calculator.
#
# Usage:   tests/run.sh
# Input:   none. Builds a throwaway fixture repo under a temp dir; no network, no model.
# Output:  TAP-ish progress on stderr; final PASS/FAIL line.
# Exit:    0 all pass (or skipped when no python exists), 1 any failure.
#
# Examples:
#   tests/run.sh
#   bash skills/deadweight/tests/run.sh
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

INV="$here/scripts/context-inventory.py"
LED="$here/scripts/ledger.py"
PLAN="$here/scripts/eval-plan.py"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

ec() { local want="$1" lbl="$2"; shift 2; "$@" >"$tmp/out" 2>"$tmp/err"; local got=$?
  if [ "$got" = "$want" ]; then ok "$lbl (exit $got)"; else bad "$lbl: exit $got, wanted $want: $(head -c 300 "$tmp/out") $(tail -c 300 "$tmp/err")"; fi; }
has()   { if grep -qF -- "$2" "$tmp/out"; then ok "$1"; else bad "$1: no '$2' in: $(head -c 400 "$tmp/out")"; fi; }
hasnt() { if grep -qF -- "$2" "$tmp/out"; then bad "$1: found '$2'"; else ok "$1"; fi; }
# row SCOPE LOAD PATH: one inventory TSV row with that scope, load class and path.
row() { if awk -F'\t' -v s="$1" -v l="$2" -v p="$3" '$1==s && $2==l && $6==p {f=1} END {exit !f}' "$tmp/out"
        then ok "$4"; else bad "$4: no row $1/$2/$3 in: $(grep -F -- "$3" "$tmp/out" | head -3 | tr '\t\n' ' ;')"; fi; }

# --- structure ---
# CONTRACT: these require `name: deadweight`, `license: MIT` and `metadata.author:
# claude-mods`. A trim lane editing the frontmatter must keep them or change these assertions.
skill="$here/SKILL.md"
grep -q '^name: deadweight$' "$skill" && ok "name matches directory" || bad "name != deadweight"
grep -q '^license: MIT$' "$skill" && ok "license: MIT" || bad "missing license"
grep -q '^  author: claude-mods$' "$skill" && ok "metadata.author" || bad "missing metadata.author"
for f in "$here"/references/*.md "$here"/assets/* "$here"/scripts/*.py; do
  base="$(basename "$(dirname "$f")")/$(basename "$f")"
  grep -qF "$base" "$skill" && ok "cited: $base" || bad "uncited resource: $base"
done
for s in "$INV" "$LED" "$PLAN"; do
  ec 0 "$(basename "$s") --help" "$PY" "$s" --help
  has "$(basename "$s") --help lists examples" "Examples:"
done
"$PY" -c "import json,sys; d=json.load(open(sys.argv[1])); assert 'InstructionsLoaded' in d['hooks']" \
  "$here/assets/load-log-settings.json" 2>/dev/null && ok "load-log settings parse and hook InstructionsLoaded" \
  || bad "load-log-settings.json is not valid settings JSON"

# --- fixture repo ---
r="$tmp/repo"
mkdir -p "$r/.claude/rules" "$r/.claude/skills/deploy/references" "$r/docs" "$r/pkg" "$r/src/deep/tools"
printf '# Project\n\n@docs/extra.md\n\nRun `scripts/gone.sh` first. See `src/real.py` and `tools/helper.py`.\n\n```\nscripts/in-fence.sh\n```\n' > "$r/CLAUDE.md"
printf 'Imported text.\n' > "$r/docs/extra.md"
printf '# Agents\n\nShadowed here.\n' > "$r/AGENTS.md"
printf 'Always rule.\n' > "$r/.claude/rules/always.md"
printf -- '---\npaths:\n  - "src/**"\n---\nScoped rule.\n' > "$r/.claude/rules/scoped.md"
printf -- '---\nname: deploy\ndescription: "Deploy the app. Triggers on: deploy."\n---\n# Deploy\n\nBody text.\n' > "$r/.claude/skills/deploy/SKILL.md"
printf 'Reference.\n' > "$r/.claude/skills/deploy/references/detail.md"
printf 'Nested.\n' > "$r/pkg/CLAUDE.md"
: > "$r/src/real.py"; : > "$r/src/deep/tools/helper.py"

# --- inventory: load classes ---
ec 0 "inventory runs on the fixture" "$PY" "$INV" --repo "$r"
row project always CLAUDE.md "root_claude_md_is_always_loaded"
row project always docs/extra.md "at_import_is_counted_as_always_loaded"
row project shadowed AGENTS.md "agents_md_beside_claude_md_is_shadowed_not_always"
row project always .claude/rules/always.md "rule_without_paths_is_always"
row project trigger .claude/rules/scoped.md "rule_with_paths_is_trigger_not_always"
row project listing .claude/skills/deploy/SKILL.md "skill_description_is_listing"
row project trigger .claude/skills/deploy/SKILL.md "skill_body_is_trigger_not_always"
row project opened .claude/skills/deploy/references/detail.md "skill_reference_is_opened_only"
row project trigger pkg/CLAUDE.md "nested_claude_md_is_trigger"
mv "$r/CLAUDE.md" "$tmp/CLAUDE.md.bak"
ec 0 "inventory without CLAUDE.md" "$PY" "$INV" --repo "$r"
row project always AGENTS.md "agents_md_alone_is_always_loaded"
mv "$tmp/CLAUDE.md.bak" "$r/CLAUDE.md"

ec 0 "inventory --json" "$PY" "$INV" --repo "$r" --json
"$PY" -c "import json,sys; d=json.load(open(sys.argv[1])); assert d['meta']['schema'].endswith('inventory/v1'); assert d['data']['totals']['project']['always']['files']==3, d['data']['totals']" \
  "$tmp/out" 2>"$tmp/err" && ok "json envelope totals three always-loaded files" || bad "json totals wrong: $(tail -c 200 "$tmp/err")"

# --- budget ratchet ---
ec 0 "budget_above_size_passes" "$PY" "$INV" --repo "$r" --budget 100000
ec 10 "budget_below_size_exits_10" "$PY" "$INV" --repo "$r" --budget 10
grep -qF "over the budget" "$tmp/err" && ok "budget failure message says what to do" || bad "budget message missing"
ec 2 "negative budget is a usage error" "$PY" "$INV" --repo "$r" --budget -1
ec 3 "missing repo exits 3" "$PY" "$INV" --repo "$tmp/nope"

# --- dead references ---
ec 10 "dead_reference_exits_10" "$PY" "$INV" --repo "$r" --dead-refs
has "missing_path_is_reported" "scripts/gone.sh"
hasnt "existing_path_is_not_reported" "src/real.py"
hasnt "abbreviated_path_resolvable_by_suffix_is_not_reported" "tools/helper.py"
hasnt "path_inside_a_code_fence_is_not_reported" "in-fence.sh"
ec 0 "ignore_ref_clears_the_only_hit" "$PY" "$INV" --repo "$r" --dead-refs --ignore-ref 'scripts/gone.sh'

# --- ledger ---
led() { printf 'id,file,lines,claim,class,evidence,action\n%s\n' "$1" > "$tmp/ledger.csv"; }
led 'A-1,CLAUDE.md,1,Project heading,POINTER,,keep
A-2,CLAUDE.md,5,Run gone.sh first,STALE,path absent: scripts/gone.sh,delete
A-3,.claude/rules/always.md,1,Always rule,DUPLICATE,A-1,delete'
ec 0 "valid ledger passes check" "$PY" "$LED" check --repo "$r" "$tmp/ledger.csv"
ec 0 "summary of a valid ledger" "$PY" "$LED" summary --repo "$r" "$tmp/ledger.csv"
has "summary_counts_stale_class" "STALE	1"
has "summary_reports_uncovered_lines" "uncovered=2	first=3,8"
has "stale_and_duplicate_bytes_count_as_removable" "removable_now_bytes=83"
printf '| Dir | Purpose |
|---|---|
| src | code |
' > "$r/docs/table.md"
led 'T-1,docs/table.md,3,src holds code,POINTER,,keep'
ec 0 "summary of a table ledger" "$PY" "$LED" summary --repo "$r" "$tmp/ledger.csv"
has "table_header_row_is_not_an_uncovered_claim" "content_lines=1	uncovered=0"
led 'A-1,CLAUDE.md,5,Run gone.sh first,STALE,,delete'
ec 4 "stale_without_evidence_is_rejected" "$PY" "$LED" check --repo "$r" "$tmp/ledger.csv"
ec 4 "summary_refuses_an_invalid_ledger" "$PY" "$LED" summary --repo "$r" "$tmp/ledger.csv"
led 'A-1,CLAUDE.md,1,x,DUPLICATE,A-2,delete
A-2,CLAUDE.md,3,x,DUPLICATE,A-1,delete'
ec 4 "duplicates_pointing_at_each_other_are_rejected" "$PY" "$LED" check --repo "$r" "$tmp/ledger.csv"
led 'A-1,CLAUDE.md,1,Never deploy from a branch,SAFETY,,delete it'
ec 4 "safety_claim_marked_for_deletion_is_rejected" "$PY" "$LED" check --repo "$r" "$tmp/ledger.csv"
led 'A-1,CLAUDE.md,400,x,POINTER,,keep'
ec 4 "line_range_outside_file_is_rejected" "$PY" "$LED" check --repo "$r" "$tmp/ledger.csv"
led 'A-1,CLAUDE.md,1,x,POINTER,,keep
A-1,CLAUDE.md,3,y,POINTER,,keep'
ec 4 "repeated_id_is_rejected" "$PY" "$LED" check --repo "$r" "$tmp/ledger.csv"
printf 'id,file,claim\nA-1,CLAUDE.md,x\n' > "$tmp/ledger.csv"
ec 4 "header_missing_columns_is_rejected" "$PY" "$LED" check --repo "$r" "$tmp/ledger.csv"
ec 3 "missing ledger exits 3" "$PY" "$LED" check --repo "$r" "$tmp/none.csv"

# --- eval-plan: the arithmetic the skill quotes ---
ec 0 "plan for 3 tasks x 5 replicates" "$PY" "$PLAN" --tasks 3 --replicates 5 --max-budget-usd 2
has "sixty_runs" "runs	60"
has "ceiling_is_runs_times_cap" "cost_ceiling_usd	120.0"
has "detectable_difference_is_about_half" "mde	0.512"
ec 10 "underpowered_design_exits_10" "$PY" "$PLAN" --tasks 3 --replicates 5 --max-budget-usd 2 --target-mde 0.2
has "replicates_needed_for_a_20_point_effect" "replicates_needed	33"
ec 0 "powered_design_exits_0" "$PY" "$PLAN" --tasks 3 --replicates 33 --max-budget-usd 2 --target-mde 0.2
ec 2 "zero replicates is a usage error" "$PY" "$PLAN" --tasks 3 --replicates 0 --max-budget-usd 2

echo >&2
if [ "$fail" -eq 0 ]; then echo "PASS: deadweight ($pass checks)" >&2; exit 0
else echo "FAIL: deadweight ($fail failed, $pass passed)" >&2; exit 1; fi

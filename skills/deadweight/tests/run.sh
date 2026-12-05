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
printf '# Project\n\n@docs/extra.md\n\nRun `scripts/gone.sh` first. See `src/real.py` and `tools/helper.py`.\n\n```\nbash scripts/in-fence.sh --all\n```\n\nRun `node dev/absent-probe.mjs verify` when stuck.\nOther-Repo owns `scripts/over-there.sh`.\n' > "$r/CLAUDE.md"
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
# With --budget, stdout is the verdict alone: a CI log wants one line, not the inventory.
ec 0 "budget run on the fixture" "$PY" "$INV" --repo "$r" --budget 100000
[ "$(wc -l < "$tmp/out")" -eq 1 ] && ok "budget_prints_one_line_not_the_inventory" || bad "budget_prints_one_line_not_the_inventory: $(wc -l < "$tmp/out") lines"
has "budget_line_carries_the_verdict" "limit=100000	exceeded=false"
before="$(cut -f3 "$tmp/out")"
# A checkout with core.autocrlf=true holds CRLF where CI holds LF: the count must not move.
cp -r "$r" "$tmp/crlf"
"$PY" -c "import sys; p=sys.argv[1]; d=open(p,'rb').read().replace(b'\r\n', b'\n').replace(b'\n', b'\r\n'); open(p,'wb').write(d)" "$tmp/crlf/CLAUDE.md"
ec 0 "budget run on a CRLF checkout" "$PY" "$INV" --repo "$tmp/crlf" --budget 100000
[ "$(cut -f3 "$tmp/out")" = "$before" ] && ok "crlf_checkout_counts_the_same_bytes_as_lf" || bad "crlf_checkout_counts_the_same_bytes_as_lf: $(cut -f3 "$tmp/out") vs $before"
ec 3 "missing repo exits 3" "$PY" "$INV" --repo "$tmp/nope"

# --- dead references ---
ec 10 "dead_reference_exits_10" "$PY" "$INV" --repo "$r" --dead-refs
has "missing_path_is_reported" "scripts/gone.sh"
hasnt "existing_path_is_not_reported" "src/real.py"
hasnt "abbreviated_path_resolvable_by_suffix_is_not_reported" "tools/helper.py"
has "path_inside_a_code_fence_is_reported" "scripts/in-fence.sh"
has "path_inside_a_backticked_command_is_reported" "dev/absent-probe.mjs"
hasnt "command_word_and_argument_are_not_paths" "verify"
has "sibling_path_is_reported_without_the_flag" "scripts/over-there.sh"
ec 0 "ignore_ref_clears_every_hit" "$PY" "$INV" --repo "$r" --dead-refs --ignore-ref 'scripts/gone.sh' \
  --ignore-ref 'scripts/in-fence.sh' --ignore-ref 'dev/*' --ignore-ref 'scripts/over-*'
mkdir -p "$tmp/other/scripts"; : > "$tmp/other/scripts/over-there.sh"
ec 10 "dead refs with a sibling repo" "$PY" "$INV" --repo "$r" --dead-refs --sibling-repo "Other-Repo=$tmp/other"
hasnt "path_found_in_the_named_sibling_repo_is_not_dead" "scripts/over-there.sh"
rm "$tmp/other/scripts/over-there.sh"
ec 10 "dead refs, sibling lacks the path" "$PY" "$INV" --repo "$r" --dead-refs --sibling-repo "Other-Repo=$tmp/other"
has "path_missing_from_the_sibling_is_marked_as_such" "scripts/over-there.sh	sibling:Other-Repo"
ec 2 "malformed --sibling-repo is a usage error" "$PY" "$INV" --repo "$r" --dead-refs --sibling-repo "nopath"

# --- user settings: auto memory, active output style, listing budget ---
u="$tmp/user"
slug="$("$PY" -c "import os,re,sys; print(re.sub(r'[^A-Za-z0-9]', '-', os.path.abspath(sys.argv[1])))" "$r")"
mkdir -p "$u/projects/$slug/memory" "$u/output-styles" "$u/skills/alpha" "$u/skills/beta" "$u/skills/gamma"
"$PY" -c "import sys; open(sys.argv[1], 'w', newline='\n').write('x\n' * 300)" "$u/projects/$slug/memory/MEMORY.md"
printf 'Terse style.\n' > "$u/output-styles/terse.md"; printf 'Loud style.\n' > "$u/output-styles/loud.md"
for s in alpha beta gamma; do
  printf -- '---\nname: %s\ndescription: "A description that is forty characters long."\n---\nBody.\n' "$s" > "$u/skills/$s/SKILL.md"
done
printf '{"outputStyle": "Terse", "skillListingBudgetFraction": 0.02, "skillOverrides": {"beta": "name-only", "gamma": "off"}}\n' > "$u/settings.json"
# urow LOAD KIND TAIL [BYTES]: a user-scope row whose path ends in TAIL.
urow() { if awk -F'\t' -v l="$1" -v k="$2" -v p="$3" -v b="${4:-}" '$1=="user" && $2==l && $3==k && substr($6, length($6)-length(p)+1)==p && (b=="" || $4==b) {f=1} END {exit !f}' "$tmp/out"
         then ok "$5"; else bad "$5: no user/$1/$2 row ending $3 ${4:-}: $(grep -F -- "$3" "$tmp/out" | head -3 | tr '\t\n' ' ;')"; fi; }
ec 0 "inventory with a user dir" "$PY" "$INV" --repo "$r" --user-dir "$u" --context-window 200000
urow always auto-memory "memory/MEMORY.md" 400 "auto_memory_is_always_loaded_and_cut_at_200_lines"
urow always output-style "output-styles/terse.md" "" "active_output_style_is_always_loaded"
urow trigger output-style "output-styles/loud.md" "" "inactive_output_style_is_not_always_loaded"
urow listing skill-description "skills/beta/SKILL.md" 4 "name_only_override_costs_the_name_alone"
urow listing skill-description "skills/gamma/SKILL.md" 0 "off_override_costs_nothing_in_the_listing"
has "listing_budget_uses_the_settings_fraction" "budget=16000"
grep -qF "assumed" "$tmp/err" && bad "window given, yet a warning says it was assumed" || ok "no_assumed_window_warning_when_the_window_is_given"
ec 0 "inventory, no window given" "$PY" "$INV" --repo "$r" --user-dir "$u"
grep -qF "assumed" "$tmp/err" && ok "default_context_window_is_announced_not_silent" || bad "200k window assumed silently"
has "assumed_window_is_marked_in_the_total" "window=200000(assumed)"
# Shipped text is priced for whoever installs it: this user's settings do not touch it,
# and its descriptions are totalled apart from the listing this session loads.
mkdir -p "$tmp/pack/skills/alpha" "$tmp/pack/output-styles"
printf -- '---
name: alpha
description: "A description that is forty characters long."
---
Body.
' > "$tmp/pack/skills/alpha/SKILL.md"
printf 'Terse, shipped.
' > "$tmp/pack/output-styles/terse.md"
ec 0 "inventory of a skills repo with a user dir" "$PY" "$INV" --repo "$tmp/pack" --user-dir "$u" --context-window 200000
row shipped trigger output-styles/terse.md "shipped_output_style_ignores_the_users_active_style"
has "shipped_descriptions_are_totalled_apart" "chars=55	shipped_chars=51"
# A linked worktree's memory lives under the PRIMARY checkout's slug.
mkdir -p "$tmp/wt"; printf '# W\n' > "$tmp/wt/AGENTS.md"
"$PY" -c "import os,sys; open(sys.argv[2], 'w').write('gitdir: ' + os.path.abspath(sys.argv[1]).replace(os.sep, '/') + '/.git/worktrees/wt\n')" "$r" "$tmp/wt/.git"
ec 0 "inventory of a linked worktree" "$PY" "$INV" --repo "$tmp/wt" --user-dir "$u" --context-window 200000
urow always auto-memory "memory/MEMORY.md" 400 "worktree_reads_the_primary_checkouts_memory"

# --- ledger ---
led() { printf 'id,file,lines,claim,class,evidence,action\n%s\n' "$1" > "$tmp/ledger.csv"; }
led 'A-1,CLAUDE.md,1,Project heading,POINTER,,keep
A-2,CLAUDE.md,5,Run gone.sh first,STALE,path absent: scripts/gone.sh,delete
A-3,.claude/rules/always.md,1,Always rule,DUPLICATE,A-1,delete'
ec 0 "valid ledger passes check" "$PY" "$LED" check --repo "$r" "$tmp/ledger.csv"
ec 0 "summary of a valid ledger" "$PY" "$LED" summary --repo "$r" "$tmp/ledger.csv"
has "summary_counts_stale_class" "STALE	1"
has "summary_reports_uncovered_lines" "uncovered=4	first=3,8,11,12"
has "stale_and_duplicate_bytes_count_as_removable" "removable_now_bytes=83"
led 'O-1,CLAUDE.md,5,gone.sh,STALE,path absent: scripts/gone.sh,delete
O-2,CLAUDE.md,5,again,STALE,path absent: scripts/gone.sh,delete'
ec 0 "summary, two claims on one line" "$PY" "$LED" summary --repo "$r" "$tmp/ledger.csv"
has "line_shared_by_two_claims_is_counted_once" "bytes=70	removable_now_bytes=70"
led 'O-1,CLAUDE.md,5,gone.sh,STALE,path absent: scripts/gone.sh,delete
O-2,CLAUDE.md,5,real.py location,POINTER,,keep'
ec 0 "summary, removable and kept claim on one line" "$PY" "$LED" summary --repo "$r" "$tmp/ledger.csv"
has "line_shared_with_a_kept_claim_is_not_removable" "bytes=70	removable_now_bytes=0"
led 'E-1,CLAUDE.md,5,Run gone.sh first,ENFORCEABLE,grep gate; 0 violations today,prose removable'
ec 0 "summary, enforced claim" "$PY" "$LED" summary --repo "$r" "$tmp/ledger.csv"
has "enforced_prose_counts_as_removable" "removable_now_bytes=70"
led 'E-1,CLAUDE.md,5,Run gone.sh first,ENFORCEABLE,grep gate; 0 violations today,enforce'
ec 0 "summary, claim not yet enforced" "$PY" "$LED" summary --repo "$r" "$tmp/ledger.csv"
has "unenforced_claim_is_not_removable" "removable_now_bytes=0"
led 'M-1,CLAUDE.md,12,Other-Repo owns over-there.sh,MISPLACED,belongs to Other-Repo,move to its repo'
ec 0 "misplaced_class_is_accepted" "$PY" "$LED" summary --repo "$r" "$tmp/ledger.csv"
has "misplaced_bytes_are_to_move_not_removable" "removable_now_bytes=0	move_bytes=41"
led 'M-1,CLAUDE.md,12,Other-Repo owns over-there.sh,MISPLACED,,move to its repo'
ec 4 "misplaced_without_evidence_is_rejected" "$PY" "$LED" check --repo "$r" "$tmp/ledger.csv"
led 'D-1,CLAUDE.md,5,Run gone.sh first,DUPLICATE,docs/extra.md:1,delete'
ec 0 "duplicate_of_a_file_outside_the_ledger_is_accepted" "$PY" "$LED" check --repo "$r" "$tmp/ledger.csv"
led 'D-1,CLAUDE.md,5,Run gone.sh first,DUPLICATE,docs/nope.md,delete'
ec 4 "duplicate_naming_no_id_and_no_file_is_rejected" "$PY" "$LED" check --repo "$r" "$tmp/ledger.csv"
"$PY" -c "import sys; open(sys.argv[1], 'w', newline='\n').write('line\n' * 30)" "$r/docs/long.md"
led 'W-1,docs/long.md,1-30,thirty lines as one claim,POINTER,,keep'
ec 0 "summary, one wide claim" "$PY" "$LED" summary --repo "$r" "$tmp/ledger.csv"
has "claim_over_25_lines_is_flagged_as_wide" "#wide	W-1	docs/long.md	1-30"
ec 0 "summary, wide limit raised" "$PY" "$LED" summary --max-range 40 --repo "$r" "$tmp/ledger.csv"
hasnt "wide_limit_is_adjustable" "#wide"
rm "$r/docs/long.md"
printf '| Dir | Purpose |
|---|---|
| src | code |
' > "$r/docs/table.md"
led 'T-1,docs/table.md,3,src holds code,POINTER,,keep'
ec 0 "summary of a table ledger" "$PY" "$LED" summary --repo "$r" "$tmp/ledger.csv"
has "table_header_row_is_not_an_uncovered_claim" "content_lines=1	uncovered=0"
# target_bytes: a kept claim that will be shortened, so the forecast can include it.
ledt() { printf 'id,file,lines,claim,class,evidence,action,target_bytes\n%s\n' "$1" > "$tmp/ledger.csv"; }
ledt 'S-1,CLAUDE.md,5,real.py location,POINTER,,shorten,30
S-2,CLAUDE.md,12,Other-Repo owns over-there.sh,MISPLACED,belongs to Other-Repo,move to its repo,'
ec 0 "summary, a kept claim with a target size" "$PY" "$LED" summary --repo "$r" "$tmp/ledger.csv"
has "target_bytes_feeds_a_shorten_figure" "shorten_bytes=40"
has "forecast_adds_removable_move_and_shorten" "forecast_bytes=81"
ledt 'S-1,CLAUDE.md,5,Run gone.sh first,STALE,path absent: scripts/gone.sh,stub: other docs cite it,20'
ec 0 "summary, a removable claim kept as a stub" "$PY" "$LED" summary --repo "$r" "$tmp/ledger.csv"
has "stubbed_claim_is_shortened_not_removed" "removable_now_bytes=0	move_bytes=0	shorten_bytes=50"
ledt 'S-1,CLAUDE.md,5,real.py location,POINTER,,shorten,lots'
ec 4 "target_bytes_must_be_a_number" "$PY" "$LED" check --repo "$r" "$tmp/ledger.csv"
ledt 'S-1,CLAUDE.md,5,real.py location,POINTER,,shorten,900'
ec 4 "target_bytes_above_the_current_size_is_rejected" "$PY" "$LED" check --repo "$r" "$tmp/ledger.csv"
# The same ledger over a CRLF checkout gives the same bytes.
ledt 'S-1,CLAUDE.md,5,real.py location,POINTER,,keep,'
ec 0 "summary over a CRLF checkout" "$PY" "$LED" summary --repo "$tmp/crlf" "$tmp/ledger.csv"
has "ledger_counts_crlf_lines_as_lf" "bytes=70"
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

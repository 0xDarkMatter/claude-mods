#!/usr/bin/env bash
# Offline self-test for fineprint: a prose skill, so the checks are structural. The frontmatter
# contract, the order of the body (hard rules before procedure), and that every link and
# resource the body names exists.
#
# Usage:   tests/run.sh
# Input:   none.
# Output:  TAP-ish progress on stderr; final PASS/FAIL line.
# Exit:    0 all pass, 1 any failure.
#
# Examples:
#   tests/run.sh
#   bash skills/fineprint/tests/run.sh
set -uo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
fail=0; pass=0
note() { printf '  %s %s\n' "$1" "$2" >&2; }
ok()   { pass=$((pass+1)); note "ok  " "$1"; }
bad()  { fail=$((fail+1)); note "FAIL" "$1"; }
skill="$here/SKILL.md"

# CONTRACT: these require `name: fineprint`, `license: MIT` and `metadata.author: claude-mods`.
# A trim lane editing the frontmatter must keep them or change these assertions.
grep -q '^name: fineprint$' "$skill" && ok "name matches directory" || bad "name != fineprint"
grep -q '^license: MIT$' "$skill" && ok "license: MIT" || bad "missing license"
grep -q '^  author: claude-mods$' "$skill" && ok "metadata.author" || bad "missing metadata.author"

# line_of PATTERN: line number of the first line matching it, or 0.
line_of() { awk -v p="$1" '$0 ~ p {print NR; f=1; exit} END {if (!f) print 0}' "$skill"; }
before() { local a b; a="$(line_of "$1")"; b="$(line_of "$2")"
  if [ "$a" -gt 0 ] && [ "$b" -gt 0 ] && [ "$a" -lt "$b" ]; then ok "$3"; else bad "$3 (lines $a, $b)"; fi; }
before '^## Hard rules' '^## Procedure' "hard_rules_come_before_the_procedure"
before '^## Labels' '^## Procedure' "labels_are_defined_before_they_are_used"
for l in proven exhaustive bounded sampled counterexample unchecked; do
  grep -q "^| \`$l\` |" "$skill" && ok "label defined: $l" || bad "label missing from the table: $l"
done
grep -q 'Confirm inferred rules before checking them' "$skill" && ok "inferred_rules_are_confirmed_first" || bad "confirm-first rule missing"
# Every relative link in the body resolves to a file on disk. Sibling-skill links are
# checked only when the sibling folder is present, so the skill still passes copied alone.
while IFS= read -r link; do
  [ -n "$link" ] || continue
  case "$link" in
    ../*) [ -d "$here/$(dirname "$link")" ] || continue ;;
  esac
  [ -e "$here/$link" ] && ok "link resolves: $link" || bad "dead link: $link"
done <<< "$(grep -o '](\.\{0,2\}/\{0,1\}[A-Za-z][^)#]*' "$skill" | cut -c3- | grep -v '^http' | sort -u)"
for f in "$here"/references/*.md "$here"/assets/* "$here"/scripts/*.py; do
  [ -f "$f" ] || continue
  base="$(basename "$(dirname "$f")")/$(basename "$f")"
  grep -qF "$base" "$skill" && ok "cited: $base" || bad "uncited resource: $base"
done
[ "$(wc -l < "$skill")" -lt 500 ] && ok "body under 500 lines" || bad "SKILL.md is 500 lines or more"
grep -q "Use the \`model\` mode" "$here/references/check-ladder.md" && bad "check-ladder.md still names a 'model' mode that does not exist" || ok "no_reference_to_a_mode_that_does_not_exist"
grep -q 'fails for the right reason' "$skill" && ok "right_reason_rule_present" || bad "right-reason rule missing"

# --- candidates.py: the search patterns, as a script ---
# A *working* python: on Windows `python3` can be a Store stub that exits nonzero.
PY=""
for cand in python3 python; do
  if command -v "$cand" >/dev/null 2>&1 && "$cand" --version >/dev/null 2>&1; then PY="$cand"; break; fi
done
if [ -z "$PY" ]; then echo "SKIP: no working python interpreter; script checks not run" >&2
else
  CAND="$here/scripts/candidates.py"
  tmp="$(mktemp -d)"
  trap 'rm -rf "$tmp"' EXIT
  ec() { local want="$1" lbl="$2"; shift 2; "$@" >"$tmp/out" 2>"$tmp/err"; local got=$?
    if [ "$got" = "$want" ]; then ok "$lbl (exit $got)"; else bad "$lbl: exit $got, wanted $want: $(head -c 300 "$tmp/out") $(tail -c 300 "$tmp/err")"; fi; }
  # hit FAMILY FILE LINE / miss FAMILY FILE LINE: a TSV row with exactly that family, path and line.
  hit()  { if awk -F'\t' -v f="$1" -v p="$2" -v l="$3" '$1==f && $2==p && $3==l {x=1} END {exit !x}' "$tmp/out"; then ok "$4"; else bad "$4: no $1 row at $2:$3 in: $(grep -F -- "$2" "$tmp/out" | cut -f1-3 | tr '\t\n' ' ;')"; fi; }
  miss() { if awk -F'\t' -v f="$1" -v p="$2" -v l="$3" '$1==f && $2==p && $3==l {x=1} END {exit !x}' "$tmp/out"; then bad "$4: unexpected $1 row at $2:$3"; else ok "$4"; fi; }
  r="$tmp/repo"; mkdir -p "$r/src/billing" "$r/src/ui" "$r/node_modules/dep"
  cat > "$r/src/billing/charge.ts" <<'TSEOF'
// amount must never be negative here
const price = items[0]!.price;
const name = user!.name;
try { send() } catch {}
try { send() } catch (e) { }
try { send() } catch {
  // nothing to do
}
if (a !== b) { retry() }
const loose = value as any;
const must = 1;
try { send() } catch (e) { log(e) }
TSEOF
  printf 'try:\n    f()\nexcept ValueError:\n    pass\nassert total > 0\n' > "$r/src/billing/tally.py"
  printf '// the list is always sorted\nconst first = rows[0];\n' > "$r/src/ui/table.ts"
  printf '// must not be scanned\nconst x = y!.z;\n' > "$r/node_modules/dep/index.ts"

  ec 0 "candidates --help" "$PY" "$CAND" --help
  grep -qF "Examples:" "$tmp/out" && ok "candidates --help lists examples" || bad "no Examples in --help"
  ec 0 "candidates on the fixture" "$PY" "$CAND" --repo "$r"
  hit  obligation src/billing/charge.ts 1 "obligation_word_in_a_comment_is_a_candidate"
  miss obligation src/billing/charge.ts 11 "obligation_word_used_as_an_identifier_is_not"
  hit  ts-trust src/billing/charge.ts 3 "non_null_assertion_is_a_trust_me_candidate"
  hit  ts-trust src/billing/charge.ts 10 "cast_to_any_is_a_trust_me_candidate"
  miss ts-trust src/billing/charge.ts 9 "strict_inequality_is_not_a_non_null_assertion"
  hit  ts-index-assert src/billing/charge.ts 2 "index_assertion_is_listed_in_its_own_family"
  miss ts-trust src/billing/charge.ts 2 "index_assertion_is_kept_out_of_the_trust_me_family"
  hit  swallowed src/billing/charge.ts 4 "empty_catch_without_a_binding_is_found"
  hit  swallowed src/billing/charge.ts 5 "empty_catch_with_a_binding_is_found"
  hit  swallowed src/billing/charge.ts 6 "catch_holding_only_a_comment_is_found"
  miss swallowed src/billing/charge.ts 12 "catch_that_handles_the_error_is_not_swallowed"
  hit  swallowed src/billing/tally.py 3 "python_except_pass_is_found"
  hit  python-trust src/billing/tally.py 5 "python_assert_is_a_trust_me_candidate"
  hit  first-element src/ui/table.ts 2 "first_element_access_is_a_candidate"
  grep -qF "node_modules" "$tmp/out" && bad "dependency directory was scanned" || ok "dependency_directories_are_skipped"
  ec 0 "candidates --path narrows" "$PY" "$CAND" --repo "$r" --path 'src/billing'
  grep -qF "src/ui/" "$tmp/out" && bad "--path let another path through" || ok "path_filter_keeps_only_the_named_path"
  ec 0 "candidates --count" "$PY" "$CAND" --repo "$r" --count
  grep -q "^swallowed	4	2$" "$tmp/out" && ok "count_gives_hits_and_files_per_family" || bad "count row for swallowed wrong: $(grep swallowed "$tmp/out" | tr '\t' ' ')"
  ec 0 "candidates --max caps each family" "$PY" "$CAND" --repo "$r" --family swallowed --max 2
  [ "$(grep -c '^swallowed' "$tmp/out")" = 2 ] && ok "max_caps_the_rows_per_family" || bad "--max 2 printed $(grep -c '^swallowed' "$tmp/out") rows"
  grep -qF "2 of 4" "$tmp/err" && ok "a_cut_is_announced_with_both_numbers" || bad "cut not announced: $(tail -c 200 "$tmp/err")"
  ec 0 "candidates --json" "$PY" "$CAND" --repo "$r" --json
  "$PY" -c "import json,sys; d=json.load(open(sys.argv[1])); assert d['meta']['schema'].endswith('candidates/v1') and d['meta']['count'] == len(d['data']['rows']) > 0" \
    "$tmp/out" 2>/dev/null && ok "json envelope" || bad "json envelope wrong"
  ec 2 "unknown family is a usage error" "$PY" "$CAND" --repo "$r" --family nope
  ec 3 "missing repo exits 3" "$PY" "$CAND" --repo "$tmp/none"
fi

echo >&2
if [ "$fail" -eq 0 ]; then echo "PASS: fineprint ($pass checks)" >&2; exit 0
else echo "FAIL: fineprint ($fail failed, $pass passed)" >&2; exit 1; fi

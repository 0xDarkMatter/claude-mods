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

echo >&2
if [ "$fail" -eq 0 ]; then echo "PASS: fineprint ($pass checks)" >&2; exit 0
else echo "FAIL: fineprint ($fail failed, $pass passed)" >&2; exit 1; fi

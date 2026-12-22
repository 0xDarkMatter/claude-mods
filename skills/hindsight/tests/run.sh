#!/usr/bin/env bash
# Offline self-test for hindsight: the fix-commit miner and the fails-without /
# passes-with proof, against a throwaway git repo.
#
# Usage:   tests/run.sh
# Input:   none. Builds a temp git repo; no network, no model calls.
# Output:  TAP-ish progress on stderr; final PASS/FAIL line.
# Exit:    0 all pass (or skipped when no python exists), 1 any failure.
#
# Examples:
#   tests/run.sh
#   bash skills/hindsight/tests/run.sh
set -uo pipefail
unset WORKTREE_ROOT   # verify-history makes its own scratch worktree under the temp dir
unset PYTHONDONTWRITEBYTECODE PYTHONPYCACHEPREFIX   # write bytecode as CI does, whatever this machine sets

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

FIX="$here/scripts/fix-commits.py"
VER="$here/scripts/verify-history.py"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

ec() { local want="$1" lbl="$2"; shift 2; "$@" >"$tmp/out" 2>"$tmp/err"; local got=$?
  if [ "$got" = "$want" ]; then ok "$lbl (exit $got)"; else bad "$lbl: exit $got, wanted $want: $(head -c 300 "$tmp/out") $(tail -c 300 "$tmp/err")"; fi; }
has()   { if grep -qF -- "$2" "$tmp/out"; then ok "$1"; else bad "$1: no '$2' in: $(head -c 400 "$tmp/out")"; fi; }
hasnt() { if grep -qF -- "$2" "$tmp/out"; then bad "$1: found '$2'"; else ok "$1"; fi; }

# --- structure ---
# CONTRACT: these require `name: hindsight`, `license: MIT` and `metadata.author:
# claude-mods`. A trim lane editing the frontmatter must keep them or change these assertions.
skill="$here/SKILL.md"
grep -q '^name: hindsight$' "$skill" && ok "name matches directory" || bad "name != hindsight"
grep -q '^license: MIT$' "$skill" && ok "license: MIT" || bad "missing license"
grep -q '^  author: claude-mods$' "$skill" && ok "metadata.author" || bad "missing metadata.author"
for f in "$here"/references/*.md "$here"/assets/* "$here"/scripts/*.py; do
  [ -f "$f" ] || continue
  base="$(basename "$(dirname "$f")")/$(basename "$f")"
  grep -qF "$base" "$skill" && ok "cited: $base" || bad "uncited resource: $base"
done
for s in "$FIX" "$VER"; do
  ec 0 "$(basename "$s") --help" "$PY" "$s" --help
  has "$(basename "$s") --help lists examples" "Examples:"
done

# --- a throwaway repo with one real fix in its history ---
if ! command -v git >/dev/null 2>&1; then
  echo "SKIP (partial): git not available; history checks not run" >&2
else
r="$tmp/repo"; mkdir -p "$r/tests" "$r/docs"
g() { git -C "$r" -c user.name=t -c user.email=t@example.invalid -c commit.gpgsign=false -c core.autocrlf=false "$@" >/dev/null 2>&1; }
git init -q -b main "$r" 2>/dev/null || { git init -q "$r"; git -C "$r" checkout -q -b main; }
# The in-place runs leave __pycache__ here. Without this, a later `add -A` commits it, the
# next run rewrites the .pyc, and the clean-tree checks blame the revert (red in CI only).
printf '__pycache__/\n' >> "$r/.git/info/exclude"
printf 'def total(cart):\n    return sum(cart) / len(cart) * len(cart)\n' > "$r/cart.py"
printf 'notes\n' > "$r/docs/notes.md"
g add -A; g commit -m "feat: Add cart total"
printf 'def total(cart):\n    if not cart:\n        return 0\n    return sum(cart)\n' > "$r/cart.py"
printf 'import sys\nsys.path.insert(0, ".")\nfrom cart import total\nassert total([]) == 0\n' > "$r/tests/test_cart.py"
g add -A; g commit -m "fix(cart): Total of an empty cart"
fixsha="$(git -C "$r" rev-parse HEAD)"
printf 'notes two\n' > "$r/docs/notes.md"; g add -A; g commit -m "fix: typo in the notes"
printf 'VERSION = 2\n' > "$r/version.py"; g add -A; g commit -m "chore: prefix the version"
printf 'VERSION = 3\n' > "$r/version.py"; g add -A; g commit -m "docs: fix wording in the version comment"
printf 'notes three
' > "$r/docs/notes.md"; g add -A; g commit -m "fix: Handle the notes edge case"

# --- fix-commits ---
ec 0 "fix-commits runs" "$PY" "$FIX" --repo "$r"
has "behaviour_fix_is_a_candidate" "Total of an empty cart"
hasnt "typo_fix_is_not_a_candidate" "typo in the notes"
hasnt "fix_touching_only_docs_is_not_a_candidate" "notes edge case"
hasnt "prefix_does_not_match_fix_as_a_word" "prefix the version"
hasnt "wording_fix_without_tests_is_not_a_candidate" "fix wording"
awk -F'\t' -v s="$fixsha" '$1==s && $4==1 && $5==1 && $6=="fix" {f=1} END {exit !f}' "$tmp/out" \
  && ok "candidate_row_counts_one_code_and_one_test_file" || bad "candidate row wrong: $(tr '\t' ' ' < "$tmp/out")"
ec 0 "path filter with no match is an empty list" "$PY" "$FIX" --repo "$r" --path docs
[ ! -s "$tmp/out" ] && ok "path_filter_excludes_other_paths" || bad "path filter leaked: $(head -c 200 "$tmp/out")"
ec 3 "fix-commits outside a repo exits 3" "$PY" "$FIX" --repo "$tmp"
ec 2 "zero max is a usage error" "$PY" "$FIX" --repo "$r" --max 0

# --- verify-history ---
printf 'from cart import total\nassert total([]) == 0, "total_is_defined"\n' > "$r/prop_strong.py"
printf 'from cart import total\nassert total([2, 3]) == 5\n' > "$r/prop_weak.py"
printf 'assert False, "always red"\n' > "$r/prop_broken.py"
before="$(git -C "$r" worktree list | wc -l)"
ec 0 "test_that_fails_without_the_fix_is_verified" "$PY" "$VER" --repo "$r" --fix "$fixsha" --carry prop_strong.py -- "$PY" prop_strong.py
has "verified_by_revert_on_head" "method	revert-on-head"
ec 10 "test_that_passes_without_the_fix_is_too_weak" "$PY" "$VER" --repo "$r" --fix "$fixsha" --carry prop_weak.py -- "$PY" prop_weak.py
ec 11 "test_that_fails_with_the_fix_shows_nothing_about_history" "$PY" "$VER" --repo "$r" --fix "$fixsha" --carry prop_broken.py -- "$PY" prop_broken.py
ec 0 "expect_matching_the_failure_is_verified" "$PY" "$VER" --repo "$r" --fix "$fixsha" --carry prop_strong.py --expect ZeroDivisionError -- "$PY" prop_strong.py
ec 13 "failure_for_another_reason_is_not_verified" "$PY" "$VER" --repo "$r" --fix "$fixsha" --carry prop_strong.py --expect "no such text" -- "$PY" prop_strong.py
# The fix commit shipped this test, so taking the fix out takes the test out too
# unless --carry puts today's copy back.
ec 0 "carried_test_from_the_fix_commit_survives_the_revert" "$PY" "$VER" --repo "$r" --fix "$fixsha" --carry tests/test_cart.py --expect ZeroDivisionError -- "$PY" tests/test_cart.py
has "carried_tracked_test_still_uses_revert_on_head" "method	revert-on-head"
ec 0 "carried_test_survives_an_in_place_revert" "$PY" "$VER" --repo "$r" --fix "$fixsha" --in-place --carry tests/test_cart.py --expect ZeroDivisionError -- "$PY" tests/test_cart.py
[ -z "$(git -C "$r" status --porcelain --untracked-files=no)" ] && ok "in_place_carry_leaves_the_tree_clean" || bad "in-place carry left changes"
after="$(git -C "$r" worktree list | wc -l)"
[ "$before" = "$after" ] && ok "scratch_worktrees_are_removed" || bad "worktrees left behind: $before -> $after"
head_before="$(git -C "$r" rev-parse HEAD)"
ec 0 "in_place_run_is_verified" "$PY" "$VER" --repo "$r" --fix "$fixsha" --in-place -- "$PY" prop_strong.py
[ -z "$(git -C "$r" status --porcelain --untracked-files=no)" ] && [ "$(git -C "$r" rev-parse HEAD)" = "$head_before" ] \
  && ok "in_place_run_restores_the_tree_and_head" || bad "in-place left the tree changed: $(git -C "$r" status --porcelain | head -3)"
printf 'VERSION = 4\n' > "$r/version.py"
ec 5 "in_place_refuses_a_dirty_tree" "$PY" "$VER" --repo "$r" --fix "$fixsha" --in-place -- "$PY" prop_strong.py
grep -q 'VERSION = 4' "$r/version.py" && ok "refusal_leaves_the_dirty_file_alone" || bad "dirty file was changed"
git -C "$r" checkout -q -- version.py
# The code moves on after the fix, so the revert conflicts and the parent commit is used.
printf 'def total(cart):\n    if not cart:\n        return 0\n    return float(sum(cart))\n' > "$r/cart.py"
g add -A; g commit -m "refactor: Totals are floats"
ec 0 "conflicting_revert_falls_back_to_the_parent_commit" "$PY" "$VER" --repo "$r" --fix "$fixsha" --carry prop_strong.py -- "$PY" prop_strong.py
has "fallback_method_is_reported" "method	parent-checkout"
grep -qF -- "--expect" "$tmp/err" && ok "parent_checkout_without_expect_warns_about_the_reason" || bad "no --expect warning on a parent-checkout verdict"
ec 12 "in_place_cannot_fall_back_so_it_is_not_verifiable" "$PY" "$VER" --repo "$r" --fix "$fixsha" --in-place -- "$PY" prop_strong.py
[ -z "$(git -C "$r" status --porcelain --untracked-files=no)" ] && ok "failed_in_place_revert_is_undone" || bad "conflicted revert left behind"
ec 3 "unknown commit exits 3" "$PY" "$VER" --repo "$r" --fix deadbeefdeadbeef -- "$PY" prop_strong.py
ec 3 "missing carry path exits 3" "$PY" "$VER" --repo "$r" --fix "$fixsha" --carry nope.py -- "$PY" prop_strong.py
ec 2 "no test command is a usage error" "$PY" "$VER" --repo "$r" --fix "$fixsha"
ec 2 "bad --expect regex is a usage error" "$PY" "$VER" --repo "$r" --fix "$fixsha" --expect "(" -- "$PY" prop_strong.py
fi

echo >&2
if [ "$fail" -eq 0 ]; then echo "PASS: hindsight ($pass checks)" >&2; exit 0
else echo "FAIL: hindsight ($fail failed, $pass passed)" >&2; exit 1; fi

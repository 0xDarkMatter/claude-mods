#!/usr/bin/env bash
# claude-mods :: tests/packs.sh
#
# WHY THIS EXISTS
#   .claude-plugin/marketplace.json publishes the skills as rack packs: cm-* plugin
#   entries that each list a subset of skills/. Nothing else checks that list -
#   `claude plugin validate` passes an entry that names a missing folder (verified
#   2.1.303) - so without this gate a new skill silently ships in no pack, and a
#   renamed one leaves a dead path. The rules, and why a pack entry has the shape it
#   has, are in the header of tests/packs.py; the design is docs/PACKS.md.
#
#   The frontmatter is read with the spec gate's own parser (skills-ref, same pins as
#   tests/spec.sh - bump the two together), so the listing-character counts here and
#   the frontmatter the spec gate accepts cannot disagree.
#
# Usage:  bash tests/packs.sh            check
#         bash tests/packs.sh --write    regenerate the table in docs/PACKS.md, then check
# Input:  argv only.
# Output: stdout: one PASS line, or one FAIL line per finding.
# Exit:   0 clean, 1 findings or the gate could not run, 2 usage
#
# Examples:
#   bash tests/packs.sh
#   bash tests/packs.sh --write && git diff docs/PACKS.md

set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

# Same pins as tests/spec.sh (rules/supply-chain.md: exact versions, past the cooldown).
SKILLS_REF_VERSION="0.1.1"
EXCLUDE_NEWER="2026-09-28T00:00:00Z"

write=()
case "${1:-}" in
    "") ;;
    --write) write=(--write) ;;
    -h|--help) sed -n '2,25p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "usage: tests/packs.sh [--write]" >&2; exit 2 ;;
esac

if ! command -v uv >/dev/null 2>&1; then
    echo "FAIL: uv not found - the packs gate reads frontmatter with skills-ref through uv (https://docs.astral.sh/uv/)"
    exit 1
fi

rc=0
uv run --quiet --no-project --exclude-newer "$EXCLUDE_NEWER" \
    --with "skills-ref==$SKILLS_REF_VERSION" \
    --with "strictyaml==1.7.3" \
    --with "click==8.5.0" \
    python "$SCRIPT_DIR/packs.py" "$PROJECT_DIR" ${write[@]+"${write[@]}"} || rc=$?

case "$rc" in
    0)  exit 0 ;;
    10) exit 1 ;;
    *)  echo "FAIL: could not run the packs gate through uv (exit $rc) - offline, or uv too old for --exclude-newer?"
        exit 1 ;;
esac

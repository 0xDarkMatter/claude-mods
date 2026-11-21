#!/usr/bin/env bash
# claude-mods :: tests/install-copy.sh
#
# WHY THIS EXISTS
#   The copy install (scripts/install.sh, scripts/install.ps1) and the rack packs in
#   .claude-plugin/marketplace.json are two independent ways to get these skills. People
#   who never use packs must see no change: the installers copy every skills/<name>
#   folder (and skills/_lib) to <CLAUDE_DIR>/skills byte for byte, and nothing about
#   packs or plugins reaches the install target. This suite pins that, so a later
#   "install only the packs you picked" idea has to change this test on purpose.
#
#   A pack's plugin root is skills/ itself, so "the installed skills tree equals
#   skills/" is also the statement that a pack and a copy install lay skills out the
#   same way (docs/PACKS.md).
#
# Usage:  bash tests/install-copy.sh
# Input:  none. Installs into a mktemp dir through CLAUDE_DIR; HOME points there too,
#         so the real ~/.claude is never read or written.
# Output: stdout: one line per check, then a summary.
# Exit:   0 all checks pass, 1 a check failed, 5 jq missing (install.sh needs it)
#
# Examples:
#   bash tests/install-copy.sh
#   bash tests/install-copy.sh --help

set -uo pipefail

case "${1:-}" in
    -h|--help) sed -n '2,24p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
esac

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(dirname "$SCRIPT_DIR")"
command -v jq >/dev/null 2>&1 || { echo "FAIL: jq not found (scripts/install.sh needs it)"; exit 5; }

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
pass=0; fail=0
ok() { echo "  ok   $1"; pass=$((pass + 1)); }
no() { echo "  FAIL $1"; fail=$((fail + 1)); }

# verify <label> <install-dir>: the assertions both installers must meet.
verify() {
    local label="$1" dir="$2" repo_set inst_set diff_out leaked
    # Folder set: every skills/* directory (skills and _lib), nothing more, nothing less.
    # A plain glob, not `ls`: one process start per call matters on Git Bash.
    repo_set="$(cd "$ROOT/skills" && printf '%s\n' */ | sort)"
    inst_set="$(cd "$dir/skills" 2>/dev/null && printf '%s\n' */ | sort)"
    if [ "$repo_set" = "$inst_set" ]; then ok "$label: installed skill folders match skills/ ($(grep -c . <<< "$repo_set"))"
    else no "$label: installed skill folders differ from skills/"; diff <(echo "$repo_set") <(echo "$inst_set") | head -10; fi

    # Content: byte for byte, CR ignored (install.ps1 strips CRs from shell scripts on
    # purpose, and a checkout may hold CRLF where the index holds LF - AGENTS.md Landmines).
    diff_out="$(diff -r --strip-trailing-cr "$ROOT/skills" "$dir/skills" 2>&1 | head -10)"
    if [ -z "$diff_out" ]; then ok "$label: every installed skill file matches the repo"
    else no "$label: installed skill files differ"; echo "$diff_out"; fi

    # Nothing about packs or plugins lands in the target.
    leaked="$(cd "$dir" && find . \( -name '.claude-plugin' -o -name 'marketplace.json' -o -name 'plugin.json' -o -name 'PACKS.md' -o -name 'plugins' \) -not -path './skills/*' 2>/dev/null | head -5)"
    if [ -z "$leaked" ]; then ok "$label: no plugin or pack file in the install target"
    else no "$label: plugin or pack files were installed: $leaked"; fi

    if [ -f "$dir/settings.json" ] && jq -e 'has("enabledPlugins") or has("extraKnownMarketplaces")' "$dir/settings.json" >/dev/null 2>&1; then
        no "$label: settings.json gained enabledPlugins or extraKnownMarketplaces"
    else ok "$label: settings.json enables no plugin and adds no marketplace"; fi
}

echo "install-copy: scripts/install.sh"
mkdir -p "$TMP/sh-home"
rc=0
HOME="$TMP/sh-home" USERPROFILE="$TMP/sh-home" CLAUDE_DIR="$TMP/sh" bash "$ROOT/scripts/install.sh" > "$TMP/sh.log" 2>&1 || rc=$?
if [ "$rc" -eq 0 ]; then ok "install.sh exits 0"; else no "install.sh exited $rc"; tail -5 "$TMP/sh.log"; fi
verify "install.sh" "$TMP/sh"
if [ -z "$(cd "$TMP/sh-home" && find . -mindepth 1 2>/dev/null | head -1)" ]; then ok "install.sh wrote nothing outside CLAUDE_DIR"
else no "install.sh wrote under HOME despite CLAUDE_DIR"; fi

# install.ps1 is the Windows installer. `pwsh` on PATH does not mean Windows (GitHub's
# Ubuntu runners ship it), so gate on the host, as AGENTS.md Landmines says.
if command -v pwsh >/dev/null 2>&1 && [ "$(pwsh -NoProfile -Command '[Environment]::OSVersion.Platform' 2>/dev/null | tr -d '\r')" = "Win32NT" ]; then
    echo "install-copy: scripts/install.ps1"
    rc=0
    # -Force: the staleness guard compares this checkout with main and refuses an
    # install from a stale tree; that guard has its own suite (tests/install-guard.sh).
    CLAUDE_DIR="$(cygpath -w "$TMP/ps" 2>/dev/null || echo "$TMP/ps")" pwsh -NoProfile -File "$ROOT/scripts/install.ps1" -Force > "$TMP/ps.log" 2>&1 || rc=$?
    if [ "$rc" -eq 0 ]; then ok "install.ps1 exits 0"; else no "install.ps1 exited $rc"; tail -5 "$TMP/ps.log"; fi
    verify "install.ps1" "$TMP/ps"
else
    echo "install-copy: scripts/install.ps1 skipped (not a Windows host with pwsh)"
fi

echo "install-copy: $pass passed, $fail failed"
[ "$fail" -eq 0 ]

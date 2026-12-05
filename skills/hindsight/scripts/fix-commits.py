#!/usr/bin/env python3
"""List the bug-fix commits in a repo's history, as candidates for property tests.

One `git log` pass. A commit is a candidate when its subject reads like a fix
(fix, bug, regression, hotfix, revert, crash, an issue reference with closes/fixes)
and it touched at least one file that is not documentation. The list is where the
mining starts, not a verdict: a model reads each candidate and decides whether a
general rule sits behind it.

Usage:   fix-commits.py [OPTIONS]
Input:   --repo DIR       repository (default: current directory)
         --since WHEN     passed to git log --since (e.g. "1 year ago", 2026-01-01)
         --max N          newest N candidates (default 100)
         --path PATH      only commits touching PATH (repeatable)
         --json           envelope on stdout
Output:  stdout -- TSV: commit, parent, date, code_files, test_files, kind, subject
         kind is `fix` or `revert`. test_files > 0 means the fix shipped with a
         test change, which is the cheapest place to read what the bug was.
Stderr:  how many commits were scanned and where the list stops.
Exit:    0 ok (an empty list is ok), 2 usage, 3 not a git repository,
         5 git not installed

Examples:
  fix-commits.py --repo . --since "1 year ago"
  fix-commits.py --path src/billing --max 30
  fix-commits.py --json | jq '.data[] | select(.test_files == 0) | .commit'
"""
import argparse
import json
import re
import shutil
import subprocess
import sys

SCHEMA = "claude-mods.hindsight.fix-commits/v1"
FIX_RE = re.compile(
    r"(^|[\s(\[:/])(fix(e[sd])?|bug(fix)?|hotfix|regression|crash(e[sd])?|revert(s|ed)?)([\s)\]:(!,.]|$)"
    r"|\b(closes?|resolves?)\s+#\d+", re.I)
NOT_BUG_RE = re.compile(r"\b(typo|lint|format(ting)?|whitespace|changelog|readme|docs?|comment|wording|copy)\b", re.I)
DOC_RE = re.compile(r"\.(md|mdx|rst|txt|adoc)$|(^|/)(docs?|changelog|licen[sc]e)(/|$)", re.I)
TEST_RE = re.compile(r"(^|/)(tests?|spec|__tests__|e2e)(/|$)|(_test|\.test|\.spec|_spec)\.[a-z]+$|(^|/)test_[^/]+$", re.I)
SEP = "\x1e"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", default=".")
    ap.add_argument("--since")
    ap.add_argument("--max", type=int, default=100)
    ap.add_argument("--path", action="append", default=[])
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    def fail(code, kind, msg):
        if args.json:
            print(json.dumps({"error": {"code": kind, "message": msg, "details": {}}}))
        print(f"fix-commits: {msg}", file=sys.stderr)
        return code

    if args.max < 1:
        return fail(2, "USAGE", "--max must be 1 or more")
    if not shutil.which("git"):
        return fail(5, "PRECONDITION", "git is not installed or not on PATH")
    cmd = ["git", "-C", args.repo, "log", "--no-merges", "--name-only",
           f"--format={SEP}%H%x09%P%x09%cs%x09%s"]
    if args.since:
        cmd.append(f"--since={args.since}")
    cmd.append("--")
    cmd.extend(args.path)
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        return fail(3, "NOT_FOUND", f"not a git repository, or git log failed: {proc.stderr.strip()[:200]}")

    rows, scanned = [], 0
    for block in proc.stdout.split(SEP)[1:]:
        lines = block.strip("\n").split("\n")
        head = lines[0].split("\t", 3)
        if len(head) < 4:
            continue
        scanned += 1
        commit, parents, date, subject = head
        if not FIX_RE.search(subject):
            continue
        files = [f for f in lines[1:] if f.strip()]
        tests = [f for f in files if TEST_RE.search(f)]
        code = [f for f in files if not DOC_RE.search(f) and f not in tests]
        if not code and not tests:
            continue                      # documentation-only change
        if NOT_BUG_RE.search(subject) and not tests:
            continue                      # "fix typo", "fix lint": no behaviour behind it
        rows.append({"commit": commit, "parent": parents.split(" ")[0] if parents else "", "date": date,
                     "code_files": len(code), "test_files": len(tests),
                     "kind": "revert" if re.match(r"\s*revert\b", subject, re.I) else "fix",
                     "subject": subject})
        if len(rows) >= args.max:
            break

    if args.json:
        print(json.dumps({"data": rows, "meta": {"count": len(rows), "scanned": scanned, "schema": SCHEMA}}))
    else:
        for r in rows:
            print("\t".join(str(r[k]) for k in ("commit", "parent", "date", "code_files", "test_files", "kind", "subject")))
    oldest = rows[-1]["date"] if rows else "n/a"
    print(f"fix-commits: {len(rows)} candidate(s) from {scanned} commits scanned; oldest listed {oldest}"
          + (f"; stopped at --max {args.max}" if len(rows) >= args.max else ""), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())

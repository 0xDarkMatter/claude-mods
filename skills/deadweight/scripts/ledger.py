#!/usr/bin/env python3
"""Check a context-audit claims ledger and total it by class.

The ledger is written by a model, one row per claim found in an instruction file.
This script does the parts a model should not do by hand: it rejects a malformed or
self-contradicting ledger, counts claims and bytes per class, and reports the lines
of each audited file that NO claim covers, which is where skipped claims hide.

Usage:   ledger.py check   [--repo DIR] [--json] <LEDGER.csv>
         ledger.py summary [--repo DIR] [--json] <LEDGER.csv>
Input:   LEDGER.csv with a header row holding at least:
           id, file, lines, claim, class, evidence, action
         `lines` is N or N-M (1-based, inclusive); `file` is relative to --repo.
         Extra columns are kept and ignored.
Output:  check   -- one line per problem: id, problem (nothing when clean)
         summary -- TSV: class, claims, bytes, share; then per-file coverage rows
         --json wraps either in {"data": ..., "meta": ...}
Stderr:  the verdict line and usage errors.
Exit:    0 ok, 2 usage, 3 ledger or repo not found, 4 ledger invalid
         (summary also exits 4: totals from an invalid ledger would mislead)

CLASSES: RESTATES STALE ENFORCEABLE POINTER RATIONALE SAFETY JUDGMENT DUPLICATE
RULES CHECKED:
  - ids unique; class is one of the eight; file exists; line range inside the file
  - RESTATES, STALE, ENFORCEABLE and DUPLICATE carry evidence (an unevidenced
    STALE is a guess, and a guess deletes text)
  - a DUPLICATE's evidence names the id it duplicates; that id exists and is not
    itself a DUPLICATE (or both copies would be deleted)
  - a SAFETY claim's action is never a deletion

Examples:
  ledger.py check .deadweight/ledger.csv
  ledger.py summary --repo . .deadweight/ledger.csv
  ledger.py summary --json .deadweight/ledger.csv | jq '.data.classes'
"""
import argparse
import csv
import json
import os
import re
import sys

SCHEMA = "claude-mods.deadweight.ledger/v1"
CLASSES = ("RESTATES", "STALE", "ENFORCEABLE", "POINTER", "RATIONALE", "SAFETY", "JUDGMENT", "DUPLICATE")
REQUIRED = ("id", "file", "lines", "claim", "class", "evidence", "action")
NEEDS_EVIDENCE = ("RESTATES", "STALE", "ENFORCEABLE", "DUPLICATE")
REMOVABLE = ("RESTATES", "STALE", "DUPLICATE")
DELETE_RE = re.compile(r"^\s*(delete|remove|drop|prune|cut)\b", re.I)
RANGE_RE = re.compile(r"^\s*(\d+)\s*(?:-\s*(\d+))?\s*$")


def load(path):
    with open(path, encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        header = [h.strip() for h in (reader.fieldnames or [])]
        rows = [{(k or "").strip(): (v or "").strip() for k, v in row.items()} for row in reader]
    return header, rows


def analyse(rows, repo):
    problems, files = [], {}
    ids = {}
    for n, row in enumerate(rows, 2):
        rid = row.get("id", "")
        tag = rid or f"row {n}"
        if not rid:
            problems.append((tag, "empty id"))
        elif rid in ids:
            problems.append((tag, f"duplicate id (also row {ids[rid]})"))
        else:
            ids[rid] = n
    by_id = {r.get("id", ""): r for r in rows}
    for n, row in enumerate(rows, 2):
        tag = row.get("id") or f"row {n}"
        cls = row.get("class", "").upper()
        row["class"] = cls
        row["_bytes"] = 0
        if cls not in CLASSES:
            problems.append((tag, f"unknown class '{row.get('class', '')}'"))
        rel = row.get("file", "")
        path = os.path.join(repo, rel)
        if rel not in files:
            try:
                with open(path, encoding="utf-8", errors="replace") as fh:
                    files[rel] = fh.read().splitlines()
            except OSError:
                files[rel] = None
        lines = files[rel]
        if lines is None:
            problems.append((tag, f"file not found: {rel}"))
        m = RANGE_RE.match(row.get("lines", ""))
        if not m:
            problems.append((tag, f"lines '{row.get('lines', '')}' is not N or N-M"))
        elif lines is not None:
            lo, hi = int(m.group(1)), int(m.group(2) or m.group(1))
            if lo < 1 or hi < lo or hi > len(lines):
                problems.append((tag, f"lines {lo}-{hi} outside {rel} ({len(lines)} lines)"))
            else:
                row["_range"] = (lo, hi)
                row["_bytes"] = sum(len(l.encode("utf-8")) + 1 for l in lines[lo - 1:hi])
        if not row.get("claim"):
            problems.append((tag, "empty claim"))
        if cls in NEEDS_EVIDENCE and not row.get("evidence"):
            problems.append((tag, f"{cls} without evidence"))
        if cls == "DUPLICATE" and row.get("evidence"):
            targets = [t for t in re.split(r"[\s,;]+", row["evidence"]) if t in by_id and t != row.get("id")]
            if not targets:
                problems.append((tag, "DUPLICATE evidence names no other ledger id"))
            elif all(by_id[t].get("class", "").upper() == "DUPLICATE" for t in targets):
                problems.append((tag, f"DUPLICATE of {targets[0]}, which is itself a DUPLICATE: one copy must be kept"))
        if cls == "SAFETY" and DELETE_RE.match(row.get("action", "")):
            problems.append((tag, "SAFETY claim with a deletion action: safety text is never deleted"))
    return problems, files


def summarise(rows, files):
    total = sum(r["_bytes"] for r in rows) or 1
    classes = []
    for cls in CLASSES:
        mine = [r for r in rows if r["class"] == cls]
        b = sum(r["_bytes"] for r in mine)
        classes.append({"class": cls, "claims": len(mine), "bytes": b, "share": round(b / total, 3)})
    coverage = []
    for rel, lines in sorted(files.items()):
        if lines is None:
            continue
        covered = set()
        for r in rows:
            if r.get("file") == rel and "_range" in r:
                covered.update(range(r["_range"][0], r["_range"][1] + 1))
        # Blank lines, headings, rules, table separators and the header row above a
        # separator carry no claim.
        sep = re.compile(r"^\s*\|[\s:|-]+\|\s*$")
        content = [i for i, l in enumerate(lines, 1)
                   if l.strip() and not re.match(r"^\s*(#{1,6}\s|---+\s*$|```)", l) and not sep.match(l)
                   and not (i < len(lines) and l.lstrip().startswith("|") and sep.match(lines[i]))]
        missed = [i for i in content if i not in covered]
        coverage.append({"file": rel, "content_lines": len(content), "uncovered": len(missed),
                         "first_uncovered": missed[:10]})
    removable = sum(c["bytes"] for c in classes if c["class"] in REMOVABLE)
    return {"classes": classes, "coverage": coverage, "claims": len(rows),
            "bytes": sum(r["_bytes"] for r in rows), "removable_now_bytes": removable}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=("check", "summary"))
    ap.add_argument("ledger")
    ap.add_argument("--repo", default=".")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    def fail(code, kind, msg):
        if args.json:
            print(json.dumps({"error": {"code": kind, "message": msg, "details": {}}}))
        print(f"ledger: {msg}", file=sys.stderr)
        return code

    if not os.path.isfile(args.ledger):
        return fail(3, "NOT_FOUND", f"ledger not found: {args.ledger}")
    if not os.path.isdir(args.repo):
        return fail(3, "NOT_FOUND", f"repo not found: {args.repo}")
    try:
        header, rows = load(args.ledger)
    except (csv.Error, UnicodeDecodeError) as exc:
        return fail(4, "VALIDATION", f"cannot parse ledger: {exc}")
    missing = [c for c in REQUIRED if c not in header]
    if missing:
        return fail(4, "VALIDATION", "ledger header lacks: " + ", ".join(missing))

    problems, files = analyse(rows, args.repo)
    if args.mode == "check" or problems:
        if args.json:
            print(json.dumps({"data": [{"id": i, "problem": p} for i, p in problems],
                              "meta": {"count": len(problems), "schema": SCHEMA}}))
        else:
            for i, p in problems:
                print(f"{i}\t{p}")
        print(f"ledger: {len(rows)} claims, {len(problems)} problem(s)", file=sys.stderr)
        return 4 if problems else 0

    data = summarise(rows, files)
    if args.json:
        print(json.dumps({"data": data, "meta": {"count": data["claims"], "schema": SCHEMA}}))
    else:
        for c in data["classes"]:
            print(f"{c['class']}\t{c['claims']}\t{c['bytes']}\t{c['share']}")
        for c in data["coverage"]:
            print(f"#coverage\t{c['file']}\tcontent_lines={c['content_lines']}\tuncovered={c['uncovered']}"
                  f"\tfirst={','.join(map(str, c['first_uncovered']))}")
        print(f"#total\tclaims={data['claims']}\tbytes={data['bytes']}\tremovable_now_bytes={data['removable_now_bytes']}")
    print(f"ledger: {data['claims']} claims, {data['removable_now_bytes']} bytes removable without an eval",
          file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())

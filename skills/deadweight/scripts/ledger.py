#!/usr/bin/env python3
"""Check a deadweight claims ledger and total it by class.

The ledger is written by a model, one row per claim found in an instruction file.
This script does the parts a model should not do by hand: it rejects a malformed or
self-contradicting ledger, counts claims and bytes per class, and reports the lines
of each audited file that NO claim covers, which is where skipped claims hide.

Usage:   ledger.py check   [--repo DIR] [--json] <LEDGER.csv>
         ledger.py summary [--repo DIR] [--max-range N] [--json] <LEDGER.csv>
Input:   LEDGER.csv with a header row holding at least:
           id, file, lines, claim, class, evidence, action
         `lines` is N or N-M (1-based, inclusive); `file` is relative to --repo.
         Extra columns (`hits`, `scope`, notes) are kept and ignored.
         Optional column `target_bytes`: the size a claim will have once it is
         shortened. A row that carries one is kept, whatever its class (a
         deleted claim that other docs cite by id shrinks to a stub), and the
         saving goes to shorten_bytes.
         --max-range N: summary flags a claim spanning more than N lines
         (default 25) as `#wide`. Coverage only proves every line sits inside
         SOME range, so one claim over a whole section would pass it.
Output:  check   -- one line per problem: id, problem (nothing when clean)
         summary -- TSV: class, claims, bytes, share; `#coverage` per file;
                    `#wide` per over-long claim; then `#total`, which ends in
                    forecast_bytes = removable_now + move + shorten
         --json wraps either in {"data": ..., "meta": ...}
Stderr:  the verdict line and usage errors.
Exit:    0 ok, 2 usage, 3 ledger or repo not found, 4 ledger invalid
         (summary also exits 4: totals from an invalid ledger would mislead)

CLASSES: RESTATES STALE ENFORCEABLE POINTER RATIONALE SAFETY JUDGMENT DUPLICATE
MISPLACED
RULES CHECKED:
  - ids unique; class is one of the nine; file exists; line range inside the file
  - RESTATES, STALE, ENFORCEABLE, DUPLICATE and MISPLACED carry evidence (an
    unevidenced STALE is a guess, and a guess deletes text)
  - a DUPLICATE's evidence names what it duplicates: another ledger id, or a file
    in the repo (`docs/api.md` or `docs/api.md:40`) when the other copy is in a
    doc the ledger does not cover. A named id must not itself be a DUPLICATE
    (or both copies would be deleted)
  - a SAFETY claim's action is never a deletion
  - target_bytes, when present, is a whole number no larger than the claim's
    current bytes

BYTES: a line is its UTF-8 text plus one byte for the line ending, so a CRLF
checkout (`core.autocrlf=true`) and the LF copy CI sees give the same figures.
Every figure counts a LINE once, however many claims sit on it. Ranges
overlap whenever one sentence or table row carries two claims; summing per claim
counted one 1.4 KB line four times in a trial and overstated the removable total
by a fifth.
  bytes                 lines covered by any claim
  per-class bytes       lines covered by a claim of that class (a shared line
                        counts in each of its classes, so classes can sum past
                        `bytes`)
  removable_now_bytes   lines where EVERY claim is removable: RESTATES, STALE,
                        DUPLICATE, or any row whose action says `prose removable`
                        (what the enforce phase writes). A line shared with a
                        kept claim cannot be deleted, so it is not counted.
  move_bytes            lines where every claim is removable or to be moved
                        (RATIONALE, MISPLACED), less removable_now_bytes
  shorten_bytes         for each row with target_bytes: the lines it alone
                        occupies, less the target. Without this column the
                        forecast leaves out every kept claim that gets shorter,
                        which in one trial was most of the cut (forecast 41%,
                        actual 73%)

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
CLASSES = ("RESTATES", "STALE", "ENFORCEABLE", "POINTER", "RATIONALE", "SAFETY", "JUDGMENT", "DUPLICATE",
           "MISPLACED")
REQUIRED = ("id", "file", "lines", "claim", "class", "evidence", "action")
NEEDS_EVIDENCE = ("RESTATES", "STALE", "ENFORCEABLE", "DUPLICATE", "MISPLACED")
REMOVABLE = ("RESTATES", "STALE", "DUPLICATE")
MOVABLE = ("RATIONALE", "MISPLACED")
PROSE_REMOVABLE_RE = re.compile(r"prose\s+removable", re.I)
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
                # The other copy may live in a doc the ledger does not cover.
                paths = [re.sub(r":\d+(-\d+)?$", "", t.strip("`")) for t in re.split(r"[\s,;]+", row["evidence"]) if "." in t or "/" in t]
                if not any(os.path.isfile(os.path.join(repo, t)) for t in paths):
                    problems.append((tag, "DUPLICATE evidence names no other ledger id and no file in the repo"))
            elif all(by_id[t].get("class", "").upper() == "DUPLICATE" for t in targets):
                problems.append((tag, f"DUPLICATE of {targets[0]}, which is itself a DUPLICATE: one copy must be kept"))
        if cls == "SAFETY" and DELETE_RE.match(row.get("action", "")):
            problems.append((tag, "SAFETY claim with a deletion action: safety text is never deleted"))
        target = row.get("target_bytes", "")
        if target:
            if not target.isdigit():
                problems.append((tag, f"target_bytes '{target}' is not a whole number"))
            elif "_range" in row and int(target) > row["_bytes"]:
                problems.append((tag, f"target_bytes {target} is more than the claim's {row['_bytes']} bytes"))
            else:
                row["_target"] = int(target)
    return problems, files


def is_removable(row):
    # A row with a target size stays, shortened: it is never counted as removed.
    if "_target" in row:
        return False
    return row["class"] in REMOVABLE or bool(PROSE_REMOVABLE_RE.search(row.get("action", "")))


def is_movable(row):
    return row["class"] in MOVABLE and "_target" not in row


def summarise(rows, files, max_range):
    # Everything is counted per (file, line), so a line that carries several claims is
    # counted once. See BYTES in the module docstring for why.
    size, on_line = {}, {}
    for rel, lines in files.items():
        for i, l in enumerate(lines or (), 1):
            size[(rel, i)] = len(l.encode("utf-8")) + 1
    for r in rows:
        if "_range" in r:
            for i in range(r["_range"][0], r["_range"][1] + 1):
                on_line.setdefault((r["file"], i), []).append(r)
    weigh = lambda keys: sum(size[k] for k in keys)
    total = weigh(on_line)
    classes = []
    for cls in CLASSES:
        b = weigh(k for k, rs in on_line.items() if any(r["class"] == cls for r in rs))
        classes.append({"class": cls, "claims": sum(1 for r in rows if r["class"] == cls), "bytes": b,
                        "share": round(b / (total or 1), 3)})
    removable = weigh(k for k, rs in on_line.items() if all(is_removable(r) for r in rs))
    leaving = weigh(k for k, rs in on_line.items() if all(is_removable(r) or is_movable(r) for r in rs))
    # Only the lines a row holds alone: a shared line's fate belongs to its other claims too.
    shorten = sum(max(0, weigh(k for k, rs in on_line.items() if rs == [r]) - r["_target"])
                  for r in rows if "_target" in r)
    coverage = []
    for rel, lines in sorted(files.items()):
        if lines is None:
            continue
        # Blank lines, headings, rules, table separators and the header row above a
        # separator carry no claim.
        sep = re.compile(r"^\s*\|[\s:|-]+\|\s*$")
        content = [i for i, l in enumerate(lines, 1)
                   if l.strip() and not re.match(r"^\s*(#{1,6}\s|---+\s*$|```)", l) and not sep.match(l)
                   and not (i < len(lines) and l.lstrip().startswith("|") and sep.match(lines[i]))]
        missed = [i for i in content if (rel, i) not in on_line]
        coverage.append({"file": rel, "content_lines": len(content), "uncovered": len(missed),
                         "first_uncovered": missed[:10]})
    wide = [{"id": r.get("id", ""), "file": r["file"], "lines": f"{r['_range'][0]}-{r['_range'][1]}",
             "span": r["_range"][1] - r["_range"][0] + 1}
            for r in rows if "_range" in r and r["_range"][1] - r["_range"][0] + 1 > max_range]
    return {"classes": classes, "coverage": coverage, "wide": wide, "claims": len(rows), "bytes": total,
            "removable_now_bytes": removable, "move_bytes": leaving - removable, "shorten_bytes": shorten,
            "forecast_bytes": leaving + shorten}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=("check", "summary"))
    ap.add_argument("ledger")
    ap.add_argument("--repo", default=".")
    ap.add_argument("--max-range", type=int, default=25, metavar="N")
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

    data = summarise(rows, files, args.max_range)
    if args.json:
        print(json.dumps({"data": data, "meta": {"count": data["claims"], "schema": SCHEMA}}))
    else:
        for c in data["classes"]:
            print(f"{c['class']}\t{c['claims']}\t{c['bytes']}\t{c['share']}")
        for c in data["coverage"]:
            print(f"#coverage\t{c['file']}\tcontent_lines={c['content_lines']}\tuncovered={c['uncovered']}"
                  f"\tfirst={','.join(map(str, c['first_uncovered']))}")
        for w in data["wide"]:
            print(f"#wide\t{w['id']}\t{w['file']}\t{w['lines']}\t{w['span']} lines")
        print(f"#total\tclaims={data['claims']}\tbytes={data['bytes']}\tremovable_now_bytes={data['removable_now_bytes']}"
              f"\tmove_bytes={data['move_bytes']}\tshorten_bytes={data['shorten_bytes']}"
              f"\tforecast_bytes={data['forecast_bytes']}")
    if data["wide"]:
        print(f"ledger: {len(data['wide'])} claim(s) span more than {args.max_range} lines: split them, "
              "or one range hides the claims inside it", file=sys.stderr)
    print(f"ledger: {data['claims']} claims, {data['removable_now_bytes']} bytes removable without an eval, "
          f"{data['forecast_bytes']} forecast with moves and shortening", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""List the places where code assumes a rule without enforcing it.

The mechanical half of collecting candidates: one pass over a source tree with the
search patterns from references/check-ladder.md, grouped into families, so the
count per family is known BEFORE anyone starts reading. A hit is a candidate, not
a finding: most guards enforce their own rule on the spot. Read-only, stdlib-only.

Usage:   candidates.py [OPTIONS]
Input:   --repo DIR        tree to scan (default: current directory)
         --path GLOB       keep only files under this path or matching this glob,
                           relative to --repo (repeatable). This is how a large
                           result is narrowed to the paths where a false rule
                           costs most: `--path src/billing --path 'src/**/auth*'`
         --family NAME     keep only this family (repeatable); names below
         --max N           print at most N rows per family; what was cut is
                           reported on stderr, so the cut can be recorded
         --count           print one row per family (hits, files) instead of hits
         --json            envelope {"data": ..., "meta": ...} on stdout
Output:  stdout -- TSV rows: family, file, line, text (trimmed to 160 chars).
         With --count: family, hits, files; then `#total`.
Stderr:  the verdict line, and one line per family cut by --max.
Exit:    0 ok (hits are candidates, so finding some is not a failure),
         2 usage, 3 repo not found

FAMILIES:
  obligation        must / always / never / assumes / invariant / cannot happen /
                    impossible / guaranteed, in a COMMENT. Code that merely uses
                    the word is skipped: a trial counted 1,610 raw hits in one repo
  ts-trust          TypeScript `x!`, `as any`, `as unknown`, `@ts-ignore`,
                    `@ts-expect-error`: the compiler was told to trust
  ts-index-assert   `arr[i]!`. Listed apart because `noUncheckedIndexedAccess`
                    forces one at every index: 71 of 108 TypeScript hits in a
                    trial were these. Read them last, or only on risky paths
  rust-trust        .unwrap() .expect( unsafe { unreachable!
  python-trust      assert (gone under -O), `# type: ignore`, cast(
  go-trust          an ignored second return value: `x, _ :=`, `_ = f()`
  kotlin-trust      `!!`
  swallowed         a failure declared impossible by ignoring it: an empty catch
                    with or without a binding (`catch {}` too), a catch holding
                    only a comment, Python `except ...: pass`, Ruby rescue-end,
                    Go `if err != nil {}`
  first-element     `[0]`, `.first`, `.at(0)`: "this list is never empty"

Not covered (search by hand with the table in check-ladder.md): Java and C#
casts, error messages and test names, and every rule no pattern can see.

Examples:
  candidates.py --repo . --count
  candidates.py --repo . --path src/billing --family swallowed --family ts-trust
  candidates.py --repo . --max 40 --json | jq '.data.cut'
"""
import argparse
import fnmatch
import json
import os
import re
import sys

SCHEMA = "claude-mods.fineprint.candidates/v1"
SKIP_DIRS = {".git", "node_modules", "vendor", ".venv", "venv", "dist", "build", "__pycache__",
             ".next", "target", "coverage", ".fineprint", ".statecraft", ".hindsight", "worktrees"}
MAX_FILE_BYTES = 1_000_000   # generated bundles and fixtures: not where a person wrote an assumption

C_LIKE = {"ts", "tsx", "mts", "cts", "js", "jsx", "mjs", "cjs", "rs", "go", "java", "kt", "kts", "cs",
          "php", "swift", "c", "h", "cc", "cpp", "hpp", "scala"}
HASH = {"py", "rb", "sh"}
DASH = {"sql", "lua", "hs"}
TS = {"ts", "tsx", "mts", "cts"}
CODE = C_LIKE | HASH | DASH

OBLIGATION = re.compile(r"\b(must|always|never|assumes?|invariant|should not happen|cannot happen|"
                        r"can't happen|impossible|guaranteed)\b", re.I)
# A postfix `!`: the character before it ends an expression, the one after continues or
# closes one. `a !== b` and `!x` have neither shape. The index form is split out below.
NON_NULL = r"!(?=[.);,\]]|\s*$)"
LINE_FAMILIES = [
    ("ts-trust", TS, re.compile(r"(?<=[\w)])" + NON_NULL + r"|\bas (unknown|any)\b|@ts-(ignore|expect-error)")),
    ("ts-index-assert", TS, re.compile(r"(?<=\])" + NON_NULL)),
    ("rust-trust", {"rs"}, re.compile(r"\.unwrap\(\)|\.expect\(|\bunsafe\s*\{|\bunreachable!")),
    ("python-trust", {"py"}, re.compile(r"^\s*assert\s|#\s*type:\s*ignore|\bcast\(")),
    ("go-trust", {"go"}, re.compile(r",\s*_\s*:?=|^\s*_\s*=\s*[\w.]+\(")),
    ("kotlin-trust", {"kt", "kts"}, re.compile(r"!!")),
    ("first-element", CODE, re.compile(r"\[0\]|\.first\b|\.at\(0\)")),
]
# Matched against the whole file, because the braces are often on different lines.
# The binding is optional: `catch {}` (no `(e)`) is legal in modern JS/TS, and a
# pattern that demands the parentheses found 0 of 6 real ones in a trial.
SWALLOWED = [
    (C_LIKE - {"go", "rs"}, re.compile(r"\bcatch\s*(\([^)]*\))?\s*\{(\s|//[^\n]*|/\*.*?\*/)*\}", re.S)),
    ({"py"}, re.compile(r"\bexcept\b[^\n:]*:(\s|#[^\n]*\n)*pass\b")),
    ({"rb"}, re.compile(r"\brescue\b[^\n]*\n\s*end\b")),
    ({"go"}, re.compile(r"\bif\s+err\s*!=\s*nil\s*\{\s*\}")),
]
FAMILY_ORDER = ["obligation", "ts-trust", "ts-index-assert", "rust-trust", "python-trust", "go-trust",
                "kotlin-trust", "swallowed", "first-element"]


def comment_part(line, ext):
    """The comment on a line, or ''. A heuristic, not a lexer: it does not know about
    strings, so a `//` inside a string literal counts. `://` (a URL) is skipped."""
    stripped = line.lstrip()
    if ext in C_LIKE:
        if stripped.startswith("*"):
            return stripped
        m = re.search(r"(?<!:)//|/\*", line)
        return line[m.start():] if m else ""
    if ext in HASH:
        m = re.search(r"(^|\s)#", line)
        return line[m.start():] if m else ""
    if ext in DASH:
        i = line.find("--")
        return line[i:] if i >= 0 else ""
    return ""


def scan_file(path, rel, ext, wanted):
    try:
        if os.path.getsize(path) > MAX_FILE_BYTES:
            return []
        with open(path, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except OSError as exc:
        print(f"candidates: unreadable: {rel}: {exc}", file=sys.stderr)
        return []
    lines = text.splitlines()
    rows = []

    def add(family, no):
        rows.append({"family": family, "file": rel, "line": no, "text": lines[no - 1].strip()[:160]})

    for no, line in enumerate(lines, 1):
        if "obligation" in wanted and OBLIGATION.search(comment_part(line, ext)):
            add("obligation", no)
        for family, exts, rx in LINE_FAMILIES:
            if family in wanted and ext in exts and rx.search(line):
                add(family, no)
    if "swallowed" in wanted:
        for exts, rx in SWALLOWED:
            if ext in exts:
                for m in rx.finditer(text):
                    add("swallowed", text.count("\n", 0, m.start()) + 1)
    return rows


def path_wanted(rel, globs):
    if not globs:
        return True
    return any(fnmatch.fnmatch(rel, g) or rel.startswith(g.rstrip("/") + "/") for g in globs)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", default=".")
    ap.add_argument("--path", action="append", default=[], metavar="GLOB")
    ap.add_argument("--family", action="append", default=[], metavar="NAME")
    ap.add_argument("--max", type=int, metavar="N")
    ap.add_argument("--count", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    def fail(code, kind, msg):
        if args.json:
            print(json.dumps({"error": {"code": kind, "message": msg, "details": {}}}))
        print(f"candidates: {msg}", file=sys.stderr)
        return code

    unknown = [f for f in args.family if f not in FAMILY_ORDER]
    if unknown:
        return fail(2, "USAGE", f"unknown family '{unknown[0]}'; families: {', '.join(FAMILY_ORDER)}")
    if args.max is not None and args.max < 1:
        return fail(2, "USAGE", "--max must be 1 or more")
    repo = os.path.abspath(args.repo)
    if not os.path.isdir(repo):
        return fail(3, "NOT_FOUND", f"repo not found: {args.repo}")
    wanted = set(args.family or FAMILY_ORDER)
    globs = [g.replace("\\", "/") for g in args.path]

    rows = []
    for dirpath, dirnames, filenames in os.walk(repo):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for fn in sorted(filenames):
            ext = fn.rsplit(".", 1)[-1].lower() if "." in fn else ""
            if ext not in CODE:
                continue
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, repo).replace(os.sep, "/")
            if path_wanted(rel, globs):
                rows.extend(scan_file(full, rel, ext, wanted))
    rows.sort(key=lambda r: (FAMILY_ORDER.index(r["family"]), r["file"], r["line"]))

    counts, cut, shown = [], [], []
    for family in FAMILY_ORDER:
        mine = [r for r in rows if r["family"] == family]
        if family not in wanted:
            continue
        counts.append({"family": family, "hits": len(mine), "files": len({r["file"] for r in mine})})
        keep = mine if args.max is None else mine[:args.max]
        if len(keep) < len(mine):
            cut.append({"family": family, "shown": len(keep), "total": len(mine)})
        shown.extend(keep)

    if args.json:
        print(json.dumps({"data": {"rows": shown, "counts": counts, "cut": cut, "paths": globs},
                          "meta": {"count": len(shown), "schema": SCHEMA}}))
    elif args.count:
        for c in counts:
            print(f"{c['family']}\t{c['hits']}\t{c['files']}")
        print(f"#total\thits={len(rows)}\tfiles={len({r['file'] for r in rows})}")
    else:
        for r in shown:
            print(f"{r['family']}\t{r['file']}\t{r['line']}\t{r['text']}")
    for c in cut:
        print(f"candidates: cut: {c['family']} showing {c['shown']} of {c['total']}; narrow with --path "
              "and record the cut in the ledger notes", file=sys.stderr)
    print(f"candidates: {len(rows)} candidate(s) in {len({r['file'] for r in rows})} file(s)"
          + (f", limited to {', '.join(globs)}" if globs else "")
          + ". Each is a place to read, not a finding", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())

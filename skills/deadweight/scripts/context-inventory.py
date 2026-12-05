#!/usr/bin/env python3
"""List every source of agent-facing instruction text and what it costs in context.

Walks a repo (and optionally the user-level config directory) for the files a coding
agent loads, classes each by WHEN it loads, and totals bytes and approximate tokens.
It is the deterministic half of a context audit: the model classifies claims, this
counts what is there. Read-only, stdlib-only, no network.

Usage:   context-inventory.py [OPTIONS]
Input:   --repo DIR            repo root to scan (default: current directory)
         --user-dir DIR        user-level config dir to include (e.g. ~/.claude)
         --budget BYTES        ratchet: exit 10 when always-loaded bytes in
                               --budget-scope exceed BYTES
         --budget-scope S      project | shipped | user | all (default: project)
         --dead-refs           instead of the inventory, list paths that
                               instruction files name but that do not exist
         --ignore-ref GLOB     with --dead-refs: skip refs matching GLOB (repeatable),
                               for paths created at runtime (`.claude/worktrees/`)
         --refs-scope S        project | shipped | all (default: project). Text a
                               repo SHIPS describes other people's repos, so its
                               paths (`dist/`, `vendor/`) are mostly not dead:
                               measured 25 of 25 sampled hits false on a skills repo
         --context-window N    model context window in tokens, for the skill
                               listing budget (default: 200000)
         --json                envelope {"data": ..., "meta": ...} on stdout
Output:  stdout -- TSV rows: scope, load, kind, bytes, tokens, path; then
         `#total` lines. With --dead-refs: file, line, missing path.
Stderr:  warnings (unreadable files) and the one-line verdict.
Exit:    0 ok, 2 usage, 3 repo or user dir not found,
         10 budget exceeded, or dead references found

LOAD CLASSES (Claude Code's documented rules; other tools' files are listed as
`other-tool` because this script does not model their loaders):
  always    in context at session start: CLAUDE.md chain and its @imports, a root
            AGENTS.md no CLAUDE.md shadows, rules without `paths:`, MEMORY.md
  listing   the name + description line of a skill, command or agent. Always
            loaded while the listing fits its budget; past that, descriptions
            are dropped, so `listing` text is NOT guaranteed to reach the model
  trigger   loaded when something matches: a skill body, a path-scoped rule, a
            nested CLAUDE.md / AGENTS.md
  opened    read only if the agent opens it: references, linked docs
  shadowed  an AGENTS.md that a CLAUDE.md in the same root hides from Claude Code

SCOPES: project (loads in sessions in this repo), shipped (a plugin or skills
repo's own skills/, rules/, agents/, commands/ at its root: cost paid by whoever
installs them), user (the --user-dir tree).

Tokens are characters / 3.6, an estimate. Hook output, MCP tool descriptions and
plugin state are not measured: they are reported as `unmeasured` rows with 0 bytes.

Examples:
  context-inventory.py --repo .
  context-inventory.py --repo . --user-dir ~/.claude --json | jq '.data.totals'
  context-inventory.py --repo . --budget 24000            # CI ratchet, exit 10 over
  context-inventory.py --repo . --dead-refs               # exit 10 when any are dead
"""
import argparse
import fnmatch
import json
import os
import re
import sys

SCHEMA = "claude-mods.deadweight.inventory/v1"
CHARS_PER_TOKEN = 3.6
LISTING_CAP = 1536          # per-entry description + when_to_use cap in the listing
LISTING_FRACTION = 0.01     # listing budget: 1% of the context window
IMPORT_DEPTH = 4            # documented maximum @import hops
SKIP_DIRS = {".git", "node_modules", "vendor", ".venv", "venv", "dist", "build",
             "__pycache__", ".next", "target", ".deadweight", "worktrees"}
OTHER_TOOL_FILES = (".cursorrules", ".windsurfrules", ".clinerules", "GEMINI.md",
                    ".github/copilot-instructions.md")
OTHER_TOOL_DIRS = (".cursor/rules", ".github/instructions")

FM_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n", re.S)
IMPORT_RE = re.compile(r"(?<![\w`])@([~./\w][\w./~-]*\.(?:md|txt))")
# A path-looking token: has a slash, ends in an extension or a slash, no placeholders.
REF_RE = re.compile(r"`([^`\s]+)`|\]\(([^)\s#]+)(?:#[^)]*)?\)")
REF_EXT = re.compile(r"\.(?:md|sh|py|json|ya?ml|toml|ts|tsx|js|mjs|ps1|txt|tsv|csv|awk)$")


def warn(msg):
    print(f"context-inventory: {msg}", file=sys.stderr)


def read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError as exc:
        warn(f"unreadable: {path}: {exc}")
        return None


def frontmatter(text):
    """Return (fields, body). A minimal reader: top-level scalar keys only, with
    folded/literal continuation lines joined. Enough for description, when_to_use
    and whether `paths` is present; it is not a YAML parser."""
    m = FM_RE.match(text)
    if not m:
        return {}, text
    fields, key = {}, None
    for line in m.group(1).splitlines():
        top = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if top:
            key, val = top.group(1), top.group(2).strip()
            if val in (">", ">-", "|", "|-", ">+", "|+"):
                val = ""
            if len(val) >= 2 and val[0] == val[-1] and val[0] in "\"'":
                val = val[1:-1]
            fields[key] = val
        elif key and line.startswith((" ", "\t")):
            fields[key] = (fields[key] + " " + line.strip()).strip()
    return fields, text[m.end():]


class Inventory:
    def __init__(self, repo):
        self.repo = repo
        self.rows = []
        self.seen = set()

    def add(self, scope, load, kind, path, text=None, size=None, note=""):
        key = (scope, load, kind, os.path.normcase(os.path.abspath(path)))
        if key in self.seen:
            return
        self.seen.add(key)
        if size is None:
            if text is None:
                text = read(path) or ""
            size = len(text.encode("utf-8"))
            chars = len(text)
        else:
            chars = size
        rel = os.path.relpath(path, self.repo).replace(os.sep, "/") if scope != "user" else path.replace(os.sep, "/")
        self.rows.append({"scope": scope, "load": load, "kind": kind, "bytes": size,
                          "tokens": int(round(chars / CHARS_PER_TOKEN)), "path": rel, "note": note})

    def listing(self, scope, kind, path, fields):
        text = (fields.get("description", "") + " " + fields.get("when_to_use", "")).strip()
        capped = text[:LISTING_CAP]
        name = fields.get("name") or os.path.splitext(os.path.basename(path))[0]
        self.add(scope, "listing", kind + "-description", path,
                 size=len((name + ": " + capped).encode("utf-8")),
                 note="truncated at 1536" if len(text) > LISTING_CAP else "")

    def memory_file(self, scope, path, load, depth=0):
        """A CLAUDE.md-style file and the files it @imports."""
        text = read(path)
        if text is None:
            return
        self.add(scope, load, "instructions", path, text)
        if depth >= IMPORT_DEPTH:
            return
        for imp in IMPORT_RE.findall(text):
            target = os.path.expanduser(imp) if imp.startswith("~") else os.path.join(os.path.dirname(path), imp)
            if os.path.isfile(target):
                self.memory_file(scope, target, load, depth + 1)

    def rules_dir(self, scope, root):
        for path in walk_md(root):
            text = read(path)
            if text is None:
                continue
            fields, _ = frontmatter(text)
            self.add(scope, "trigger" if "paths" in fields else "always", "rule", path, text)

    def skills_dir(self, scope, root):
        if not os.path.isdir(root):
            return
        for name in sorted(os.listdir(root)):
            skill = os.path.join(root, name, "SKILL.md")
            if not os.path.isfile(skill):
                continue
            text = read(skill)
            if text is None:
                continue
            fields, body = frontmatter(text)
            self.listing(scope, "skill", skill, fields)
            self.add(scope, "trigger", "skill-body", skill, body)
            refs = os.path.join(root, name, "references")
            for path in walk_md(refs):
                self.add(scope, "opened", "skill-reference", path)

    def described_dir(self, scope, root, kind):
        for path in walk_md(root):
            text = read(path)
            if text is None:
                continue
            fields, body = frontmatter(text)
            self.listing(scope, kind, path, fields)
            self.add(scope, "trigger", kind + "-body", path, body)

    def claude_tree(self, scope, base):
        """A .claude-shaped directory: rules/ skills/ commands/ agents/."""
        self.rules_dir(scope, os.path.join(base, "rules"))
        self.skills_dir(scope, os.path.join(base, "skills"))
        self.described_dir(scope, os.path.join(base, "commands"), "command")
        self.described_dir(scope, os.path.join(base, "agents"), "agent")
        for path in walk_md(os.path.join(base, "output-styles")):
            self.add(scope, "trigger", "output-style", path)


def walk_md(root):
    if not os.path.isdir(root):
        return
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for fn in sorted(filenames):
            if fn.lower().endswith((".md", ".mdc")):
                yield os.path.join(dirpath, fn)


def scan_repo(inv, repo):
    j = lambda *p: os.path.join(repo, *p)
    claude_files = [p for p in (j("CLAUDE.md"), j(".claude", "CLAUDE.md"), j("CLAUDE.local.md")) if os.path.isfile(p)]
    for path in claude_files:
        inv.memory_file("project", path, "always")
    agents = j("AGENTS.md")
    if os.path.isfile(agents):
        imported = any(os.path.normcase(os.path.abspath(agents)) == k[3] for k in inv.seen)
        if not imported:
            if claude_files:
                inv.add("project", "shadowed", "instructions", agents,
                        note="a CLAUDE.md here hides it from Claude Code unless imported")
            else:
                inv.memory_file("project", agents, "always")
    inv.claude_tree("project", j(".claude"))

    # Nested entry docs load when the agent works in that directory.
    for dirpath, dirnames, filenames in os.walk(repo):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and d != ".claude")
        if os.path.abspath(dirpath) == os.path.abspath(repo):
            continue
        for fn in ("CLAUDE.md", "AGENTS.md", "CLAUDE.local.md"):
            if fn in filenames:
                inv.add("project", "trigger", "nested-instructions", os.path.join(dirpath, fn))

    for rel in OTHER_TOOL_FILES:
        if os.path.isfile(j(rel)):
            inv.add("project", "other-tool", "instructions", j(rel))
    for rel in OTHER_TOOL_DIRS:
        for path in walk_md(j(rel)):
            inv.add("project", "other-tool", "rule", path)

    # A plugin or skills repo ships its surface from the root, not from .claude/.
    if os.path.isdir(j(".claude-plugin")) or os.path.isdir(j("skills")) and any(
            os.path.isfile(j("skills", d, "SKILL.md")) for d in os.listdir(j("skills"))):
        inv.claude_tree("shipped", repo)

    for rel, kind in ((".claude/settings.json", "hooks"), (".mcp.json", "mcp-servers")):
        if os.path.isfile(j(rel)):
            inv.add("project", "unmeasured", kind, j(rel), size=0,
                    note="output injected at runtime is not measured")

    # Docs that always-loaded text links to: read only if opened.
    for row in list(inv.rows):
        if row["scope"] == "project" and row["load"] == "always":
            src = j(row["path"])
            text = read(src) or ""
            for m in REF_RE.finditer(text):
                ref = m.group(2)
                if ref and ref.lower().endswith(".md") and "://" not in ref:
                    target = os.path.normpath(os.path.join(os.path.dirname(src), ref))
                    if os.path.isfile(target):
                        inv.add("project", "opened", "linked-doc", target)


def scan_user(inv, user):
    path = os.path.join(user, "CLAUDE.md")
    if os.path.isfile(path):
        inv.memory_file("user", path, "always")
    inv.claude_tree("user", user)
    plugins = os.path.join(user, "plugins")
    if os.path.isdir(plugins):
        inv.add("user", "unmeasured", "plugins", plugins, size=0,
                note="enabled plugins add skills and hooks; state not read")


def totals(rows, window):
    out = {}
    for scope in ("project", "shipped", "user"):
        scoped = [r for r in rows if r["scope"] == scope]
        if not scoped:
            continue
        per = {}
        for r in scoped:
            agg = per.setdefault(r["load"], {"files": 0, "bytes": 0, "tokens": 0})
            agg["files"] += 1
            agg["bytes"] += r["bytes"]
            agg["tokens"] += r["tokens"]
        out[scope] = per
    listing_bytes = sum(r["bytes"] for r in rows if r["load"] == "listing" and r["kind"] == "skill-description")
    # The docs give the budget as 1% of the context window and name no token-to-character
    # rate; 4 chars per token reproduces the documented 8,000-character figure at 200k.
    budget = int(window * LISTING_FRACTION * 4)
    out["skill_listing"] = {"chars": listing_bytes, "budget_chars": budget,
                            "over_budget": listing_bytes > budget,
                            "note": "budget is 1% of the context window at 4 chars per token (an approximation); "
                                    "over budget means some descriptions never reach the model"}
    return out


def looks_like_path(tok):
    if "/" not in tok or "://" in tok or tok.startswith(("/", "~", "-", "$", "http", "@", "#")):
        return False
    if any(c in tok for c in "<>*{}$|\\,;=()[]") or ":" in tok or " " in tok:
        return False
    return bool(REF_EXT.search(tok)) or tok.endswith("/")


def repo_paths(repo):
    """Every file and directory path under the repo, slash-separated with a leading slash."""
    out = set()
    for dirpath, dirnames, filenames in os.walk(repo):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        rel = os.path.relpath(dirpath, repo).replace(os.sep, "/")
        rel = "" if rel == "." else "/" + rel
        out.add(rel + "/")
        for fn in filenames:
            out.add(rel + "/" + fn)
    return out


def dead_refs(inv, repo, scope, ignore):
    found = []
    known = None
    for row in inv.rows:
        if row["scope"] == "user" or row["load"] in ("unmeasured", "opened") or row["kind"].endswith("-description"):
            continue
        if scope != "all" and row["scope"] != scope:
            continue
        src = os.path.join(repo, row["path"])
        text = read(src)
        if text is None:
            continue
        base = os.path.dirname(src)
        # A skill's files are cited relative to the skill folder, wherever the citing file sits.
        skill_root = None
        parts = row["path"].split("/")
        if "skills" in parts and parts.index("skills") + 1 < len(parts) - 1:
            skill_root = os.path.join(repo, *parts[:parts.index("skills") + 2])
        in_fence = False
        for no, line in enumerate(text.splitlines(), 1):
            if line.lstrip().startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            for m in REF_RE.finditer(line):
                tok = (m.group(1) or m.group(2)).rstrip(".,:")
                tok = re.sub(r":\d+(-\d+)?$", "", tok)
                if not looks_like_path(tok):
                    continue
                roots = [base, repo] + ([skill_root] if skill_root else [])
                if any(os.path.exists(os.path.normpath(os.path.join(r, tok))) for r in roots):
                    continue
                if any(fnmatch.fnmatch(tok, pat) for pat in ignore):
                    continue
                # Prose abbreviates: `_lib/term.sh` for skills/_lib/term.sh. A ref that is the
                # tail of a real path is resolvable by search, so it is not dead.
                if known is None:
                    known = repo_paths(repo)
                tail = "/" + tok.lstrip("./")
                if any(k.endswith(tail) for k in known):
                    continue
                found.append({"file": row["path"], "line": no, "ref": tok})
    seen, uniq = set(), []
    for f in found:
        k = (f["file"], f["line"], f["ref"])
        if k not in seen:
            seen.add(k)
            uniq.append(f)
    return uniq


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", default=".")
    ap.add_argument("--user-dir")
    ap.add_argument("--budget", type=int)
    ap.add_argument("--budget-scope", choices=("project", "shipped", "user", "all"), default="project")
    ap.add_argument("--dead-refs", action="store_true")
    ap.add_argument("--refs-scope", choices=("project", "shipped", "all"), default="project")
    ap.add_argument("--ignore-ref", action="append", default=[], metavar="GLOB")
    ap.add_argument("--context-window", type=int, default=200000)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    def fail(code, kind, msg):
        if args.json:
            print(json.dumps({"error": {"code": kind, "message": msg, "details": {}}}))
        warn(msg)
        return code

    repo = os.path.abspath(args.repo)
    if not os.path.isdir(repo):
        return fail(3, "NOT_FOUND", f"repo not found: {args.repo}")
    if args.budget is not None and args.budget < 0:
        return fail(2, "USAGE", "--budget must be zero or more")
    inv = Inventory(repo)
    scan_repo(inv, repo)
    if args.user_dir:
        user = os.path.abspath(os.path.expanduser(args.user_dir))
        if not os.path.isdir(user):
            return fail(3, "NOT_FOUND", f"user dir not found: {args.user_dir}")
        scan_user(inv, user)

    if args.dead_refs:
        refs = dead_refs(inv, repo, args.refs_scope, args.ignore_ref)
        if args.json:
            print(json.dumps({"data": refs, "meta": {"count": len(refs), "schema": SCHEMA}}))
        else:
            for r in refs:
                print(f"{r['file']}\t{r['line']}\t{r['ref']}")
        warn(f"{len(refs)} dead reference(s)")
        return 10 if refs else 0

    rows = sorted(inv.rows, key=lambda r: (r["scope"], r["load"], -r["bytes"], r["path"]))
    tot = totals(rows, args.context_window)
    scopes = ("project", "shipped", "user") if args.budget_scope == "all" else (args.budget_scope,)
    always = sum(tot.get(s, {}).get("always", {}).get("bytes", 0) for s in scopes)
    over = args.budget is not None and always > args.budget
    if args.json:
        print(json.dumps({"data": {"rows": rows, "totals": tot,
                                   "budget": {"scope": args.budget_scope, "always_bytes": always,
                                              "limit": args.budget, "exceeded": over}},
                          "meta": {"count": len(rows), "schema": SCHEMA}}))
    else:
        for r in rows:
            print(f"{r['scope']}\t{r['load']}\t{r['kind']}\t{r['bytes']}\t{r['tokens']}\t{r['path']}")
        for scope, per in tot.items():
            if scope == "skill_listing":
                print(f"#total\tskill-listing\tchars={per['chars']}\tbudget={per['budget_chars']}\tover={str(per['over_budget']).lower()}")
                continue
            for load, agg in sorted(per.items()):
                print(f"#total\t{scope}\t{load}\tfiles={agg['files']}\tbytes={agg['bytes']}\ttokens={agg['tokens']}")
    if over:
        warn(f"always-loaded {args.budget_scope} text is {always} bytes, over the budget of {args.budget}. "
             "Every always-loaded byte costs context on every task: enforce the rule with a check, "
             "move it to a triggered doc, or raise the budget on purpose in the same change.")
        return 10
    return 0


if __name__ == "__main__":
    sys.exit(main())

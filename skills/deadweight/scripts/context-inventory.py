#!/usr/bin/env python3
"""List every source of agent-facing instruction text and what it costs in context.

Walks a repo (and optionally the user-level config directory) for the files a coding
agent loads, classes each by WHEN it loads, and totals bytes and approximate tokens.
It is the deterministic half of a context audit: the model classifies claims, this
counts what is there. Read-only, stdlib-only, no network.

Usage:   context-inventory.py [OPTIONS]
Input:   --repo DIR            repo root to scan (default: current directory)
         --user-dir DIR        user-level config dir to include (e.g. ~/.claude).
                               Also read from it: settings.json (active output
                               style, listing budget fraction, skill overrides)
                               and this project's auto memory
         --budget BYTES        ratchet: exit 10 when always-loaded bytes in
                               --budget-scope exceed BYTES. Stdout is then the
                               verdict alone (one `#budget` line), not the
                               inventory: a CI log wants the answer
         --budget-scope S      project | shipped | user | all (default: project)
         --dead-refs           instead of the inventory, list paths that
                               instruction files name but that do not exist
         --ignore-ref GLOB     with --dead-refs: skip refs matching GLOB (repeatable),
                               for paths created at runtime (`.claude/worktrees/`)
         --refs-scope S        project | shipped | all (default: project). Text a
                               repo SHIPS describes other people's repos, so its
                               paths (`dist/`, `vendor/`) are mostly not dead:
                               measured 25 of 25 sampled hits false on a skills repo
         --sibling-repo NAME=PATH   with --dead-refs: when the line holding a
                               missing path names NAME, look for the path under
                               PATH. Found there, it is not dead; missing there
                               too, it is reported with `sibling:NAME`. For repos
                               split in two, whose docs still describe each other
         --context-window N    model context window in tokens, for the skill
                               listing budget. Not given: 200000 is assumed and
                               the output says so, because current models differ
         --json                envelope {"data": ..., "meta": ...} on stdout
Output:  stdout -- TSV rows: scope, load, kind, bytes, tokens, path; then
         `#total` lines. With --dead-refs: file, line, missing path, and
         `sibling:NAME` when a named sibling repo lacks it too. With --budget:
         `#budget`, scope, always_bytes, limit, exceeded.
Stderr:  warnings (unreadable files) and the one-line verdict.
Exit:    0 ok, 2 usage, 3 repo or user dir not found,
         10 budget exceeded, or dead references found

LOAD CLASSES (Claude Code's documented rules; other tools' files are listed as
`other-tool` because this script does not model their loaders):
  always    in context at session start: CLAUDE.md chain and its @imports, a root
            AGENTS.md no CLAUDE.md shadows, rules without `paths:`, the start of
            auto memory's MEMORY.md, the active output style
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

Bytes are counted with line endings normalised to LF, so a CRLF checkout
(`core.autocrlf=true`) and the LF copy CI sees give the same number.
Tokens are characters / 3.6, an estimate. Hook output, MCP tool descriptions and
plugin state are not measured: they are reported as `unmeasured` rows with 0 bytes.

SETTINGS READ (user settings.json, then the project's .claude/settings.json and
settings.local.json, later files winning): `outputStyle`, `skillOverrides`
("name-only" costs the name alone; "user-invocable-only" and "off" cost nothing in
the listing) and `skillListingBudgetFraction`. Overrides apply to project and user
skills, not to `shipped` ones: a shipped skill is priced for whoever installs it.

Examples:
  context-inventory.py --repo . --user-dir ~/.claude --context-window 200000
  context-inventory.py --repo . --user-dir ~/.claude --json | jq '.data.totals'
  context-inventory.py --repo . --dead-refs --sibling-repo Importer=../importer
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
LISTING_FRACTION = 0.01     # listing budget: 1% of the context window, unless settings say otherwise
DEFAULT_WINDOW = 200000     # assumed only when --context-window is absent, and then said out loud
MEMORY_LINES, MEMORY_BYTES = 200, 25000   # how much of auto memory's MEMORY.md loads at start
HIDDEN_OVERRIDES = ("off", "user-invocable-only")   # skillOverrides values that drop the listing row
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
SPAN_RE = re.compile(r"`([^`]+)`")
REF_EXT = re.compile(r"\.(?:md|sh|py|json|ya?ml|toml|ts|tsx|js|mjs|ps1|txt|tsv|csv|awk)$")


def warn(msg):
    print(f"context-inventory: {msg}", file=sys.stderr)


def read(path):
    # Text mode on purpose: universal newlines turn CRLF into LF, which is what keeps a
    # byte budget the same on a CRLF checkout and in CI. Do not open with newline="".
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


def load_settings(paths):
    """Merge settings files, later ones winning key by key. Unreadable or invalid
    files are skipped with a warning: the inventory still runs, on defaults."""
    merged = {}
    for path in paths:
        if not os.path.isfile(path):
            continue
        try:
            with open(path, encoding="utf-8-sig") as fh:
                data = json.load(fh)
        except (OSError, ValueError) as exc:
            warn(f"settings not read: {path}: {exc}")
            continue
        if isinstance(data, dict):
            for key, val in data.items():
                if isinstance(val, dict) and isinstance(merged.get(key), dict):
                    merged[key] = {**merged[key], **val}
                else:
                    merged[key] = val
    return merged


def primary_checkout(repo):
    """The main checkout a linked worktree belongs to, else the repo itself. Read from
    the worktree's `.git` file (`gitdir: <main>/.git/worktrees/<name>`), so no git
    binary is needed."""
    marker = os.path.join(repo, ".git")
    if os.path.isfile(marker):
        m = re.match(r"gitdir:\s*(.+?)[/\\]\.git[/\\]worktrees[/\\][^/\\]+\s*$", (read(marker) or "").strip())
        if m:
            return os.path.abspath(os.path.join(repo, m.group(1)))
    return repo


def memory_slug(path):
    """Claude Code's per-project directory name: the absolute path with every
    character outside [A-Za-z0-9] replaced by a hyphen (X:\\Code\\app -> X--Code-app)."""
    return re.sub(r"[^A-Za-z0-9]", "-", os.path.abspath(path))


class Inventory:
    def __init__(self, repo, settings=None):
        self.repo = repo
        self.rows = []
        self.seen = set()
        self.settings = settings or {}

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
        if name == "SKILL":
            name = os.path.basename(os.path.dirname(path))
        overrides = self.settings.get("skillOverrides")
        override = overrides.get(name) if kind == "skill" and scope != "shipped" and isinstance(overrides, dict) else None
        if override == "name-only" or override in HIDDEN_OVERRIDES:
            self.add(scope, "listing", kind + "-description", path,
                     size=len(name.encode("utf-8")) if override == "name-only" else 0,
                     note=f"skillOverrides: {override}")
            return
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
        # Only the active style is in context, and it is there on every turn.
        active = "" if scope == "shipped" else str(self.settings.get("outputStyle") or "").strip().lower()
        for path in walk_md(os.path.join(base, "output-styles")):
            text = read(path) or ""
            names = {os.path.splitext(os.path.basename(path))[0].lower(),
                     frontmatter(text)[0].get("name", "").strip().lower()}
            if active and active in names:
                self.add(scope, "always", "output-style", path, text, note="active outputStyle")
            else:
                self.add(scope, "trigger", "output-style", path, text)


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
    # Auto memory is keyed by the PRIMARY checkout's path: a linked worktree shares its
    # main checkout's memory, so the worktree's own path finds nothing.
    projects = os.path.join(user, "projects")
    if os.path.isdir(projects):
        slug = memory_slug(primary_checkout(inv.repo))
        memory = os.path.join(projects, slug, "memory", "MEMORY.md")
        text = read(memory) if os.path.isfile(memory) else None
        if text is None:
            inv.add("user", "unmeasured", "auto-memory", os.path.join(projects, slug), size=0,
                    note="no memory/MEMORY.md under this slug; if the project has auto memory, the slug rule has moved")
        else:
            head = "".join(text.splitlines(keepends=True)[:MEMORY_LINES]).encode("utf-8")[:MEMORY_BYTES]
            inv.add("user", "always", "auto-memory", memory, size=len(head),
                    note=f"first {MEMORY_LINES} lines or {MEMORY_BYTES} bytes load at session start")
    plugins = os.path.join(user, "plugins")
    if os.path.isdir(plugins):
        inv.add("user", "unmeasured", "plugins", plugins, size=0,
                note="enabled plugins add skills and hooks; state not read")


def totals(rows, window, assumed=False, fraction=None):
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
    # The listing a session here loads is project + user skills. A repo's SHIPPED skills
    # are a different listing (the installer's), so they get their own figure: adding the
    # two double-counts every skill that is both in the repo and installed from it.
    described = [r for r in rows if r["load"] == "listing" and r["kind"] == "skill-description"]
    listing_bytes = sum(r["bytes"] for r in described if r["scope"] != "shipped")
    shipped_bytes = sum(r["bytes"] for r in described if r["scope"] == "shipped")
    # The docs give the budget as 1% of the context window and name no token-to-character
    # rate; 4 chars per token reproduces the documented 8,000-character figure at 200k.
    custom = isinstance(fraction, (int, float)) and not isinstance(fraction, bool) and 0 < fraction <= 1
    share = float(fraction) if custom else LISTING_FRACTION
    budget = int(round(window * share * 4))
    out["skill_listing"] = {"chars": listing_bytes, "budget_chars": budget,
                            "over_budget": listing_bytes > budget,
                            "shipped_chars": shipped_bytes, "shipped_over_budget": shipped_bytes > budget,
                            "window": window, "window_assumed": assumed,
                            "fraction": share, "fraction_source": "skillListingBudgetFraction" if custom else "default",
                            "note": "budget is that fraction of the context window at 4 chars per token (an "
                                    "approximation); over budget means some descriptions never reach the model"}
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


def ref_tokens(line, in_fence):
    """Path candidates on one line: single-token backtick spans and link targets as
    before, plus each whitespace-separated word of a multi-word span or of a fenced
    line. A path inside a command (`node dev/probe.mjs verify`) is the commonest
    stale reference, and a whole-span match cannot see it."""
    toks = [m.group(1) or m.group(2) for m in REF_RE.finditer(line)]
    words = line.split() if in_fence else [w for m in SPAN_RE.finditer(line) if " " in m.group(1) for w in m.group(1).split()]
    toks += [w.strip("\"'()") for w in words]
    return [t for t in toks if t]


def dead_refs(inv, repo, scope, ignore, siblings=()):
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
            for tok in ref_tokens(line, in_fence):
                tok = tok.rstrip(".,:;")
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
                # A line that names a sibling repo is describing that repo's files.
                named = [(n, p) for n, p in siblings if n.lower() in line.lower()]
                if any(os.path.exists(os.path.normpath(os.path.join(p, tok))) for _, p in named):
                    continue
                found.append({"file": row["path"], "line": no, "ref": tok,
                              "sibling": named[0][0] if named else ""})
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
    ap.add_argument("--sibling-repo", action="append", default=[], metavar="NAME=PATH")
    ap.add_argument("--context-window", type=int)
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
    siblings = []
    for spec in args.sibling_repo:
        name, eq, path = spec.partition("=")
        if not (name.strip() and eq and path.strip()):
            return fail(2, "USAGE", f"--sibling-repo wants NAME=PATH, got: {spec}")
        path = os.path.abspath(os.path.expanduser(path.strip()))
        if not os.path.isdir(path):
            return fail(3, "NOT_FOUND", f"sibling repo not found: {path}")
        siblings.append((name.strip(), path))
    user = None
    if args.user_dir:
        user = os.path.abspath(os.path.expanduser(args.user_dir))
        if not os.path.isdir(user):
            return fail(3, "NOT_FOUND", f"user dir not found: {args.user_dir}")
    settings = load_settings(([os.path.join(user, "settings.json")] if user else [])
                             + [os.path.join(repo, ".claude", "settings.json"),
                                os.path.join(repo, ".claude", "settings.local.json")])
    inv = Inventory(repo, settings)
    scan_repo(inv, repo)
    if user:
        scan_user(inv, user)

    if args.dead_refs:
        refs = dead_refs(inv, repo, args.refs_scope, args.ignore_ref, siblings)
        if args.json:
            print(json.dumps({"data": refs, "meta": {"count": len(refs), "schema": SCHEMA}}))
        else:
            for r in refs:
                print(f"{r['file']}\t{r['line']}\t{r['ref']}" + (f"\tsibling:{r['sibling']}" if r["sibling"] else ""))
        warn(f"{len(refs)} dead reference(s)")
        return 10 if refs else 0

    rows = sorted(inv.rows, key=lambda r: (r["scope"], r["load"], -r["bytes"], r["path"]))
    assumed = args.context_window is None
    window = DEFAULT_WINDOW if assumed else args.context_window
    if window < 1:
        return fail(2, "USAGE", "--context-window must be 1 or more")
    if assumed:
        warn(f"context window assumed to be {DEFAULT_WINDOW} tokens; pass --context-window for the model "
             "in use, because the skill listing budget scales with it")
    tot = totals(rows, window, assumed, settings.get("skillListingBudgetFraction"))
    scopes = ("project", "shipped", "user") if args.budget_scope == "all" else (args.budget_scope,)
    always = sum(tot.get(s, {}).get("always", {}).get("bytes", 0) for s in scopes)
    over = args.budget is not None and always > args.budget
    if args.json:
        print(json.dumps({"data": {"rows": rows, "totals": tot,
                                   "budget": {"scope": args.budget_scope, "always_bytes": always,
                                              "limit": args.budget, "exceeded": over}},
                          "meta": {"count": len(rows), "schema": SCHEMA}}))
    elif args.budget is not None:
        print(f"#budget\tscope={args.budget_scope}\talways_bytes={always}\tlimit={args.budget}"
              f"\texceeded={str(over).lower()}")
    else:
        for r in rows:
            print(f"{r['scope']}\t{r['load']}\t{r['kind']}\t{r['bytes']}\t{r['tokens']}\t{r['path']}")
        for scope, per in tot.items():
            if scope == "skill_listing":
                print(f"#total\tskill-listing\tchars={per['chars']}\tshipped_chars={per['shipped_chars']}\tbudget={per['budget_chars']}"
                      f"\tover={str(per['over_budget'] or per['shipped_over_budget']).lower()}"
                      f"\twindow={per['window']}{'(assumed)' if per['window_assumed'] else ''}\tfraction={per['fraction']}")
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

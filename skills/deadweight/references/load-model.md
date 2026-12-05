# What loads when

How `context-inventory.py` classes a file, and what it cannot see. The rules below are
Claude Code's, read from its docs on 2026-12-05. They move: when a number here matters to a
decision, re-read the page. The memory-file rules are also watched by
[repo-doctor's tripwire](../../repo-doctor/scripts/check-memory-docs.py).

| Docs page | Owns |
|---|---|
| https://code.claude.com/docs/en/memory | CLAUDE.md, AGENTS.md, rules, imports, auto memory |
| https://code.claude.com/docs/en/skills | the skill listing, its budget, the per-entry cap |
| https://code.claude.com/docs/en/hooks | the `InstructionsLoaded` event |
| https://code.claude.com/docs/en/headless | what `claude -p` loads, and `--bare` |

For Cursor, Copilot, Codex and the rest, the inventory lists the files as `other-tool` and
does not model their loaders. `agents-md.py explain` in
[repo-doctor](../../repo-doctor/SKILL.md) answers "what does tool X load for work in this
folder".

## Load classes

| Class | Files | Rule |
|---|---|---|
| `always` | `CLAUDE.md`, `.claude/CLAUDE.md`, `CLAUDE.local.md` in the working directory and above; their `@path` imports (four hops at most); rules with no `paths:` field; the first 200 lines or 25 KB of auto memory's `MEMORY.md` | In context from the first turn of every session |
| `always` | A root `AGENTS.md` | Only when no `CLAUDE.md`, `.claude/CLAUDE.md` or `CLAUDE.local.md` sits in the working directory or above it (the default setting) |
| `always` | The active output style (`outputStyle` in settings) | In context on every turn; the other style files on disk are listed as `trigger` and load only when selected |
| `shadowed` | A root `AGENTS.md` beside one of those three files | Not loaded, unless a `CLAUDE.md` imports it with `@AGENTS.md` |
| `listing` | The name and description of each skill, command and subagent | Loaded while the listing fits its budget (below) |
| `trigger` | Skill bodies, command bodies, rules with `paths:`, a subdirectory's `CLAUDE.md` or `AGENTS.md` | Loaded when invoked, when a matching file is touched, or when the agent works in that directory |
| `opened` | A skill's `references/`, docs linked from always-loaded text | Read only if the agent opens the file |

An inventory row is a file, so a file that is partly loaded (HTML comments stripped from
`CLAUDE.md`) is counted whole, and the total is an upper bound for it. Auto memory is the
exception: the row holds only the first 200 lines or 25 KB of `MEMORY.md`.

Auto memory and the output style are read only with `--user-dir`. Memory lives at
`<user-dir>/projects/<slug>/memory/MEMORY.md`, where the slug is the absolute path of the
**primary** checkout with every non-alphanumeric character turned into a hyphen. A linked
worktree shares its main checkout's memory, so the script resolves the worktree's `.git`
file to the main checkout before building the slug. When nothing is found under the slug
the inventory prints an `unmeasured` row instead of staying silent.

## The listing budget

Each skill's `description` plus `when_to_use` is cut at 1,536 characters in the listing.
The whole listing has a budget of 1% of the model's context window. Past it, Claude Code
keeps every skill *name* and drops *descriptions*, least-invoked skills first.

Consequences for an audit:

- `listing` text is not guaranteed to be loaded. `skill-listing over=true` in the inventory
  means some descriptions are not reaching the model in a typical session.
- Over budget, the listing is a zero-sum pool: a longer description on one skill removes
  the description of another. Deleting or shortening is worth more here than anywhere else.
- The inventory converts the budget at four characters per token, which reproduces the
  8,000-character figure the docs have used for a 200k window. The docs give no exact rate,
  so treat the comparison as approximate near the boundary. `/doctor` in a live session
  gives the real figure.
- The user can raise the budget (`skillListingBudgetFraction`) or change single skills
  with `skillOverrides`: `"name-only"` keeps the name and drops the description,
  `"user-invocable-only"` and `"off"` remove the skill from the listing. With `--user-dir`
  the inventory applies all of these (user settings, then the project's), so the figures
  are the ones the session pays. On one machine that moved the reading from 74,264
  characters against 8,000 to about 41,000 against 16,000.
- The budget scales with the context window. `--context-window` has no silent default:
  left out, 200,000 is assumed and the output says `(assumed)`.
- `chars` is the listing a session in this repo loads (project and user skills).
  `shipped_chars` is the listing of the skills the repo ships, priced for whoever installs
  them and untouched by this user's overrides. They are separate pools: do not add them.

## What the inventory cannot see

It reports these as `unmeasured` rows, or not at all. Name them in `baseline.md`.

| Source | Why it is unmeasured | How to measure it |
|---|---|---|
| Hook output (a `SessionStart` hook that prints context) | Produced at runtime | Run the hook by hand and count its stdout |
| MCP server tool descriptions | Fetched from the server | `/context` in a live session |
| Plugin skills and hooks | Depends on which plugins are enabled | `/context`, or the `init` event of a `claude -p --output-format stream-json` run |
| The system prompt and built-in tool descriptions | Not on disk | `/context` |
| Managed (organisation) instructions | Outside the repo and the user directory | Ask the administrator |

The cheapest ground truth for a single session is the `InstructionsLoaded` hook, which
fires for every `CLAUDE.md` and rules file as it loads and says why. It does **not** fire
for an `AGENTS.md` that Claude Code reads directly; it does fire when a `CLAUDE.md` imports
that `AGENTS.md`. [assets/load-log-settings.json](../assets/load-log-settings.json) wires
it to a log file.

## Shipped text

A plugin or skills repo holds two instruction surfaces: the text that loads when someone
works *in* the repo (`project`), and the text the repo *ships* to its users (`shipped`).
They need separate ledgers. The dead-reference scan defaults to `project` because shipped
text describes other people's repos: its `dist/` and `vendor/` are not this repo's paths.
On one skills repo, 25 of 25 sampled `shipped` hits were such paths, against 2 hits in
`project` scope, both directories created at runtime.

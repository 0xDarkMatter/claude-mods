# Skill Creation Protocol

> **The one doc to read before building a claude-mods skill.** It sequences the whole
> lifecycle — is-it-warranted → frontmatter → body → resources → tests → repo wiring →
> ship — and points to the adjacent docs that own each layer. It **restates none of
> them**: each step cites its authority and adds only the repo-specific fact that lives
> nowhere else.

**How to use this.** Read top to bottom once. Follow the steps in order; skip a step only
when there's a clear reason it doesn't apply. Where a step says "→ see X", X is the
single source of truth for that layer — go there for detail, come back here for sequence.

**Adjacent docs this protocol orchestrates:**

| Layer | Authority | Owns |
|---|---|---|
| Authoring method | `skill-creator` skill (`Skill` tool) | concrete-examples → plan → init → edit → package → iterate; description-as-trigger; progressive disclosure |
| Frontmatter fields + size | [SKILL-SUBAGENT-REFERENCE.md](SKILL-SUBAGENT-REFERENCE.md) | allowed top-level keys, `metadata` block, license/author rules, the size rule (body and references) |
| Naming & layout | [naming-conventions.md](../rules/naming-conventions.md) | `-ops` suffix, kebab-case, the three subdirs |
| Resource contract | [SKILL-RESOURCE-PROTOCOL.md](SKILL-RESOURCE-PROTOCOL.md) | scripts/assets/references: streams, exit codes, `--help`, `--json`, staleness verifier |
| Terminal output | [TERMINAL-DESIGN.md](TERMINAL-DESIGN.md) | TTY glyphs/panels via `skills/_lib/term.sh` |

When two sources disagree, **this table decides** which one wins for that layer. The
notable case: the bundled `skill-creator` says "name + description only, no other
frontmatter fields" — that is Anthropic's portable default. **In this repo,
SKILL-SUBAGENT-REFERENCE overrides it** (we require `license` + `metadata.author`).

---

## Step 0 — Is a skill warranted?

→ method: `skill-creator` Steps 1–2 (work concrete usage examples first, then plan the
reusable contents).

Repo-specific gates before you scaffold anything:

- **A skill is comprehensive operational knowledge.** If the thing is a one-line
  behavioural directive ("always prefer `uv`"), it's a **rule** (`rules/`), not a skill.
  If it's context-isolation/worker behaviour, it may be an **agent** (`agents/`). See
  [ARCHITECTURE.md](ARCHITECTURE.md) for the skill-vs-rule-vs-agent split.
- **Don't duplicate an existing skill.** Search `skills/` first; prefer extending one.
- If it is a skill, it almost certainly takes the **`-ops` suffix** (→ naming-conventions).

## Step 1 — Scaffold

→ method: `skill-creator` Step 3 (a hand-made skeleton; this repo's copy bundles no
`init_skill.py`, and Anthropic's upstream has dropped it).

The skill directory MUST contain `scripts/`, `references/`, and `assets/` — create them
even if empty, with a `.gitkeep` (→ naming-conventions, "Directory Structure"). The
directory name is kebab-case and matches the frontmatter `name` exactly.

## Step 2 — Frontmatter to spec

→ authority: [SKILL-SUBAGENT-REFERENCE.md](SKILL-SUBAGENT-REFERENCE.md) — "Skill
Frontmatter - the rule": the six Agent Skills spec fields plus Claude Code's documented
fields, all top-level. That is the only legal field list. `skill-creator` says to use only
`name` and `description`, and Anthropic's upstream `package_skill.py` (not bundled here)
rejects anything outside the six. That is the claude.ai upload rule. A claude-mods skill may also use Claude Code's fields when it
needs their behaviour, at the cost of not being uploadable as-is.

claude-mods house rules layered on top (checklist, not a restatement):

- [ ] `license: MIT` (exception: `skill-creator` keeps its custom license)
- [ ] `metadata.author: claude-mods`
- [ ] `depends-on` / `related-skills` live **under `metadata`** as **comma-separated
      strings** — never arrays, never top-level. Omit entirely if empty.
- [ ] `name` matches the directory.
- [ ] Lists are block style (`- item` per line), never `[a, b]`: the spec's validator
      parses frontmatter with strictyaml, which rejects flow style.

## Step 3 — Body (progressive disclosure)

→ authority: `skill-creator` ("Progressive Disclosure", "What to Not Include") for
method; "The size rule" in [SKILL-SUBAGENT-REFERENCE.md](SKILL-SUBAGENT-REFERENCE.md#rules-for-claude-mods-skills)
for limits.

The load-bearing rules: the **`description` is the trigger** (put every "when to use"
cue there, never in the body); keep the **body under 500 lines and ~5,000 tokens**
(after auto-compaction Claude Code keeps only the first 5,000 tokens of an invoked skill,
so a longer tail silently drops; `tests/skill-size.sh` warns); split detail into
`references/*.md` (one concept per file, linked directly from SKILL.md, a `## Contents`
list once a file passes 100 lines); **don't ship** README/CHANGELOG/INSTALL files inside
a skill.

## Step 4 — Resources (scripts / assets / references)

→ authority: [SKILL-RESOURCE-PROTOCOL.md](SKILL-RESOURCE-PROTOCOL.md) — its §10
compliance checklist is the gate for anything executable.

In one line: stdout is data-only, semantic exit codes, `--help` with an EXAMPLES section,
the first-comment-block contract, validate agent-supplied input. Every reference/asset
must be **cited from SKILL.md** or it's dead weight the router never finds. If the skill
encodes fast-moving external facts (model IDs, API params, action versions), ship the
`--offline`/`--live` **staleness verifier** (§7) so drift trips a tripwire instead of
rotting. TTY output → [TERMINAL-DESIGN.md](TERMINAL-DESIGN.md).

## Step 5 — Tests

Add `tests/run.sh` — an **offline, self-contained** behavioural suite that exits nonzero
on any failure and prints a skip message (exit 0) on unsupported platforms. Pattern after
[`skills/supply-chain-defense/tests/run.sh`](../skills/supply-chain-defense/tests/run.sh).

**Test floor (non-negotiable):** every NEW skill ships **at least one** smoke assertion
in `tests/run.sh` — structure/frontmatter checks alone (already required by Step 6's
gate) don't count. If nothing else, assert the skill's primary script runs and exits 0
on its documented happy path.

**If your suite asserts on the skill's own frontmatter shape** (e.g. requiring
`when_to_use:` to exist, or a specific `metadata` key), **say so in a comment right next
to that assertion**. A later trim/cleanup lane edits SKILL.md bodies and frontmatter
without necessarily reading every skill's test suite — an unstated contract is what let
a 2026-07 description-trim pass delete `r-ops`'s `when_to_use` field and break CI, because
the field's own suite required it and nothing at the edit site said so (fixed in
17c8a3a). The comment is the fix: state the contract where the assertion lives, not just
in the trim commit that later re-discovers it.

No registration needed: [`tests/run-skill-tests.sh`](../tests/run-skill-tests.sh) globs
`skills/*/tests/run.sh` and runs them all in CI. If the skill ships a verifier script,
also add an offline-mode assertion to [`tests/check-resources.sh`](../tests/check-resources.sh)
(PR CI, may block), and a step for its `--live` mode in the scheduled
[`freshness.yml`](../.github/workflows/freshness.yml), which never blocks a PR. Nothing
schedules a verifier for you; `check-resources.sh` fails the PR when a `--offline`/`--live`
verifier has no step (the protocol's §7 says how to exempt one).

## Step 6 — Repo integration (the doc-drift gate)

[`tests/doc-drift.sh`](../tests/doc-drift.sh) blocks CI unless docs match disk. Before you
commit:

- [ ] Add a **README skill-table row** — `skills/<name>/` must appear in `README.md` (the
      gate requires one row per skill).
- [ ] Bump the **count headers** in `README.md`, `AGENTS.md`, and `docs/PLAN.md` (skills
      total).
- [ ] Add the skill to **exactly one rack pack** in `.claude-plugin/marketplace.json`, then
      run `bash tests/packs.sh --write` to refresh the table in [PACKS.md](PACKS.md). The
      gate fails on a skill in no pack; a `metadata.depends-on` target must sit in the same
      pack or in `cm-core`.
- [ ] Any new repo-relative markdown link must resolve (no ghost references).

## Step 7 — Validate & ship

- [ ] [`tests/validate.sh`](../tests/validate.sh) passes (naming + description budget).
- [ ] [`tests/spec.sh`](../tests/spec.sh) passes: the spec's **official** validator,
      `skills-ref`, plus Claude Code's fields. Gate on official validators, never a
      hand-rolled reimplementation.
- [ ] [`tests/skill-hygiene.sh`](../tests/skill-hygiene.sh) passes. A new skill may add
      none of its four quiet failures: a side file SKILL.md never names, a
      `related-skills` entry the body never mentions, a `scripts/...` call relative to the
      cwd (write `"<skill-dir>/scripts/x"`), or a `metadata.owns` another skill claims.
- [ ] `claude plugin validate` passes. It checks the plugin and marketplace manifests
      only; it does not read SKILL.md frontmatter.
- [ ] `skill-creator` Step 5 if a distributable `.skill` is needed (a zip of the folder;
      upstream `package_skill.py` automates it). claude.ai accepts only the six spec
      fields, so strip Claude Code fields from the packaged copy.
- [ ] Commit per [commit-style.md](../rules/commit-style.md) (`feat(skills): …`).

---

## At a glance

```
0 warranted?  → skill-creator §1-2 + ARCHITECTURE (skill vs rule vs agent)
1 scaffold    → skill-creator Step 3 (mkdir); 3 subdirs (naming-conventions)
2 frontmatter → SKILL-SUBAGENT-REFERENCE (+ license:MIT, metadata.author)
3 body        → skill-creator + size rule (description=trigger, <500 lines AND ~5k tokens, refs 1 deep, Contents past 100 lines)
4 resources   → SKILL-RESOURCE-PROTOCOL (§10 gate; staleness verifier if external facts)
5 tests       → tests/run.sh → run-skill-tests.sh; verifier → check-resources.sh
6 integrate   → doc-drift.sh: README row + count bumps + no ghost links
7 ship        → validate.sh + spec.sh + skill-hygiene.sh + claude plugin validate + package + commit
```

This doc owns the **sequence and the test/CI/counts bookend**. Everything else is owned by
the adjacent doc named at each step — read that doc for depth, this one for order.

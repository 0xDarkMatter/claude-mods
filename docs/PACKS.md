# Packs

A **pack** is a subset of this repo's skills published as its own plugin, so a folder,
a role or a session can switch one domain on by plugin id instead of loading every skill.
A **loadout** is the set of packs switched on somewhere. Packs are optional: the
whole-repo `claude-mods` plugin and the copy installers (`scripts/install.sh`,
`scripts/install.ps1`) work exactly as before and know nothing about packs.

```json
{ "enabledPlugins": { "cm-core@claude-mods": true, "cm-python@claude-mods": true } }
```

**Maintenance.** `.claude-plugin/marketplace.json` is the source of truth. The tables
below are generated from it: after changing a pack, run `bash tests/packs.sh --write`.
A new skill must be added to exactly one pack in the same commit, or `tests/packs.sh`
(part of `just check`) fails.

## How one repo publishes many plugins

Each pack is one marketplace entry, and no skill folder moves:

```json
{
  "name": "cm-python",
  "description": "...",
  "source": "./skills",
  "strict": false,
  "skills": ["./python-env", "./python-typing-ops"]
}
```

Why this shape, from the official docs (read 2026-11-21):

| Choice | Supporting line |
|---|---|
| The entry needs no per-pack `plugin.json` | "**No `plugin.json`**: the entry is the manifest regardless of `strict`." ([marketplace reference](https://code.claude.com/docs/en/plugins/marketplace-reference)) |
| `skills` may name single skill folders | "Directories to scan for skills, each a directory of `<name>/SKILL.md` folders or one folder holding `SKILL.md` directly." ([manifest reference](https://code.claude.com/docs/en/plugins/manifest-reference)) |
| `source` is `./skills`, not the repo root | The repo root has a `plugin.json`. With one present, `strict: true` "appends the entry's component fields to `plugin.json`" (every pack would load every skill, plus the root's hooks, commands and agents), and `strict: false` is a "Conflict. The plugin fails to load". `skills/` has no manifest and no `hooks/`, `commands/` or `agents/` folder, so a pack loads its listed skills and nothing else. |
| `strict: false` | Not needed while `skills/` has no `plugin.json`. It is there so that adding one fails loudly instead of quietly changing what every pack loads. |

Consequences worth knowing:

- **A pack carries skills only.** Hooks (the security set included), commands
  (`/git-ops`, `/conduct`, `/save`, `/sync`), agents, output styles and rules are not in
  any pack: a machine that has only packs has none of them, and still needs the copy
  install for them. Claude Code does not load a plugin's `rules/` or `CLAUDE.md` at all,
  so rules come from the copy install alone. The installers have no skills-free mode
  yet: they copy every skill as well, which doubles the skills of any pack that is also
  on (see "Do not combine install styles" below).
- **Pack skills are namespaced**: `cm-python:python-env`. A bare name (`python-env`)
  still resolves to the pack's skill when no personal skill has that name (measured on
  Claude Code 2.1.303), which is why skills the rules call by bare name can live in
  `cm-core`.
- **`skills/_lib` travels with every pack.** A pack's plugin root is `skills/`, and
  Claude Code copies the whole plugin root into its cache, so `../_lib/term.sh` resolves
  the same way it does in `~/.claude/skills` after a copy install. The price is disk:
  each installed pack caches a copy of all of `skills/` (about 17 MB today), though only
  its listed skills load.
- **Nothing auto-enables.** An unmet plugin dependency drops the whole plugin, so packs
  declare no dependencies and a loadout lists every pack it wants. The gate keeps each
  skill's `metadata.depends-on` inside its own pack or `cm-core`.
- **Do not combine install styles for the same skill.** With the whole-repo plugin and a
  pack both enabled, every skill of that pack is listed twice, once as
  `claude-mods:<skill>` and once as `cm-<pack>:<skill>`, and its description is paid for
  twice. The same holds for a copy install plus a pack
  (the personal `<skill>` beside `cm-<pack>:<skill>`), where a bare name resolves to the
  personal copy. This follows from plugin namespacing in the docs; it has not been
  measured in a live session.
- **Packs set no `version`.** The whole-repo plugin pins one in `plugin.json`; packs
  leave it out, so Claude Code computes one per commit.

## Why these packs

Membership follows evidence, in this order:

1. **Hard dependencies** (`metadata.depends-on`) stay in one pack: the Python cluster
   (`python-async-ops`, `python-database-ops`, `python-fastapi-ops`,
   `python-observability-ops` need `python-typing-ops` or `python-async-ops`) and
   `auto-skill` with `skill-creator`. These are the only `depends-on` edges in the repo.
2. **`cm-core` holds what the always-on parts call by name.** Each member, and what
   names it:

   | Skill | Named by |
   |---|---|
   | `tool-discovery` | Routes every "which skill or agent" question; `AGENTS.md` |
   | `git-ops` | `commands/git-ops.md`, `agents/git-agent.md` |
   | `github-ops` | `rules/release-review.md` (the release flow it gates) |
   | `push-preflight` | `rules/release-review.md`, `rules/public-posts.md` |
   | `review` | `commands/conduct.md`, `agents/test-review-agent.md` |
   | `supply-chain-defense` | `rules/supply-chain.md`, `hooks/pre-install-scan.sh`, `hooks/manifest-dep-scan.sh`, `hooks/config-change-guard.sh` |
   | `prompt-injection-defense` | `rules/prompt-injection.md`, `hooks/session-start-unicode-scan.sh`, `hooks/pre-commit-unicode-scan.sh` |
   | `security-ops` | `rules/supply-chain.md` (the reactive audit beside `supply-chain-defense`) |
   | `loop-ops` | `rules/loop-engineering.md` (the playbook every scheduled loop is sent to) |
   | `repo-doctor` | `rules/agentic-quality.md` |
   | `claude-code-ops` | Related skill of `tool-discovery`, `mcp-ops`, `fleet-ops`, `fleet-worker`; the reference for hooks and skills themselves |
   | `pigeon` | `hooks/check-mail.sh`, `commands/sync.md`, `rules/loop-engineering.md` |

3. **Everything else groups by domain**, using each skill's `metadata.related-skills`
   as the tie-breaker. Related skills are soft pointers and do cross packs.

Size limits, enforced by the gate: 3 to 15 skills, and at most 6,000 listing characters
a pack. Claude Code drops descriptions once the listing passes a budget that scales at
1% of the context window ([skills docs](https://code.claude.com/docs/en/skills)), and
the cap keeps one pack from crowding out the rest. 6,000 is a judgment, not a
documented limit. `cm-core` is the pack every loadout carries, and sits at 4,877.

The prefix is `cm-` because Claude Code rejects third-party plugin names that start
with `claude-`, so `claude-mods-python` is not available.

### Placements that could go either way

| Skill | Placed in | The other reading |
|---|---|---|
| `auth-ops` | `cm-backend` (it is used while building APIs) | A security pack beside `security-ops` |
| `ca-trust-ops` | `cm-systems` (it checks a machine) | A security pack beside `security-ops` |
| `security-ops`, `loop-ops` | `cm-core` | A security pack and `cm-fleet`, as playbooks for one kind of work |
| `package-manager-ops` | `cm-frontend` | `cm-php` (it covers Composer too); `ddev-ops` and `craftcms-ops` relate to it |
| `payloadcms-ops` | `cm-frontend` | `cm-backend`; its related skills are TypeScript, React and Next.js |
| `hono-ops` | `cm-backend` | `cm-devops` beside `cloudflare-ops` |
| `cloudflare-ops`, `sentry-ops` | `cm-devops` | `cm-backend` |
| `evals-ops` | `cm-agent-dev` | `cm-quality` or `cm-fleet`; it relates to all three |
| `sandbox-ops` | `cm-fleet` | `cm-devops` |
| `linear-ops` | `cm-project` | `cm-fleet` (it coordinates agents in Linear) |
| `atomise` | `cm-project` | A reasoning method, not project knowledge; it has no natural pack |
| `screenshot` | `cm-media` | `cm-quality` (visual verification) |
| `web-perf-ops`, `a11y-ops` | `cm-frontend` | `cm-quality` |
| `unfold-admin` | `cm-python` | No other Django skill exists to sit with |
| `log-ops`, `markitdown` | `cm-shell` | `cm-data` |
| `summon`, `introspect` | `cm-agent-dev` | `cm-core`, if session recovery should be on everywhere |

There is no security pack. With `security-ops` in `cm-core`, `auth-ops` and
`ca-trust-ops` alone would be a pack of two, under the minimum of three, so each went to
its other home.

Not put in `cm-core`, though rules name them: `adr-ops` (`rules/agentic-quality.md`) and
`fleet-ops` (`rules/loop-engineering.md`, `rules/worktree-boundaries.md`). Each is named
as the playbook to open for one kind of work, and that work has its own pack.

## Cost

"Listing chars" is `description` + `when_to_use`, which Claude Code loads for every
listed skill in every session. The tables give characters only, because that is what
the gate measures. They give no token figure: the characters-per-token rate of a skill
listing has not been measured, and each entry also costs a little beyond its text (one
reading on Claude Code 2.1.303: about 53 tokens per listed skill at 150-character
descriptions). `/doctor` has Claude Code's own number for a real session.

<!-- packs:begin (generated by tests/packs.sh --write) -->

| Pack | Skills | Listing chars | Loadout entry |
|---|---|---|---|
| [cm-core](#cm-core) | 12 | 4,877 | `"cm-core@claude-mods": true` |
| [cm-fleet](#cm-fleet) | 7 | 2,779 | `"cm-fleet@claude-mods": true` |
| [cm-agent-dev](#cm-agent-dev) | 9 | 3,447 | `"cm-agent-dev@claude-mods": true` |
| [cm-shell](#cm-shell) | 8 | 1,640 | `"cm-shell@claude-mods": true` |
| [cm-project](#cm-project) | 9 | 2,785 | `"cm-project@claude-mods": true` |
| [cm-quality](#cm-quality) | 10 | 4,402 | `"cm-quality@claude-mods": true` |
| [cm-python](#cm-python) | 10 | 1,956 | `"cm-python@claude-mods": true` |
| [cm-frontend](#cm-frontend) | 12 | 5,121 | `"cm-frontend@claude-mods": true` |
| [cm-php](#cm-php) | 4 | 1,722 | `"cm-php@claude-mods": true` |
| [cm-backend](#cm-backend) | 8 | 2,958 | `"cm-backend@claude-mods": true` |
| [cm-data](#cm-data) | 5 | 2,110 | `"cm-data@claude-mods": true` |
| [cm-devops](#cm-devops) | 10 | 4,055 | `"cm-devops@claude-mods": true` |
| [cm-systems](#cm-systems) | 5 | 2,856 | `"cm-systems@claude-mods": true` |
| [cm-design](#cm-design) | 4 | 2,243 | `"cm-design@claude-mods": true` |
| [cm-graphics](#cm-graphics) | 4 | 1,569 | `"cm-graphics@claude-mods": true` |
| [cm-media](#cm-media) | 4 | 1,086 | `"cm-media@claude-mods": true` |
| **All 16 packs** | **121** | **45,606** | |

### cm-core

Always-on base: the skills the rules, hooks and commands call by name - git and GitHub flow, push preflight, review, dependency and prompt-injection defense, security audit, loop governance, repo audit, Claude Code internals, tool routing, inter-session mail

| Skill | Listing chars |
|---|---|
| [tool-discovery](../skills/tool-discovery/) | 194 |
| [git-ops](../skills/git-ops/) | 299 |
| [github-ops](../skills/github-ops/) | 475 |
| [push-preflight](../skills/push-preflight/) | 387 |
| [review](../skills/review/) | 275 |
| [supply-chain-defense](../skills/supply-chain-defense/) | 449 |
| [prompt-injection-defense](../skills/prompt-injection-defense/) | 484 |
| [security-ops](../skills/security-ops/) | 775 |
| [loop-ops](../skills/loop-ops/) | 434 |
| [repo-doctor](../skills/repo-doctor/) | 399 |
| [claude-code-ops](../skills/claude-code-ops/) | 481 |
| [pigeon](../skills/pigeon/) | 225 |

### cm-fleet

Parallel agent work: worker fan-out, test-gated landing, improvement loops, cloud sandboxes

| Skill | Listing chars |
|---|---|
| [parallel-ops](../skills/parallel-ops/) | 543 |
| [fleet-ops](../skills/fleet-ops/) | 414 |
| [fleet-worker](../skills/fleet-worker/) | 316 |
| [iterate](../skills/iterate/) | 269 |
| [moonshot](../skills/moonshot/) | 439 |
| [spawn](../skills/spawn/) | 262 |
| [sandbox-ops](../skills/sandbox-ops/) | 536 |

### cm-agent-dev

Building on and extending Claude: the Claude API, MCP servers, skill authoring, evals, permissions, session analysis and recovery

| Skill | Listing chars |
|---|---|
| [claude-api-ops](../skills/claude-api-ops/) | 838 |
| [mcp-ops](../skills/mcp-ops/) | 248 |
| [skill-creator](../skills/skill-creator/) | 162 |
| [auto-skill](../skills/auto-skill/) | 171 |
| [evals-ops](../skills/evals-ops/) | 603 |
| [deadweight](../skills/deadweight/) | 572 |
| [setperms](../skills/setperms/) | 215 |
| [introspect](../skills/introspect/) | 346 |
| [summon](../skills/summon/) | 292 |

### cm-shell

Modern CLI tool skills: file and code search, find-and-replace, line counts, JSON/YAML processing, log analysis, document conversion, task running

| Skill | Listing chars |
|---|---|
| [file-search](../skills/file-search/) | 152 |
| [find-replace](../skills/find-replace/) | 174 |
| [structural-search](../skills/structural-search/) | 274 |
| [code-stats](../skills/code-stats/) | 219 |
| [data-processing](../skills/data-processing/) | 211 |
| [log-ops](../skills/log-ops/) | 121 |
| [markitdown](../skills/markitdown/) | 293 |
| [task-runner](../skills/task-runner/) | 196 |

### cm-project

Project knowledge and planning: decision records, doc consolidation, knowledge bundles, scaffolding, plans, code explanation, tech-debt scans, Linear

| Skill | Listing chars |
|---|---|
| [adr-ops](../skills/adr-ops/) | 276 |
| [doc-scanner](../skills/doc-scanner/) | 345 |
| [okf-ops](../skills/okf-ops/) | 287 |
| [scaffold](../skills/scaffold/) | 322 |
| [project-planner](../skills/project-planner/) | 158 |
| [explain](../skills/explain/) | 215 |
| [atomise](../skills/atomise/) | 279 |
| [techdebt](../skills/techdebt/) | 376 |
| [linear-ops](../skills/linear-ops/) | 527 |

### cm-quality

Testing, debugging and change safety: test engineering, Playwright, Cypress, debugging, profiling, refactoring, migrations

| Skill | Listing chars |
|---|---|
| [test-engineering](../skills/test-engineering/) | 641 |
| [playwright-ops](../skills/playwright-ops/) | 300 |
| [cypress-ops](../skills/cypress-ops/) | 478 |
| [debug-ops](../skills/debug-ops/) | 443 |
| [perf-ops](../skills/perf-ops/) | 474 |
| [refactor-ops](../skills/refactor-ops/) | 347 |
| [fineprint](../skills/fineprint/) | 406 |
| [statecraft](../skills/statecraft/) | 438 |
| [hindsight](../skills/hindsight/) | 421 |
| [migrate-ops](../skills/migrate-ops/) | 454 |

### cm-python

Python: environments, typing, async, pytest, FastAPI, databases, observability, CLIs, PyPI publishing, Django Unfold admin

| Skill | Listing chars |
|---|---|
| [python-env](../skills/python-env/) | 159 |
| [python-typing-ops](../skills/python-typing-ops/) | 157 |
| [python-async-ops](../skills/python-async-ops/) | 161 |
| [python-pytest-ops](../skills/python-pytest-ops/) | 159 |
| [python-fastapi-ops](../skills/python-fastapi-ops/) | 164 |
| [python-database-ops](../skills/python-database-ops/) | 171 |
| [python-observability-ops](../skills/python-observability-ops/) | 168 |
| [python-cli-ops](../skills/python-cli-ops/) | 130 |
| [pypi-ops](../skills/pypi-ops/) | 285 |
| [unfold-admin](../skills/unfold-admin/) | 402 |

### cm-frontend

JavaScript and TypeScript front ends: React, Vue, Next.js, Astro, Tailwind, shadcn/ui, Payload CMS, accessibility, Core Web Vitals, package managers

| Skill | Listing chars |
|---|---|
| [javascript-ops](../skills/javascript-ops/) | 247 |
| [typescript-ops](../skills/typescript-ops/) | 404 |
| [react-ops](../skills/react-ops/) | 254 |
| [vue-ops](../skills/vue-ops/) | 231 |
| [nextjs-ops](../skills/nextjs-ops/) | 836 |
| [astro-ops](../skills/astro-ops/) | 463 |
| [tailwind-ops](../skills/tailwind-ops/) | 228 |
| [shadcn-ops](../skills/shadcn-ops/) | 613 |
| [payloadcms-ops](../skills/payloadcms-ops/) | 410 |
| [a11y-ops](../skills/a11y-ops/) | 452 |
| [web-perf-ops](../skills/web-perf-ops/) | 485 |
| [package-manager-ops](../skills/package-manager-ops/) | 498 |

### cm-php

PHP sites: Craft CMS, Laravel, DDEV local environments, Mix-to-Vite and Vue 2-to-3 front-end upgrades

| Skill | Listing chars |
|---|---|
| [craftcms-ops](../skills/craftcms-ops/) | 446 |
| [laravel-ops](../skills/laravel-ops/) | 393 |
| [ddev-ops](../skills/ddev-ops/) | 468 |
| [frontend-upgrade-ops](../skills/frontend-upgrade-ops/) | 415 |

### cm-backend

Services and command-line tools: API design, REST, authentication and authorization, Hono, Go, Rust, Bash, CLI patterns

| Skill | Listing chars |
|---|---|
| [api-design-ops](../skills/api-design-ops/) | 528 |
| [rest-ops](../skills/rest-ops/) | 220 |
| [auth-ops](../skills/auth-ops/) | 540 |
| [hono-ops](../skills/hono-ops/) | 238 |
| [go-ops](../skills/go-ops/) | 344 |
| [rust-ops](../skills/rust-ops/) | 314 |
| [bash-ops](../skills/bash-ops/) | 545 |
| [cli-ops](../skills/cli-ops/) | 229 |

### cm-data

Databases and analysis: PostgreSQL, SQLite, SQL patterns, R, LevelDB stores

| Skill | Listing chars |
|---|---|
| [postgres-ops](../skills/postgres-ops/) | 595 |
| [sqlite-ops](../skills/sqlite-ops/) | 633 |
| [sql-ops](../skills/sql-ops/) | 189 |
| [r-ops](../skills/r-ops/) | 402 |
| [leveldb-ops](../skills/leveldb-ops/) | 291 |

### cm-devops

Infrastructure and delivery: Docker, Kubernetes, Terraform, CI/CD, nginx, monitoring, Sentry, Cloudflare, Process Compose, portless

| Skill | Listing chars |
|---|---|
| [docker-ops](../skills/docker-ops/) | 850 |
| [kubernetes-ops](../skills/kubernetes-ops/) | 697 |
| [terraform-ops](../skills/terraform-ops/) | 339 |
| [ci-cd-ops](../skills/ci-cd-ops/) | 284 |
| [nginx-ops](../skills/nginx-ops/) | 244 |
| [monitoring-ops](../skills/monitoring-ops/) | 254 |
| [sentry-ops](../skills/sentry-ops/) | 437 |
| [cloudflare-ops](../skills/cloudflare-ops/) | 381 |
| [process-compose-ops](../skills/process-compose-ops/) | 278 |
| [portless-ops](../skills/portless-ops/) | 291 |

### cm-systems

Workstation and network diagnosis: Windows, macOS, DNS and routing, Asus routers, CA trust checks

| Skill | Listing chars |
|---|---|
| [windows-ops](../skills/windows-ops/) | 881 |
| [mac-ops](../skills/mac-ops/) | 275 |
| [net-ops](../skills/net-ops/) | 691 |
| [asus-router-ops](../skills/asus-router-ops/) | 288 |
| [ca-trust-ops](../skills/ca-trust-ops/) | 721 |

### cm-design

Design assets: colour, icons, SVG brand tinting, Figma

| Skill | Listing chars |
|---|---|
| [color-ops](../skills/color-ops/) | 256 |
| [icon-ops](../skills/icon-ops/) | 930 |
| [svg-brand-tint-ops](../skills/svg-brand-tint-ops/) | 300 |
| [figma-ops](../skills/figma-ops/) | 757 |

### cm-graphics

Creative coding: generative art, three.js, isometric scenes, Mapbox maps

| Skill | Listing chars |
|---|---|
| [genart-ops](../skills/genart-ops/) | 399 |
| [threejs-ops](../skills/threejs-ops/) | 605 |
| [isometric-ops](../skills/isometric-ops/) | 282 |
| [mapbox-ops](../skills/mapbox-ops/) | 283 |

### cm-media

Media files: ffmpeg, yt-dlp, background removal, screenshots

| Skill | Listing chars |
|---|---|
| [ffmpeg-ops](../skills/ffmpeg-ops/) | 288 |
| [ytdlp-ops](../skills/ytdlp-ops/) | 280 |
| [rembg-ops](../skills/rembg-ops/) | 389 |
| [screenshot](../skills/screenshot/) | 129 |

<!-- packs:end -->

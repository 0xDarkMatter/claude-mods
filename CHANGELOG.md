# Changelog

All notable changes to claude-mods are documented here. Format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow
[Semantic Versioning](https://semver.org/). Fuller narrative entries for
feature releases live in the README "Recent Updates" section.
## [Unreleased]

## [3.10.0] - 2026-12-22

Ten new skills, the skills split into 16 packs you can switch on one at a time, testing
rebuilt around proof that a test can fail, and guards for TLS verification and tool loops.

Two changes need action. **`testgen` and `testing-ops` are now `test-engineering`**: the
installers remove the old copies, and `/testgen` keeps working for this release only.
**`pm-audit --json` now emits `pm-audit/v2`**, where `fix` is an object instead of a string.

### Added

- **`shadcn-ops` skill: shadcn/ui with the CLI pinned, never `@latest`.** A resolver prefers
  the project's locked devDependency, then a matching global, then `<pm> dlx shadcn@<pin>`.
  Third-party registries are treated as untrusted code (view, `--dry-run`, `--diff` before
  any add). Covers admin dashboards in depth, Base UI vs Radix vs React Aria, Tailwind v4
  theming, monorepos and registry authoring, with a read-only `shadcn-audit.py` (exit 10 on
  findings) and a staleness verifier. Facts checked against the 4.23.0 CLI source.

- **`deadweight` skill: find the dead weight in what an agent loads, then prove what can
  go.** `context-inventory.py` sorts every instruction file by scope and load class
  (always, listing, trigger, opened, shadowed), including auto memory, the active output
  style and the settings that change the skill listing's budget; it ratchets the
  always-loaded bytes against a budget and finds dead path references, in backticked
  commands too. `ledger.py` checks a claim-by-claim ledger (stale, restated, enforceable,
  misplaced, safety and so on), counts each line once however many claims share it,
  reports lines no claim covers, and forecasts the cut including kept claims that get
  shorter (`target_bytes`). Byte counts are the same on a CRLF checkout as in CI.
  `eval-plan.py` sizes an ablation eval before anyone pays for it: run count, cost ceiling
  and the smallest pass-rate difference the design can detect. The eval itself is
  pre-registered, isolated per condition and decided by a three-outcome rule (keep, cut,
  undecided), so absence of evidence never deletes text.

- **`fineprint` skill: the rules a codebase relies on but never states.**
  `candidates.py` counts the places code assumes without enforcing (trust-me operators,
  swallowed failures, obligation words in comments), so a large result is narrowed by
  risk before anyone reads it. The skill then
  ranks the implicit invariants, picks the cheapest sufficient check and records how
  strongly each was checked with one of six labels, so a sampled rule is never reported
  as proven. Rules that hold are locked in as types, constraints, tests or assertions.

- **`statecraft` skill: hidden state machines, checked across every ordering.** Write a
  small model of the flags, statuses and retries, and `explore.py` walks every reachable
  state: exit 0 holds, 10 counterexample with the shortest trace, 11 when a bound stopped
  the search, which is never reported as holding. `--mermaid=trace` draws the
  counterexample path, and timers that can expire mid-operation are modelled behind a flag.

- **`hindsight` skill: past bug fixes become property tests, proved against history.**
  `fix-commits.py` lists candidate fixes from one `git log` pass. `verify-history.py`
  takes a fix out by reverting it on today's code (falling back to its parent commit) and
  shows the new test fails without the fix and passes with it; "too weak" and "failed for
  another reason" are their own exit codes.

- **`moonshot` skill: targets set absurdly high on purpose.** The campaign above
  `iterate` for 100x-faster or half-the-code goals: an oracle proved able to fail,
  approaches ordered by ceiling, a plateau rule on a log scale for ratio targets, a
  counter-metric so the target is not met by cheating, and pauses where a strategy trades
  away something the user has not agreed to give up. Presets `warp` and `halve`.

- **Rack packs: the skills as 16 plugins you can switch on one domain at a time.** The
  marketplace now lists `cm-core`, `cm-fleet`, `cm-agent-dev`, `cm-shell`, `cm-project`,
  `cm-quality`, `cm-python`, `cm-frontend`, `cm-php`, `cm-backend`, `cm-data`, `cm-devops`,
  `cm-systems`, `cm-design`, `cm-graphics` and `cm-media` beside the whole-repo plugin, so a
  folder's settings can enable `"cm-python@claude-mods": true` and nothing else.
  Every skill is in exactly one pack, and no skill folder moved: each pack is a marketplace
  entry with `source: "./skills"` and an explicit `skills` list. `cm-core` is the base every
  loadout carries, and includes `security-ops` and `loop-ops`. Packs carry skills only;
  hooks, commands, agents and output styles still need the script install, which is
  unchanged, as is the whole-repo plugin. `docs/PACKS.md` has the membership, the reasoning
  and each pack's listing cost. New gate `tests/packs.sh` (in `just check` and CI) checks coverage,
  that pack paths exist (which `claude plugin validate` does not), size limits and that the
  doc's table matches the manifest; `tests/install-copy.sh` pins that both installers still
  copy `skills/` unchanged. Not yet verified: a pack installed from the marketplace in a live
  session. A throwaway plugin with the same `skills` list shape, loaded with `--plugin-dir` on
  Claude Code 2.1.303, loaded exactly its listed skills.

- **`supply-chain-defense` `release-check.sh`: the cooldown for tools no registry covers.**
  Given a GitHub release (owner/repo and tag) and the file downloaded from it, such as a
  Git for Windows installer, it reports the release's age, the CVE IDs its notes name,
  whether the file's SHA-256 matches the asset digest or the notes' hash table, and on
  Windows its Authenticode status and signer beside `--reference`, the installed binary.
  Verdicts: `hold` (10) while any evidence is missing, `waiver-recommended` (11) when CVE
  IDs, hash and the same signer certificate are all there, and `refuse` (12) at any age when
  the hash contradicts the release or a different signer (or none, where the installed
  version is signed) signed the file. A renewed certificate, same subject and new
  thumbprint, holds instead: refusing every release after a yearly renewal would teach
  people to ignore 12. A renewal never reaches 11. It recommends and never waives; a person
  decides and records it. Only Authenticode is checked, so other hosts and file types can
  at best hold. Live-checked on Windows against the 2.56.1 release and real Authenticode
  signatures (not on the installer itself); the suite runs offline on shims.

- **`linear-ops` skill**: run Linear over its MCP server or GraphQL API, and coordinate agents in
  it. The hard rules lead with what bites first: an unknown `team` or `state` on `list_issues`
  returns an empty list, so a typo reads as "no work", and a default 50-row list is 67 KB. A gate
  table covers the writes that reach further than they look: `merge_diff` is a real GitHub merge,
  cancelling an issue closes linked PRs, delegating to the Linear agent can spend AI credits, and
  batch-trashing archived issues is reported to destroy them for good. Fifteen references hold all
  84 MCP tools, GraphQL recipes for each job, per-object restore paths, webhooks and OAuth, magic
  words, and how to claim, hand off, ask, decide, report and close as an agent. One of them,
  `agent-operations.md`, is for a coordinator running Linear for a swarm of agent sessions and
  people: the MCP connector writes as the human, so the agent needs its own user and key, read
  before the first card; lanes with no Linear tool report to one writer; the card's state is the
  claim lock; reading states misses comments; and Linear normalises Markdown, so re-read and
  assert one match before patching. Each lesson is tagged measured, inferred or untested. Ships
  `watch-comments.py` (one stdout line per new comment by anyone but the agent, so a Monitor wakes
  a session without spending model tokens; read-only, tested against a loopback stand-in only),
  `linear-gql.py` (right auth header per token, a 200 with `errors` fails, refuses mutations unless
  allowed, keeps the token on `linear.app`, and `--validate` checks a shape against the live schema
  with no credentials), `scan-magic-words.py` (what a PR body would close on merge), a standing-rules
  template for a project's `AGENTS.md`, and a staleness verifier wired into the weekly Freshness job.
  MCP reads were measured and every GraphQL operation validated against the live schema; writes come
  from schemas and docs and were not exercised.

- **`test-engineering` skill** (replaces `testgen` and `testing-ops`): tests that earn
  their CI seconds. A test's value is what it catches divided by what it costs, and seven
  modes work one side or both. **design** lists the failure modes first, from a gap-class
  checklist. **write** proves every test against a planted mutant. **audit** puts a mutation
  and blind-review catch half beside a JUnit and CI cost half, and writes a per-file ledger.
  **prune** deletes what catches nothing, one module per PR, with revert-and-run evidence.
  **speed** offloads first, then runs only what changed, then runs in parallel within
  machine limits, then runs faster. **gate** blocks on exact checks only (ruff F811 lost
  tests, PHPUnit `failOnRisky`) plus a measured time budget. **triage** rules on red tests,
  survivors, flakes and AI-reviewer comments, each with evidence. Ships `mutate.mjs`, a
  zero-dependency harness (vitest, jest, pytest, go, phpunit, pest, any command) that
  restores files from memory, refuses red or incomplete baselines, brackets batches with
  null controls and strips secret-looking env vars. It also ships seven stdlib Python
  scripts:
  - `suite-profile.py`: JUnit from any runner gives time, the slowest tests, flakes
    (pass-on-retry included) and a before/after comparison.
  - `budget-gate.py`: a ratchet. The suite may not get slower, and no new slow test gets in.
  - `ci-audit.py`: billed minutes per change, each job rounded up as GitHub bills it, and
    workflow waste CI1-CI4 (no cancel-in-progress, no timeout, no path filter, no cache).
  - `coverage-overlap.py`: per-test coverage subsets, as prune candidates.
  - `oracle-scan.py`: tests that re-type the source's formula, re-declare its functions or
    call it on both sides of an assertion. Advisory.
  - `affected.py`: a committed path map turns a diff into the test commands it needs, and
    falls back to the full suite on any change it cannot scope.
  - `run-plan.py`: offload targets ranked with cost notes (own machines, CI, metered
    sandboxes), local workers sized to free CPU and memory, and each runner's
    parallel/changed/shard/JUnit commands.
  The skill also ships a per-repo `.test-profile.yml`, slop (S1-S18) and gap (G1-G13)
  catalogues, a tiered CI template and an AGENTS.md Testing section. The catch side rests on
  a 13-repo survey: suites that were all green killed 74% of authored mutants, and 20 of 20
  behaviours a blind reviewer predicted were untested survived. Every new script check was
  watched failing against a planted mutant before it was kept.

- **`test-review-agent`**: blind, read-only (Read, Grep, Glob) test-suite reviewer, spawned by
  test-engineering's audit, prune and triage modes.

- **`security-ops`: optional discovery companion**: `cloudflare/security-audit-skill`,
  referenced at a pinned, reviewed commit rather than vendored.

- **`sentry-ops`: Sentry error reporting that sends only what you decided.** SDK choice by
  runtime, with Astro on Cloudflare Workers as the worked case, and each onboarding default
  treated as a cost, privacy or performance decision. Sentry's v11 removed `sendDefaultPii`, so
  older advice now does nothing while an unset `dataCollection` collects everything. Ships a
  strict baseline and a tested `beforeSend` scrubber, `envelope-sink.py` (a loopback fake-DSN
  listener with a byte-level leak check, for proving a setup without traffic to Sentry), and a
  staleness verifier whose `--live` mode trips when the SDK gains a `dataCollection` category
  the baseline doesn't turn off. Every claim is labelled measured, code, docs, inferred or open.

- **`sandbox-ops`: hosted cloud sandboxes, with boat.dev in depth.** One skill for running
  work on rented boxes without leaking them, losing work or leaking keys. boat.dev, the
  provider in production use, keeps its full profile from fleetflow's host driver and a
  week of field use: the box lifecycle, box naming (`<who>-<what>-<MMDD-HHMM>`), the
  golden-snapshot exception, cost and start limits, fleetflow remote lanes and Codex on a
  box, a one-time GitHub Actions runner with fallback to GitHub's runner, Docker and DDEV
  on a box, and the security model. E2B, Modal, Vercel Sandbox, Daytona and Fly Machines
  get one card each, and four provider-neutral references cover lifetime traps, one key
  per process, security and residency, and the lifecycle verbs side by side. Ships
  `check-sandbox-facts.py --provider ...` (`--offline` in PR CI; `--live` weekly against
  each provider's docs) and `confirm-gone.sh --provider ...`, a read-only deletion check,
  plus the repo's first trigger evals (`evals/`).
  - `confirm-gone.sh` no longer reports a still-listed boat box as gone: under
    `pipefail`, `printf | grep -q` failed on a long list. It also runs on macOS's bash
    3.2, and a box that `list --all` shows counts as present even when `info` never
    answered.

- **A tool loop guard (opt-in).** `hooks/tool-loop-guard.sh` moves Factory Droid 1.0's
  loop rule into the harness. The 3rd identical tool call in a row gets a nudge, and the
  6th is denied. A call is identical when its input and its result both match the last
  one, so a poll whose output changes keeps running. The count is kept per session and
  per subagent, and the hook fails open. It is wired by hand on PreToolUse, PostToolUse
  and PostToolUseFailure, not through `hooks.json`, because a hook that denies calls is
  the user's choice to turn on. `tests/hooks.sh` covers the nudge, the deny, a changing
  poll, separate sessions and pruning, and each case fails against a broken copy of the
  hook.

- **`ca-trust-ops`: check a machine against a CA distrust event.** A read-only checker for
  macOS, Linux and WSL (`check-ca-trust.sh`, bash 3.2) and Windows (`check-ca-trust.ps1`,
  PowerShell 5.1 and 7) reports, per client and per CA bundle, whether the machine still
  trusts a compromised CA's keys: curl, git, Python, Node, the Windows store, `curl.exe`
  and WSL are probed against the incident's test hosts, and system, Homebrew, certifi,
  pip, Node, Git for Windows, Composer and WSL bundles are matched by public key. A
  client's refusal counts as PASS only after its own control page opened and the checker's
  own handshake confirmed the test chain, so a blocked host, a filtering proxy, a reset or
  an expired leaf reads UNKNOWN, never PASS. It writes nothing, uses no proxy and contacts
  only the incident's hosts. Everything incident-specific lives in a validated pack
  (`assets/incidents/<id>.conf`); the first is the eMudhra compromise of October 2026, and
  `references/incident-packs.md` with `scripts/pack-keys.sh` is how to add the next. The
  bash bundle scan finds candidates in one awk pass and hashes only those, where hashing
  every certificate took 5 s per bundle. The suite (stand-in clients, real clients against
  local test servers, a PowerShell environment-restore test) is backed by 57 deliberate
  mutants, each caught by a named test. Its test certificates carry the keyUsage and key
  identifiers that Python 3.13+'s strict verification demands; without them every real
  Python case read UNKNOWN on Linux CI only, and a first check now names the offending chain.

- **`fleet queue` and `/conduct`: the coordinator's landing ritual as a command.**
  `fleet queue <lane> <tip>...` lands reviewed lanes one at a time. Before each land it
  waits for the base to settle, checks the tip is the reviewed one (or a rebase with the
  same outcome), trial-merges it and audits the would-be merge: a changelog line dropped by
  a merge resolution, a glued entry, a change to a released section, a new duplicate
  definition, or a deny-listed name (`--deny-file`, a private list). It retries a live owner
  or a held landing marker quietly and stops at the first failure. `/conduct` walks the
  whole ritual (`skills/fleet-ops/references/conduct.md`): pin the coordinator, inventory,
  intake, review each diff against its brief, land, write the wave's changelog entry, ask
  before pushing, then sweep, prune and archive. The lane brief gains COORDINATOR and
  CHANGELOG fields.

- **A TLS-verification guard.** `hooks/pre-tls-verify-ask.sh` asks before a command turns
  certificate checks off (`curl -k`, `wget --no-check-certificate`,
  `NODE_TLS_REJECT_UNAUTHORIZED=0`, git `http.sslVerify false`, npm `strict-ssl false`, pip
  `--trusted-host`, composer `secure-http false`, PowerShell `-SkipCertificateCheck` and
  more), and says when a switch outlives the session. It asks rather than denies, because a
  self-signed certificate on a local dev host is the one legitimate case, and it reads the
  command with a quote- and heredoc-aware lexer, so a commit message or a search that
  quotes `curl -k` stays silent. `hooks/post-tls-verify-scan.sh` advises when an edit
  switches verification off in code or config (`verify=False`, `rejectUnauthorized:
  false`, `CURLOPT_SSL_VERIFYPEER`, `InsecureSkipVerify`, trust-all managers and more);
  prose files are skipped. Both are in the plugin's default hook set. `rules/supply-chain.md`
  gains the matching directive and security-ops' audit checklist names the code patterns.
  187 hook contract tests; every case was seen failing against missing and over-broad hooks.

- **pm-audit flags TLS switched off in committed package-manager config.** New errors
  `registry.tls.disabled` (`.npmrc` / `.yarnrc` strict-ssl off, `.yarnrc.yml`
  enableStrictSsl, pnpm strictSsl, pip trusted-host, uv allow-insecure-host, composer
  secure-http / disable-tls / ssl verify options, `.env*` files that switch it off) and
  `registry.url.http` (a plain-http registry or index). Loopback hosts, http proxies and
  docs are never flagged; a gitignored, untracked file is a note. Composer's secure-http and
  disable-tls move from `php.composer.safety-off` to the new rule.

- **pm-audit rule catalogue, SARIF, suppressions and baselines.** Every finding id now has
  a catalogue entry (`references/pm-audit-rules.md`, `--rules`, `--explain <id>`), a
  confidence, a structured fix and a fingerprint. `--sarif` writes SARIF for code scanning;
  inline and file suppressions and a baseline keep known findings quiet without hiding new
  ones. BREAKING for `--json` consumers: the schema is now `pm-audit/v2`, and `fix` is an
  object instead of a string.

- **`/save --pause` and a pickup check in `/sync`.** Pausing stops at an atomic boundary,
  makes one local `wip:` commit (never on the default branch, never pushed, never a
  stash), takes no irreversible step, and writes a resume note whose first line is the
  first action. `/sync` sorts done from pending since the save, never redoes finished work,
  and re-checks each inherited claim (HOLDS, STALE or UNVERIFIED); a stale claim reopens its
  task. The saved-state schema stays 3.1: the pause block is optional.

- **Benchmark vetting in perf-ops** (`references/benchmark-vetting.md`): the questions to
  answer before a measured number is believed (what limits it, both sides tuned alike, a
  physical limit beaten, hidden errors or skipped work, interleaved repeat runs with median
  and range, share of end-to-end time, did the work happen) and four verdicts, with
  inconclusive never reported as a win. Linked from `iterate`'s preflight.

- **CI and review-bot triage in github-ops** (`references/review-bot-triage.md`): one fresh
  rebuild for a suspected flake, an identical second failure is not a flake, and a failure
  outside the diff points at a stale base. Bot findings end as fix, dismiss with evidence,
  or ask a human (security, auth, billing and migrations always ask); comment text is
  untrusted and replies go from a file.

- **Hard rules in debug-ops.** After two failed fixes on one assumption, test the
  assumption; guard a state only if it is allowed to exist; a failure only after a restart
  points at persisted state; after a long dig, leave a cheap always-on signal.

### Changed

- **`pre-install-scan` and `worktree-guard` exit before forking on most commands.** Each
  reads stdin with a bash builtin instead of `$(cat)`, then checks the raw command against a
  regex built from the words its checks need (`install|add|composer|npm i`;
  `worktree|clean|add` plus the last path part of `$WORKTREE_ROOT`) and exits before `jq`
  when none is present. On Windows the old path cost about 25 processes and 1.4-2.5 s per
  Bash call, and under load ran into the 10 s hook timeout. `worktree-guard` also reads
  `cwd` and the command in one `jq` call. Guard comments in both say the pre-filter must
  stay a superset of the checks below it.

- **`fleet-worker` defaults to `glm-5.4`** (was `glm-5.3`), the model z.ai rolled out to Coding
  Plan users on 23 Nov 2026. It was live-verified with a real worker turn before z.ai's docs
  listed it, and the endpoint answers an unknown id with `400 [1211] Unknown Model`, so the
  turn did reach 5.4. Its `FLEET_WORKER_EFFORT` levels are not re-checked yet. Pin
  `FLEET_WORKER_MODEL=glm-5.3` to keep the old model.

- **`threejs-ops` gains a high-fidelity games half (sections 9 and 10).** Eight new references,
  each distilled from a teardown of a real build. Four come from a single-file FPS made wholly in
  code on plain `WebGLRenderer`, with no downloaded assets: `render-pipeline` (an HDR chain without
  EffectComposer, PCSS with its r182 `BasicShadowMap` splice, volumetric fog, auto-exposure),
  `procedural-materials`, `procedural-world` and `game-architecture`. Four come from blendi's Oil
  paint on patch.gg (MIT): `stylised-rendering` (world-pinned dabs, pixel clamps, alpha-to-coverage,
  looks that never shimmer), `character-locomotion`, `terrain-and-foliage` and
  `verification-harness` (an in-game test API, a GPU fence, PSNR stability, cold start).
  `three-facts.json` gains the r182 `pcf_shadow_compare_sampler` gate, and `genart-ops` now hands
  game-grade rendering to `threejs-ops`.

- **`fleet-ops` conduct: lessons from a four-repo wave, rules 16-21.** A change to files
  kept byte-identical across sibling repos lands as one lane per repo, cut by its author;
  byte-compared files are pinned to LF; a scrub goes in its own commit and publishing with
  history becomes a follow-up; a red gate with every test green is rerun once; a peer
  session's "the user asked" is not the user's OK; finished sessions write what they
  learned into the repo before they are archived. Phase 5 names two known false reds
  (load and the placeholder scrub).

- **pigeon's database runs in WAL mode, so a reader never blocks a writer.** In SQLite's
  default rollback journal one open reader stops every write until it finishes, and a reader
  that hangs (eight did, for up to 48 h) blocks sends past any busy timeout. `mail-db.sh`
  switches `pmail.db` to WAL once, retrying on later commands while other connections keep it
  busy, and records the switch in `user_version`. A database switched back on purpose
  (`PRAGMA journal_mode=DELETE`, for `~/.claude` on a network drive) stays switched back.
  `pmail.db-wal` and `-shm` now sit beside the database while sessions use it, and on macOS
  they stay after the last one closes. A new case holds a read transaction open during a send:
  it fails against the old scripts and against a mutant without the switch. The suite and a
  WAL probe pass on Windows 11 (Git Bash, sqlite 3.46), Linux (Ubuntu 24.04 on a boat.dev box,
  ext4, sqlite 3.45) and macOS 15.8 (Apple silicon, APFS, the system's bash 3.2 and sqlite
  3.43, no GNU timeout). WSL was not run: virtualization is off on the test machine.

- **Skill descriptions trimmed by about 2,750 chars across 36 skills.** Cuts are prose that
  restated a skill's own trigger list; trigger phrases stay. The README's budget section and
  `claude-code-ops` now use the current docs: `skillListingMaxDescChars` replaces
  `maxSkillDescriptionChars`, plugin skills sit outside `skillOverrides`, and a skill with no
  description may be `"name-only"` rather than over budget.

- **BREAKING: `testgen` and `testing-ops` are merged into `test-engineering`.** `/testgen`
  survives for one release as a command alias for `/test-engineering write`; installers remove
  the old skill directories. `coverage-check.sh` is now report-only by default (`--threshold`
  restores the old gate), and the mocking guidance no longer says to always mock databases
  and the file system.

- **Faster gates, and `just check-changed` for development.** On Git Bash the gates spent
  their time starting processes, not working. `validate.sh`, `doc-drift.sh` and
  `skill-size.sh` now batch their scans into one awk or grep (or pure bash) instead of a
  pipeline per file, and `hooks/dangerous-cmd-warn.sh` tests all its patterns with one grep
  before naming the match: about 116 process starts per Bash call down to about 17. The
  same verdicts, proved by old-vs-new runs on deliberately broken trees. `validate.sh` no
  longer dies silently part-way when a skill lacks `name:` or `description:`, and its
  skill-frontmatter section is gone (`spec.sh` failed on every mutation it caught).
  `just check-changed [base]` runs only the gates and suites covering what changed
  (`tests/changed-map.tsv`), four at a time, with shared or unmapped paths running
  everything. `just check` is still the landing gate.

- **fleet-ops: far fewer processes on Git Bash.** The self-test took 37 minutes and started
  126,000 processes, because every `$(...)`, pipe stage and `head`/`awk`/`tr` is a Windows
  process. `fleet.sh`, `sweep.sh`, `sessions.sh` and the shared `_lib/term.sh` now do their
  hot work (lane-file reads, colouring, panel rows, prune's session joins, the sweep's
  per-lane lookups) with builtins and `printf -v` setters, and read the lane files with one
  `stat`. Output is unchanged: old and new were diffed byte for byte over every status,
  prune and read-only sweep view in ASCII, UTF-8 and forced-colour modes. The `fleet queue`
  live-owner case no longer uses a fixed 4 s deadline that a loaded machine could outrun:
  `FLEET_QUEUE_EXPIRE_AFTER_LANDS` (a test seam in `queue.sh`) now says the deadline has
  passed once the first land attempt returns, so no wall-clock guess is left. Self-test:
  37 min and 126,000 processes down to 18 min and 68,000; the e2e from 53 s to 26 s.

- **A security-release exception to the 7-day cooldown.** A release that patches a
  published CVE may skip the wait, but the CVE label alone waives nothing, because
  "critical fix, upgrade now" is the lure a hijacked publish uses. Published CVEs must be
  named by ID for that exact version, in an advisory or in the vendor's own release notes
  (git's GHSA still read "patches are being discussed" when Git for Windows 2.56.1 shipped
  the fix). The artifact must match a checksum or signature from the vendor's own channel,
  and a signed binary must keep the installed version's signer: a hijacked release account
  can rewrite notes and hashes, not the signing key. Nothing but the patched package may
  move in the lock, a person approves it (a dependency via staging), and the PR or install
  note records the waiver. `rules/supply-chain.md` says why each condition is there;
  `supply-chain-defense` carries the procedure and the tooling below.

- **`preinstall-check.sh` recommends a waiver when OSV backs it (exit 11).** For a package
  inside the cooldown it asks OSV whether a non-withdrawn advisory with a CVE ID names
  exactly this version as its fix. If one does, the record says a waiver may be requested,
  with the CVE IDs, advisory URLs and what a person still checks (vendor checksum, lock
  diff, staging, the record). It never waives and still has no flag to: OSV down or
  unreadable, a fix in another version, or an advisory with no CVE ID all stay the plain
  hold (10), and 10 and 7 both outrank 11 in a mixed run. The TSV record gains a sixth
  column, `waiver`; `--json` records gain a `waiver` object and `meta.waiver_recommended`.

- **review: state the intent first, then a lead judgment.** Every finding is sorted into
  act on, consider, noted or dismissed with a reason; a review with no findings is valid;
  `--second-opinion` adds an independent reviewer from another model family. The PRAISE
  severity is gone, and the `--json` CI gate now reads `bucket == "act_on"` (findings keep
  their `severity`).

- **Lane briefs gain ACCEPTANCE, TIMEBOX, FORBIDDEN and a fixed REPORT shape**, and
  fleet-ops states who owns what comes back: review the diff, not the report; a new round
  goes to a fresh agent with the combined brief; a missing or inconclusive result is not a
  pass; the author never verifies its own change.

- **Tests need two checks** (`rules/agentic-quality.md`): a test must go red when the
  behaviour breaks and stay green through a refactor that keeps what callers observe. The
  rule lists five ways a test goes hollow, and reports label each claim measured, inferred
  or guess.

- **push-preflight ships env templates.** `.env.example`, `.env.sample` and
  `.env.template` pass the forbidden-file check; their content is still secret-scanned in
  Step 6, and real env files stay forbidden.

- **The weekly Freshness job now runs every skill's live fact check, and a PR can no longer
  ship one it skips.** Eight skills (cloudflare-ops, mcp-ops, migrate-ops, pypi-ops, react-ops,
  rust-ops, tailwind-ops, vue-ops) shipped an `--offline`/`--live` verifier that
  `.github/workflows/freshness.yml` never called, so their drift could never fail a run. Each
  now has a `freshness-step.sh` step; pypi-ops checks its `assets/publish.yml` pins against the
  GitHub API. `tests/check-resources.sh` finds every `skills/*/scripts/` file naming both flags
  and fails the PR when no step runs it, unless it is in an `__fv_exempt` list with a reason
  (fleet-doctor and loop-doctor check the local machine, not shipped facts); it also fails a
  stale exemption and a step naming a script no longer on disk.

- **CI does less work on a pull request.** A new push cancels the superseded run, jobs have
  timeouts, and a PR runs only the checks covering what it changed. Every commit on `main`
  still gets the full sweep.

- **mcp-ops teaches the v2 MCP ecosystem.** Spec revision 2026-07-28 (sessionless requests,
  `server/discover`, no server-to-client requests), the Python SDK 2.x (`FastMCP` renamed
  `MCPServer`, transport settings on `run()`, `ToolError` vs `MCPError`), FastMCP 4, and the
  TypeScript SDK v2 split packages (`registerTool`, `serveStdio`, `createMcpHandler`, and a
  codemod). A new `references/v2-migration.md` maps the version boundary with its sources and
  lists what was not verified; the five references were ported, dropping several v1-era errors
  on the way, and the verifier labels PyPI rows as PyPI.

- **migrate-ops targets Python 3.15, TypeScript 7 and Go 1.27.** New guidance covers Python's
  UTF-8 default encoding and lazy imports, TypeScript 7's native compiler (no compiler API
  until 7.1, so tools that consume it stay on 6.0), and Go 1.26/1.27's generic methods,
  json/v2 backing and removed GODEBUG settings.

- **react-ops and vue-ops teach Jotai 3, Vitest 5, Pinia 4 and VueUse 15.** Their `--live`
  verifiers had tripped on all four new majors; the prose was checked against each project's
  release notes or migration guide (cited inline) before the facts moved. Jotai gets a v2-to-v3
  change table (`atomFamily` to `jotai-family`, `loadable` removed, ESM only, a mount-timing
  change); both testing references get Vitest 5's floors (Node 22.12, Vite 6.4 as a required
  peer) and the changes that break suites (`clearMocks` on by default, unawaited `.resolves`
  failing, top-level `vi.mock`, the `>` test-name separator, the `.vitest/` artifact
  directory); Pinia 4 gets its install line (`@vue/devtools-api` is now a required peer) and
  VueUse 15 its breaking changes. The facts files now carry major-bearing prose tokens ("Vitest
  5", "Pinia 4", ...), so `--offline` fails if the prose stops naming the documented major.

- **The README leads with what the plugin does, shown in real runs.** A "What you get" list,
  then "See it work": `fleet status` and `fleet sweep` in a throwaway repo, the live staleness
  verifiers catching drift, `push-preflight` refusing a commit that carries a key, and
  `docker-audit` on its own bad fixture, with light and dark screenshots under
  `docs/screenshots/`. Installation moves up, and the long inventories fold into expandable
  blocks.

### Fixed

- **loop-ops states the current native scheduling limits.** A recurring `/loop` or
  `CronCreate` task now expires after 30 days, not 7 (Claude Code v2.1.330). Cloud scheduled
  tasks start in auto mode and can wait on a permission prompt, where the skill said they had
  no permission mode and never prompted. Their `claude/` branch prefix is a default, not a push
  gate, so protect `main` on GitHub. Run caps are hourly, not daily. Checked against the docs
  on 2026-12-22.

- **One stale fact no longer hides the rest of the weekly Freshness job.** GitHub skips the
  steps after a failed one, so the first drift stopped every check below it. Each check now
  runs whatever came before, the job still fails if any did, and `tests/check-resources.sh`
  fails a PR that adds a step without the condition.

- **repo-doctor's live checks match Claude Code's reworded memory docs.** The facts about
  what loads at launch still hold; only the pages' phrasing moved.

- **windows-ops `safe-disable-startup.ps1` writes a machine entry's flag to HKLM.** It wrote
  every StartupApproved flag to HKCU, but Windows' startup UI writes machine entries' flags
  to HKLM and Explorer was seen honouring those, so entries it "disabled" may have kept
  starting. Each source now routes to the overlay in its own hive, the status byte is read
  by its low bit, and a batch with a machine entry is refused unless elevated (exit 5,
  nothing written; `-WhatIf` previews without admin).

- **adr-ops `adr-touching.py` reads MADR `NNNN-slug.md` records.** It globbed only
  `ADR-*.md`, so a repo with `docs/adr/0001-slug.md` got "no ADR governs" for every path,
  and fleetflow's plan-lint ADR check went silently blind there. Both styles now load.

- **sentry-ops `envelope-sink.py listen` refuses a port another process holds, on Windows
  too.** Python's `HTTPServer` sets `SO_REUSEADDR`, and on Windows two sockets that both set
  it can listen on the same address and port. So with another Python `http.server` on the
  port, the sink printed `listening`, the SDK's traffic went to that server, and exit 7
  ("port busy") never fired. `just check` failed sentry-ops this way while other sessions
  held 8194-8199. Node's servers don't set the option and already refused the sink. On
  Windows the sink now binds with `SO_EXCLUSIVEADDRUSE` and without `SO_REUSEADDR`. Linux and
  macOS are unchanged, because there the option never shares a live listener. A new case
  holds an OS-picked port the way `http.server` does and expects exit 7. It fails against
  the old script. When other sessions hold every port in 8194-8199, the suite's end-to-end
  and self-stop checks now fall back to an OS-picked port. Before, the first failed the gate
  and the second was skipped without a word.

- **pigeon no longer fails or double-sends when `pmail.db` is busy.** Every sqlite3 call ran
  with SQLite's default busy timeout of 0, so any concurrent reader (the check-mail hook runs
  in dozens of sessions) failed a write at once with `database is locked`. `broadcast` sent one
  INSERT per project, died part-way, and its retry re-sent to the projects already done: 239
  copies across 65 of 160 projects. Now every query waits up to 5 s for a lock (the hook 2 s),
  `broadcast` is one transaction that reaches every project or none, and steps after a
  commit can't fail the command. With GNU `timeout` on PATH each query is killed after 30 s
  (the hook 4 s); eight readers had been found hung for up to 48 h. The hook now renders all
  waiting mail with one query instead of about nine per message: 20 messages took 9.4 s
  against its 5 s timeout, and 15,664 stamp files in `/tmp` showed how often it was killed
  and re-run; it now takes about 1 s whatever the count. Ten new cases in
  `pigeon/tests/run.sh`: the six aimed at these bugs fail against the old scripts, and a
  mutant with busy timeout 0 fails only the lock-wait cases.

- **windows-ops `process-triage.ps1` reports real CPU rates.** The sample pass re-read
  every PID with `Get-Process -Id`, which scales with the whole process table, then
  divided by `-Sample`. On a ~1,200-process machine the pass ran far past the window,
  and one process read 5,135% of a core on 32 threads. Each snapshot is now one
  enumeration, each rate divides by that process's own measured elapsed time, and a PID
  whose start time changed between snapshots (reused) is dropped. The math moved into a
  pure `scripts/_lib/cpu-rate.ps1`. JSON rows gain `window_s`. New tests probe the math
  with synthetic snapshots on every PowerShell. On Windows, a real one-thread burner
  must read near one core and no row may exceed 100% x logical CPUs. Against the old
  script the burner read 418%.

- **`docker-doctor.py` tests no longer depend on the host having Docker.** The doctor
  checked whether the engine socket exists on the real filesystem even under its fake-host
  test hook. GitHub's Ubuntu runners ship Docker, so `/var/run/docker.sock` exists there
  and the "no runtime at all" case reported a `cli-missing` finding (exit 10) instead of
  exit 3: red on Linux CI, green on Windows and Docker-less machines. The socket check now
  goes through the fake host (`paths`), the fixture pins the socket absent, and a new
  `socket-present` case pins the other side. The new tests failed on the old doctor.

- **`postinstall-audit.py` no longer passes unread PyPI packages as clean.** It found a
  package's code only through `top_level.txt` and skipped any dist-info without one, with
  no message: a real venv printed "45 packages (45 scanned)" beside 93 dist-infos, so
  most modern wheels (protobuf among them) were never read. It now falls back to
  `RECORD` (narrowing a shared namespace dir such as `google/` to the dist's own
  children), resolves `top_level.txt` names that are single-file modules, and names any
  package it still cannot locate on stderr and in `meta.unscanned` with exit 5, never a
  `clean:` line; findings still win with 10. The reference's exit-code table now matches
  the script (no exit 7; `--deep` without GuardDog does not change the code). The new
  tests failed on the old script.

- **push-preflight scans what a new branch's first push sends, not the whole branch.**
  When `<remote>/<branch>` did not exist yet, the scan covered every commit on the branch,
  so a feature branch's first push re-scanned the main it was cut from and could be refused
  over lines an earlier PR had already published. `scripts/push-scope.sh` now defines the
  scope once for Steps 4, 6 and 7: an update scans `<remote>/<branch>..<branch>`, a new
  branch scans `<branch> --not --remotes=<remote>` (scoped to the pushed-to remote, so a
  base that exists only on another remote is still scanned), and only a remote with no refs
  gets the full-branch scan. 29 new assertions against a local bare remote.

- **mac-ops audits and the git-ops land plan no longer read a failed probe as a result.**
  `disk-health.sh` turned a failed `diskutil list` into no SMART check and no FAIL, a
  failed `mount` into skipped checks and a failed `df` into "100% free"; each is now a FAIL
  or a `NOT checked` WARN, because a check that cannot run reports the worst result it
  could have given. `quickrun.sh` read an audit that crashed before its SUMMARY as green; it
  is now a FAIL naming the script. `land-all.sh` turned a failed `rev-list` into "MERGED,
  prune candidate"; a failed probe is now an `ERROR` row with exit 3, and a failed
  `git worktree list` exits 2. 16 of 19 new assertions guard a fix and were seen failing.

- **mac-ops scripts honour `--json`, `--redact` and `--quiet`.** 21 of 23 scripts ran their
  own option loop and then handed an empty argv to the common flag parser, so `--quiet`
  printed banners, `--json` printed text and `--redact` output kept private IPs, serials
  and hostnames. Each now restores its argv after the loop. `disk-health.sh` read a failed
  `log show` as "0 IO errors", a PASS; it is now a `NOT checked` FAIL. 41 new assertions:
  the 34 guarding a fix were each seen failing, and 7 are controls.

- **Two supply-chain scanner blind spots no longer read as clean.** `scan-extensions.sh`
  dated items with GNU-only `find -printf`, so on BSD and macOS every item read
  `recent=no` and `--deep` scanned nothing; it now uses `-mmin`, and a probe that still
  fails reads `recent=unknown` and is scanned. `integrity-audit.sh` grepped UTF-16
  PowerShell profiles as ASCII and read them clean; a BOM file is now decoded first, and
  one that cannot be decoded is reported `NOT scanned`. 17 new assertions, each seen failing.

- **fleet-ops: the pre-land scrub no longer refuses embedded base64 fonts.** Random base64
  matched the scrub's X-marker term often enough to refuse any HTML report with an embedded
  font. `scrub_diff` now cuts each `data:<type>;base64,<payload>` run on an added line to
  its prefix before matching; a marker in prose, or beside a data URI, still refuses.

- **`postinstall-audit.py` no longer treats loopback addresses as exfil endpoints.**
  `http://127.0.0.1:*` or `http://0.0.0.0:8000` beside a credential-path or env read raised
  HIGH `cred-exfil` / `env-exfil`; loopback and `0.0.0.0` are now excluded, and a public raw
  IP still fires.

- **push-preflight's docs call `push-scope.sh` by its skill path**, so running it from a
  project root no longer fails or runs that project's own script.

- **pm-audit tests: a second `fresh()` no longer shadows the first** in the same embedded
  program (found by `fleet queue`'s duplicate-definition audit).

- **Coloured panels no longer lose columns to their own colour codes.** `term.sh` measured
  text that already carried ANSI escapes, so every escape byte counted as a column: with colour
  on, `term_panel_close` drew the `fleet status` footer 62 cells wide under an 80-cell header,
  `term_truncate` cut `loop-check`'s verdict row inside `ESC[33m` and mangled short coloured
  labels, and printf `%-14s` / `%-10s` shifted the fleet leaf rows' columns. `term.sh` now
  strips colour before it takes any width (`term_strip`, `term_vis_width`, `term_pad`,
  fork-free inside); panel bars measure their rendered strings, and a cut copies escapes whole
  and resets colour before the marker. A coloured render with its escapes stripped now equals
  the plain render, and UTF-8 rails pad to 14 columns, not 14 bytes.

- **Terminal panels count wide glyphs as two cells.** `term.sh` measured characters, so the
  ⚡ brand left `fleet status`'s header a cell past its footer, and MSYS bash (16-bit
  `wchar_t`) counted 🔁 as two characters and could cut it in half. Widths are now terminal
  cells from Unicode's East Asian Width table, counted on UTF-8 bytes so Linux, macOS and MSYS
  agree, and `term_truncate` never splits a glyph. In `term.ps1`, `Get-TermDisplayWidth`'s
  wide-glyph branch had never run, so `windows-ops` headers ran a cell long too; it now shares
  `term.sh`'s table (a gate keeps the two equal), and `Get-TermTruncated` copies colour
  escapes and emoji whole instead of cutting the raw string. The gate's wide-glyph probe pins
  `TERM`: GitHub's runners set none, bash then defaults it to `dumb`, and the probe's C-locale
  pass fell into ASCII mode and failed only in CI.

- **react-ops' Vitest setup type-checks again.** `import '@testing-library/jest-dom'` types
  its matchers on `jest.Matchers`, which Vitest 5 no longer reads, so every jest-dom matcher was
  a TS2339. The setup now calls `expect.extend(matchers)` and ships a `Matchers<R, T>`
  augmentation until jest-dom ships Vitest 5 types (testing-library/jest-dom#738). The same
  file's `jest-axe` example called `toHaveNoViolations()` instead of passing the matcher, and
  named Playwright's `--update-snapshots` flag where Vitest's is `-u`.

- **vue-ops' persisted-state example uses `pick`.** pinia-plugin-persistedstate v4 renamed
  `paths` to `pick`, so the old option no longer limited what was persisted.

- **Every PowerShell script now parses under Windows PowerShell 5.1.** 5.1, still the
  default shell on Windows, reads a script without a byte-order mark in the ANSI code page, so
  the em dashes, box rules and emoji in 13 of the 31 tracked `.ps1` files broke their parse,
  among them `skills/_lib/term.ps1`, which every PowerShell skill script loads; pwsh 7 reads
  UTF-8 and hid it. Tracked PowerShell files are now plain ASCII: decorative characters use
  the ASCII stand-ins `docs/TERMINAL-DESIGN.md` registers, `term.ps1` builds its glyphs from
  code points (its output is unchanged), and `phone-home-monitor.ps1` drops its PowerShell
  7-only `??`. A new gate, `tests/check-ps51-parse.sh`, fails on any non-ASCII byte and, on
  Windows, runs the real 5.1 parser over every file; it runs in `just check` and in both CI
  jobs.

- **fleet-ops: sweep and prune no longer call at-risk work removable.** `fleet sweep` no
  longer hides a tree's uncommitted files behind an earlier verdict: KEEP, REMOVE, PARK, a
  diff INSPECT and COMPETING rows now end `N uncommitted: <files>`, and their action says to
  commit or review that work first; an OVERLAP pair with an uncommitted side says so before
  "drop the other". `fleet prune` treats a lane with no commit of its own as *unstarted*, not
  merged: REVIEW until an archived owner is proven or it has sat unclaimed for
  `FLEET_PRUNE_UNSTARTED_DAYS` (30), shown by the sweep as the new informational `UNSTARTED`
  verdict. The new `sessions.sh named` makes a transcript whose `EnterWorktree` or
  `git worktree add` tool call names a tree a keep-only claim on it, pending calls included
  (window `FLEET_SESSION_NAMED_DAYS`, 7; the session running prune is exempt). Both came from
  a zero-commit lane that read SAFE / REMOVE while its session waited on its EnterWorktree
  prompt.

- **mapbox-ops no longer says a data-driven `icon-offset` is ignored.** `markers.md` and
  SKILL.md's third gotcha said GL JS v3 silently drops a `["get", …]` or `["case", …]`
  offset. The style spec marks `icon-offset` data-driven (since GL JS 0.29.0), and a
  headless render on GL JS 3.29.0 applied both forms. The anchoring section now says so,
  and the third gotcha is now `setStyle` wiping custom sources, layers and images.
  `three-custom-layer.md` gains the `## Contents` list a reference past 100 lines needs.

- **The mapbox-ops suite runs where only the `py` launcher exists, and leaves no
  bytecode.** It tried `python3` and `python` only, so a Windows machine with just `py`
  skipped every check and still passed; it now tries `py` too. Its `py_compile` checks
  wrote `scripts/__pycache__/` into the skill folder, which git doesn't ignore and
  `install.ps1` copies; it now compiles in memory with `PYTHONDONTWRITEBYTECODE=1`. Both
  were seen failing on the old suite.

## [3.9.0] - 2026-10-14

The Docker family rebuilt around the engine as well as the files, DDEV and package-manager
skills for agency PHP sites, AGENTS.md tooling end to end, lanes that live outside the
project, and the gates that keep 112 skills honest. Two skills were renamed:
`container-orchestration` is now `kubernetes-ops` and `push-gate` is now `push-preflight`;
the installers remove the old installed copies.

### Added

- **ddev-ops round 3: what an agent should know before it runs `ddev`.**
  - **Routes back to the host.** The auditor reports `exec-host` hook tasks (`host-hook`:
    a pre-start one runs on the first `ddev start` of a fresh clone), project host commands
    (`host-command`), compose mounts of the Docker socket (`docker-socket-mounted`) or of
    the home directory or a credential store in it (`home-mounted`), and credential files
    under `.ddev/`, such as an agent add-on's login or a key in `homeadditions/`
    (`credential-file`; high once git tracks one).
  - **More places for a committed secret.** `committed-secret` also reads committed
    `web_environment`, compose `environment:` blocks and nginx/Apache snippets.
  - **`unknown-key`** checks top-level keys against DDEV's own config schema (52 keys at
    v1.25.4), which DDEV doesn't enforce: it ignores a key it doesn't know. The weekly
    `--live` run re-reads the schema.
  - **Findings carry `file:line`** (`line` in `--json`), as docker-ops' auditor prints them.
  - **New guidance:** `ddev exec --dir` (DDEV doesn't follow the folder you run it from),
    OAuth callback URLs and webhooks per checkout, showing uploads from production instead
    of pulling them, keeping dumps out of an agent's context, AI agents inside DDEV, and
    `#ddev-silent-no-warn`.
  - SKILL.md runs its scripts as `"<skill-dir>/scripts/..."`, so its skill-hygiene
    baseline line is gone.

- **A machine-wide lane root: `WORKTREE_ROOT`.** Set it in Claude Code's `settings.json`
  `env` and lanes live at `$WORKTREE_ROOT/<repo>/<slug>`, outside every project dir, so
  `rg`, `fd`, `tokei` and `git add -A` in a project never see one. Unset, nothing changes.
  - `new-lane.sh` and `fleet init` place lanes there by default (an explicit fleet
    `worktree_root` still wins); the fleet-worker fan-out recipe uses `fleet-<id>` there.
  - The tools that find lanes see them there: `worktree-survey.sh`, `status.sh`,
    `fleet prune` and `fleet sweep` scan the root, and skip a same-named repo's lanes.
    `worktree-guard.sh` guards `rm`, `git rm` and `git worktree remove/prune` on it.
  - New opt-in hooks `worktree-create.sh` + `worktree-remove.sh` move Claude Code's own
    worktrees there too. The remove hook never forces and deletes only a merged
    `worktree-*` branch. Claude Code's sweep keeps hook-made trees, so `fleet sweep` marks
    them "hook-made" and `fleet prune` gives them the same care as `.claude/worktrees/`.
  - Fixed on the way: fleet.sh kept its default in a variable named `WORKTREE_ROOT`,
    which overwrote the machine's value for itself and every child it ran.

- **`tests/skill-hygiene.sh`: a ratchet against four quiet skill failures.**
  - **A side file SKILL.md never names.** The router can't find it. A named folder covers
    its files, and `_lib/` helpers are exempt.
  - **A `related-skills` entry the body never mentions.** The model never sees frontmatter
    metadata, so that hand-off never happens.
  - **`python scripts/x.py` run relative to the cwd.** From a project root it exits 127, or
    runs the project's own script (docker/skills #102).
  - **Two skills claiming one `metadata.owns` token.**

  The 159 violations that predate the gate are listed in `tests/skill-hygiene-baseline.txt`:
  a new violation fails, and so does a baseline line whose violation was fixed, so the list
  only shrinks. Each run starts with a self-test on a throwaway skills tree. The gate runs in
  `just check`, `check-fast` and CI. The Skill Resource Protocol now names the
  `"<skill-dir>/scripts/..."` form. docker-ops and kubernetes-ops name every related skill;
  portless-ops and process-compose-ops gain `owns`.

- **windows-ops: a WSL reference** (`references/wsl.md`), replacing the old "WSL issues -
  separate domain" line. It covers:
  - `.wslconfig` versus `wsl.conf`, and the 8-second rule: a setting applies only after
    the VM fully stops, and a malformed file is ignored without a word.
  - the keys that matter, and which networking mode ignores which (`localhostForwarding`
    in mirrored mode, `dnsProxy` outside NAT);
  - NAT versus mirrored reachability, the Hyper-V firewall, and DNS tunnelling;
  - why `/mnt/c` is slow and why file watchers miss Windows-side edits there;
  - each distro's `ext4.vhdx` (found through the `Lxss` key), and resizing, sparse and
    compacting per WSL version. `--set-sparse` needs `--allow-unsafe` on 2.5.6 to 3.0.1,
    and `--compact` arrived in 2.9.8 / 3.0.1;
  - the UTF-16 output trap of `wsl.exe` (`WSL_UTF8=1`).

  Facts come from Microsoft's WSL docs and WSL's own usage strings. net-ops' WSL DNS notes
  are corrected: with DNS tunnelling on, Windows resolves WSL's names, so NRPT and VPN
  hooks apply. Its notes and docker-ops' WSL mentions now link to the new reference.

- **docker-ops: Docker on your machine and in your repo** - the engine layer is folded in
  rather than split into a separate runtime skill, because a broken-engine prompt says
  "docker" and would collide with docker-ops anyway. The new SKILL.md opens with ten hard
  rules: destructive commands are tiered (a sweep stays a sweep even when everything is
  stopped); no bare `docker compose config`, which prints interpolated secrets and
  `env_file` contents; no secrets in layers; datastore ports bound to loopback; scanners
  pinned by SHA after March 2026's trivy-action compromise (GHSA-69fq-xp46-6x23); current
  base lines only; non-root verified with `docker inspect`; never start or reconfigure the
  engine for the user. Nine re-cut references: dockerfile, compose, supply chain and
  scanning, a destructive-command index covering Docker, Compose, kubectl, Helm and DDEV,
  providers and contexts, ports and networking, disk reclaim (Docker Desktop 4.59 stopped
  compacting its WSL disk), VM backends and emulation, and debugging. Stale advice is gone:
  `trivy-action@master`, an everyday `system prune -a --volumes`, `node:20`,
  `rm -rf /var/lib/apt/lists` (now cache mounts with `docker-clean` removed), and `version:`
  lines. Four tools, each with an offline suite (243 checks, 8/8 mutants killed):
  `docker-audit.py` (Dockerfile families D1-D11, Compose C1-C9, cross-tool IDs, inline
  pragmas that need a reason and may expire), `docker-doctor.py` (endpoint-first provider
  detection, engine down or hung, two providers running, missing credential helpers, VM disk
  far above engine data, Windows-reserved and WSL-side ports; it starts, prunes and
  compacts nothing), `check-image-tags.py` (do the pinned tags still exist for
  amd64+arm64?) and `check-docker-facts.py` (the weekly freshness job; its first live run
  caught Python 3.10's end of life on 2026-10-01).

- **`fleet sweep`: post-wave housekeeping in one ordered pass** - after a wave of chips,
  background agents or fleet lanes, `fleet prune` refused correctly but could not drain:
  a real 36-tree backlog read 0 SAFE, 31 REVIEW, with no next step for any of them. The
  sweep (`fleet-ops/scripts/sweep.sh`, `references/sweep.md`) reads prune's buckets and adds
  what prune cannot see. It finds lanes landed by content (`git merge-tree`: squash,
  cherry-pick) and competing lanes, i.e. the same files committed in one and uncommitted in
  another (shared ledgers and per-tree config excluded). It lists merged worktree-less
  branches, ghost entries, unregistered dirs and stale stashes, and names the sessions to
  archive. Each row carries the exact next action, and re-running after each step resumes
  the procedure, since nothing is cached. Archiving is agent-driven, one gated call each:
  a finished, idle session gets a `send_message` asking it to archive itself, while a
  session whose lane dir is gone is archived directly and never messaged, because a
  message would resume it into a dead tree. The live run found 7 such sessions, and 2 of
  22 empty orphan dirs still in use as an open session's cwd. `--apply` acts only on the
  zero-loss classes (ghost entries, merged unheld branches deleted by compare-and-swap,
  unclaimed empty dirs), each re-verified before it acts. A private never-push list
  (`~/.claude/never-push.txt`, never in a repo) parks branches whose history must not
  leave the machine and flags any with a remote copy as `LEAKED`. `parallel-ops` routes
  "clean up after a wave" to it, and git-ops' stale-branch hygiene check now points at it
  instead of a `git branch cleanup` command that does not exist. 32 fixture assertions in
  `fleet-ops/tests/sweep.sh`; nine guards, each seen failing against a mutant first.

- **pm-audit reads CI and deploy configs** - `package-manager-ops`' audit now covers the
  places a lockfile is actually installed: GitHub/GitLab/Bitbucket/CodeBuild configs,
  Dockerfiles and AWS CodeDeploy `appspec.yml` hook scripts. New findings:
  `deploy.install.unfrozen` (`npm install`, unfrozen Yarn/pnpm/Bun, `composer update`
  in CI or a deploy), `deploy.composer.dev` (a deploy without `--no-dev`, including the
  ramsey/composer-install action), `php.composer.v1` (end of life since 2026-05-30), and
  `registry.credentials.image` (CI writes `auth.json` or `.npmrc` into a Docker build
  context that a Dockerfile copies whole). `js.manager.mixed` flags nested package roots
  that use another manager than the root, and a `js.nested.roots` note lists them.
  Running the audit over real agency repositories found each gap and three false
  positives, now fixed: YAML is read only inside command keys (a command quoted in a
  release body is text), lockfile-only refreshes pass, and a stub `composer.json` with
  no packages no longer asks for PHP pins. The engine-strict note is now npm-only.
  11 new fixture cases (48 in all), each seen failing first; 10 mutants killed.

- **`ddev-ops` skill** - DDEV local environments, owned in one place. A 2026-10-05 read of
  36 DDEV-based agency repositories shaped it: `scripts/audit-ddev-config.py` runs 20
  checks, most seen there and each with its reason from DDEV's docs or source (v1.25.4):
  unpinned PHP and database versions, end-of-life PHP and Node.js, per-developer settings
  committed for the team (`performance_mode`, router ports, Xdebug), keys DDEV now
  ignores, a committed `name:` in a git worktree, `upload_dirs` written from the project
  root when DDEV resolves them from the docroot, project commands that shadow DDEV's
  built-ins, CRLF command files, host SSH-agent forwarding into containers, provider
  recipes that can push or whose files stanza fetches nothing (DDEV then empties the
  upload directory), credentials in committed env files (named, never printed), and
  per-developer `.local` files in git. It merges `config.*.y*ml` overrides the way DDEV
  does (lists append) and skips DDEV's own generated recipes. Eight references cover
  configuration, CI parity and env files,
  scripting DDEV (`-j` output, commands that destroy data, several git worktrees),
  database workflows and sanitised pulls (with a database-only recipe asset), Mutagen,
  WSL2 and Docker providers, add-ons, commands, hooks, web-server config and networking,
  Node and dev-server ports, Xdebug and sharing, and a troubleshooting runbook. Three
  independent reviews (coverage against DDEV's docs, a claim-by-claim accuracy check
  against v1.25.4 source, 14 cold-start scenarios) fed the final version. `check-ddev-facts.py` keeps
  the facts the auditor uses (defaults, end-of-life floors, built-in command names)
  current: `--offline` in PR CI, `--live` weekly in `freshness.yml`. The skill runs when
  copied alone and follows the team-plugin port limits (description starts "Use when ",
  no project-hostname placeholders). Generic DDEV material moved out of `craftcms-ops`'
  `ddev.md`, which now holds only Craft-specific facts; `security-ops`,
  `frontend-upgrade-ops` and `docker-ops` link to it. Throwaway projects on DDEV v1.25.4
  (Docker Desktop, WSL2) then confirmed what they could reach, including the emptied
  upload directory, and corrected four claims:
  - a reused `ddev snapshot` name saves nothing yet exits 0, so `fail_on_hook_fail` can't
    catch a fixed-name pre-pull hook;
  - git ignores `.local` files only once DDEV has written its untracked
    `.ddev/.gitignore`. The skill now has teams add `.ddev/config*.local.y*ml` and
    `.ddev/.env*.local` to their own `.gitignore`. The `local-file-committed` check flags
    tracked ones from git's index, judging the staged copy as well as the disk: high
    for credentials, including a local config's `web_environment`;
  - a host SSH-agent forwarding file that also sets `SSH_AUTH_SOCK` breaks `ddev auth ssh`
    on Docker Desktop for Windows;
  - the router publishes Mailpit, XHGui and Traefik-monitor ports besides 80/443.

  Two three-model review rounds (Codex, Gemini, Claude Opus) found the rest; each finding
  was checked against source or a live run before acting, and three were disproved. The
  one serious bug: on a stock Windows setup the auditor ran a `git.exe` committed to the
  repository it audited. It now resolves git from `PATH` outside the project, disables
  the repository's `core.fsmonitor`, drops an inherited `GIT_DIR` or `GIT_INDEX_FILE`,
  and names any check it could not run (stderr and `--json` `meta.skipped`). Credential
  detection now treats `${VAR:-literal}` and single-quoted values as literals, but
  `${A}_${B}` as references. The suite gained 31 checks, each seen failing first, and
  all 21 mutants of the new code were killed.

- **AGENTS.md create / audit / upgrade / survey in `repo-doctor`** - an extension of
  the skill that already owned the entry-doc standard, not a new skill (decision record:
  `docs/plans/AGENTS-MD-2026-10.md`). `references/agents-md-protocol.md` supersedes
  `entry-docs.md`: what an AGENTS.md holds and leaves out, a 150-line target with a
  200-line ceiling, splitting into things that load on demand (never `@` imports), and
  CLAUDE.md shadowing as verified against Claude Code's memory docs (2026-10-05).
  `scripts/repo-scan.py` is a deterministic, read-only deep scan: every fact cites
  `file:line` or a command, it follows CodeDeploy hooks into the scripts they call, never
  opens secret files, never runs repo tooling, and mines git history for landmine
  *questions* (co-change coupling, hot spots, fix and revert clusters, config edits
  followed by rebuilds or migrations). `scripts/agents-md.py` drafts an AGENTS.md from
  those facts through four archetype templates (`scaffold`; `--write` only creates),
  audits one (`audit`; `--diff` prints a `git apply`-able patch that never moves or drops
  the Landmines section), and surveys a GitHub org through GET-only `gh api` calls
  (`survey --org`). `scripts/check-memory-docs.py` is the staleness tripwire for the
  encoded Claude Code facts: offline in PR CI, live in `freshness.yml`. doc-scanner hands
  AGENTS.md generation to the scaffold, and its contradicting generation templates are
  gone.

- **`package-manager-ops` skill** - day-to-day npm, Yarn, pnpm, Bun and Composer for
  server-rendered sites, in eleven one-topic references (each 300 lines or fewer,
  Contents-listed, verified 2026-10-05 against the tools' own docs): detecting the
  manager and resolving two lockfiles without losing resolved versions; `packageManager`,
  Corepack (no longer shipped with Node since 25.0.0) and `devEngines`; frozen installs
  for CI and deploy; Node and PHP pins (`.nvmrc`, `engines`, `config.platform.php`,
  `require.php`) that agree with DDEV; npx, dlx and `composer exec` safety, including
  never routing a native CLI through npm; upgrades and ERESOLVE; scripts, workspaces and
  the now-default blocking of dependency install scripts in npm 12, pnpm, Yarn 4.14+ and
  Bun; registries and auth; caches and CI; Windows, DDEV and Apple Silicon gotchas; and
  exits from Bower, node-sass, Yarn 1, lockfile v1 and end-of-life Node and PHP.
  `scripts/pm-audit.py` is a read-only repo audit (25 finding ids; exit 10 on findings),
  tested against 37 fixture cases that were each seen failing first.
  `scripts/check-pm-facts.py` guards the Node and PHP end-of-life tables pm-audit reads,
  offline in PR CI and live (nodejs.org, php.net, npm, Composer, GitHub) in
  `freshness.yml`. The skill runs copied alone, so it joins the portable skills and
  carries its own byte-identical `run-python.sh`. DDEV's own config stays with
  `ddev-ops`' auditor: pm-audit reads DDEV's PHP and Node only to check that they agree
  with the repo's other pins. `javascript-ops` drops its stale package-manager section for
  a pointer; `supply-chain-defense`, `frontend-upgrade-ops`, `javascript-ops`,
  `docker-ops` and `ddev-ops` link to it.

- **Agent Skills spec gate (`tests/spec.sh`)** - every skill is checked by the spec's
  own reference validator, `skills-ref` (pinned 0.1.1, run through `uv` with its whole
  dependency tree frozen past a 7-day cooldown), in `just check`, `check-fast` and CI.
  The one deliberate deviation is now written policy: Claude Code's 14 documented
  fields (`when_to_use`, `argument-hint`, `effort`, ...) stay top-level, because Claude
  Code reads them nowhere else. Anything else outside the spec's six is rejected, which
  catches typos like `when-to-use` that Claude Code ignores silently. The gate also
  checks that `metadata` values are strings (a spec rule `skills-ref` can't see) and
  lists the skills that can't be uploaded to claude.ai as-is. Skill size stays with
  `tests/skill-size.sh`. A fixture self-test runs first, so a validator that passes
  everything fails the gate.
  The frontmatter docs (`rules/naming-conventions.md`, `docs/SKILL-SUBAGENT-REFERENCE.md`,
  `docs/SKILL-CREATION-PROTOCOL.md`) now state one rule. They had contradicted each other,
  and two of them called `claude plugin validate` authoritative for skills, though it
  never reads SKILL.md.

- **`security-ops` covers PHP 8, Twig and Craft CMS** - fourteen one-topic references
  (each 300 lines or fewer, Contents-listed, cited inline to Craft, Twig, PHP manual and
  OWASP sources): Twig escaping and template injection; Craft CSRF/Formie, access control
  and `allowAnonymous`, config and security-key hardening, uploads, GraphQL, and an
  advisories reference that leads with Craft 3 and 4 being past security end of life;
  PHP input validation, SQL via the query builder versus raw SQL, deserialisation,
  password hashing, and Composer audit (behavioural supply-chain work stays in
  `supply-chain-defense`); DDEV-versus-production drift. `security-scan.sh` gains PHP,
  Twig/Craft-template and Craft-config checks and stops flagging committed
  `.env.example.*` files; `dependency-audit.sh` runs `composer audit --locked`. A
  stack-routing table in SKILL.md maps detection to references.

- **`security-ops` speaks OWASP Top 10:2025** - findings, agent prompts, the
  consolidation step and the report template now tag `Axx:2025` IDs, verified against
  top10.owasp.org/2025. The OWASP references gain an A03 Software Supply Chain Failures
  section (routing behavioural work to `supply-chain-defense` and Composer to
  `php-composer-supply-chain.md`), an A10 Mishandling of Exceptional Conditions section
  (fail-closed handlers, rollback, generic errors, unchecked PHP returns), SSRF folded
  into A01, and a review checklist of `rg` patterns each. `audit-quickref.md` carries a
  2021-to-2025 crosswalk so older reports stay readable. Filenames are unchanged - they
  name ID ranges, which 2025 kept.

- **`web-perf-ops` skill** - frontend page speed and Core Web Vitals, method first:
  field data (CrUX, RUM) decides whether there is a problem, lab data (Lighthouse,
  WebPageTest) explains it, and each fix targets the failing metric's dominant subpart.
  Eleven one-topic references: field vs lab, LCP, INP, CLS, images, fonts,
  JavaScript and third-party tags, CSS, caching/CDN, CI budgets, and a Craft CMS map
  (Blitz, `{% cache %}`, eager loading, transforms, craft-vite, SEOmatic, Formie, the
  queue). `triage-vitals.py` rates a Lighthouse, PSI or CrUX report and routes each
  finding to the reference that holds the fix. It normalises the APIs' three CLS
  encodings and flags the dominant field LCP subpart. `check-web-perf-facts.py` keeps
  the threshold table and its catalog in step offline, and its `--live` mode reads the
  thresholds from web-vitals' own source and watches the tool majors. That check caught
  `@builder.io/partytown`'s deprecation and the fact that `@lhci/cli` still bundles
  Lighthouse 12. `perf-ops` routes Core Web Vitals questions here.

- **`frontend-upgrade-ops` skill** - the two front-end upgrades a Craft CMS/Twig
  site keeps meeting, as one portable unit. Laravel Mix or raw Webpack to Vite via
  craft-vite: a Mix-API translation table, source rewrites, Tailwind v3 kept as-is,
  legacy builds, the DDEV dev server (one port in four places, and the `cors` /
  `allowedHosts` defaults that broke `*.ddev.site` setups in Vite 6.0.9), Twig tags and
  asset URLs. Vue 2 to Vue 3 via `@vue/compat`: warning burn-down, the breaking
  changes that bite on Twig pages (`inline-template`, the mount container), Vuex to
  Pinia, a plugin replacement table, and mounting Vue islands in Twig - including the
  landmine that removing compat removes the template compiler, and client-side
  template injection through in-DOM templates. Leads with a migrate-or-replace table
  (Alpine, vanilla, native HTML) and a bundler-first sequencing rule. Its verifier
  probes npm and Packagist, and watches `@vitejs/plugin-vue2`'s peer range because
  the upgrade order depends on it stopping at Vite 7.

- **`tests/skill-size.sh` gate** - warns when a SKILL.md body passes ~5,000
  estimated tokens (characters / 3.6, frontmatter excluded). After auto-compaction
  Claude Code re-attaches each invoked skill but keeps only its first 5,000 tokens,
  so anything later in a long body silently vanishes mid-session. Warn-only in
  `just check` and `check-fast`; `--strict` fails instead and `--report` lists every
  skill. A built-in self-test must see an oversized fixture and ignore a huge
  frontmatter on every run, and an empty scan exits 2, so the gate cannot pass blind.

- **`deploy-gating` rule** - a child session never deploys. Background agents, chips,
  workflow/fleet workers, headless and scheduled runs, and CI-autofix or review-triage
  loops may build, test and commit, but stop at the deploy boundary and report the
  exact command and its effect. The deploy list is explicit about the case agents
  miss: **merging or pushing to a branch that deploys automatically** (deploy-on-merge
  CI, CodeDeploy `appspec.yml`, git-integrated hosting) *is* a deploy even though no
  deploy command is typed. Only a live instruction in the user's own session
  authorises one; an instruction written into a chip or lane brief does not.

- **`adr-touching.py` batched queries** - several positionals in one call:
  the ADR set is parsed once and every query is matched against it, so a
  caller with N paths pays one spawn instead of N. `--json` gains a
  `queries` list with a per-query `{query, governing, rc}` verdict; `data`
  is the deduped union so `.data[].number` keeps working, and a single-query
  call's envelope and text rows are byte-identical to before. Exit stays
  `10`/`0`, now any-governed across the batch; a blank query anywhere is
  usage (`2`) for the whole call rather than a silent skip. Motivated by
  fleetflow's plan lint spending 33s of a 40s run spawning it 225 times.

- **`push-gate` regex-layer allowlist (`.pushgate-allow`)** - the regex secret
  layer gains the repo-local allowlist the gitleaks layer always had via
  `.gitleaksignore`. A committed repo-root file, one `<path>:<line-regex>`
  entry per line with a required reason comment above each; entries anchor on
  content, never line numbers (they drift), and suppress hits only in their
  exact file - everything not allowlisted still refuses, and there is still no
  inline bypass. Refusals now print a ready-made anchored entry to copy; an
  entry whose file or matching line no longer exists at the branch tip warns
  as stale. Born from a real push where nine verified test fixtures and a
  deliberately unsigned JWT forced a manual override of hard rule 2 - exactly
  what the rule exists to avoid normalising. The scanner keeps per-line file
  attribution now, and the self-test grows eight allowlist assertions.

- **`a11y-ops` server-rendered templates reference** - WCAG 2.2 for Craft CMS
  and Twig sites, where no single file owns the page. Covers heading levels
  passed into partials, landmarks owned by the layout, alt text when the asset
  carries it but the placement decides it (`getImg()` drops an empty `alt`),
  what Formie 3 and the CKEditor plugin actually render (read from source,
  including Formie's server-rendered errors arriving as a CSS class only), and
  `lang`/`hreflang` on multi-site. Testing runs axe through Playwright or
  Cypress and pa11y-ci against a DDEV URL, keeping `best-practice` in the axe
  tags because `heading-order` and the landmark rules live there. The skill
  description is trimmed to a 500-character "Use when" form, now pinned by the
  skill's own suite.

- **Contents-list gate (`tests/reference-contents.sh`)** - warns when a reference
  over 100 lines has no `## Contents` list in its first 15 lines, or has a list that
  misses a `##` heading, as the size rule requires. It is warn-only (`--strict` fails,
  `--report` lists files) and runs in `just check` and `check-fast`, not the landing
  chain. A fixture self-test runs first. Today it flags 351 of 427 long references
  in 83 skills: 280 with no contents heading at all, 48 with another heading such as
  "Table of Contents", 2 with the list too low, and 21 with a stale list. The parser
  is security-ops' own, moved into `skills/security-ops/tests/reference-contents.awk`
  and shared so the two checks can't disagree. It now reads CRLF, ignores link markup
  in numbered lists and checks every file in one process. The portable skills
  (a11y-ops, supply-chain-defense, security-ops, prompt-injection-defense,
  craftcms-ops, web-perf-ops, frontend-upgrade-ops) are clean; the rest get their
  lists when next touched.

- **Nested AGENTS.md, ARCHITECTURE.md and per-tool loading in `repo-doctor`** - the
  AGENTS.md tools now cover a large repo's whole set of entry docs
  (`docs/plans/NESTED-ENTRY-DOCS-2026-10.md`). `repo-scan.py` adds three sections:
  - `nesting`: which folders have a contract of their own. Contract signals, never size;
    one doc for a farm; never a parent for its child's contract.
  - `gates`: dependency-cruiser, import-linter, tach, eslint boundaries, Nx, ArchUnit,
    deptrac, Go `internal/` and check scripts, each with its scope and whether `check`
    runs it.
  - `architecture`: whether a codemap is warranted, the layout fingerprint, and the entry
    points.

  `agents-md.py` adds:
  - `scaffold --dir` (a nested draft that holds only deltas, with the commands in their
    root-runnable workspace form)
  - `scaffold --architecture` (matklad's shape: entry points and codemap named, never
    linked, then a layout fingerprint)
  - `explain <folder>`: what each of nine tool profiles loads there, in order, with
    reasons and sizes. The profiles are source-cited facts in
    `assets/agents-md/tool-profiles.json`, checked by `check-tool-profiles.py --live`.

  The audit now:
  - checks every nested doc against its own folder: budget, root pointer, scope line,
    commands against its own manifest, staleness in its own commits
  - routes each landmine candidate to the doc that owns its files
  - checks ARCHITECTURE.md for stale names (with the rename git history shows) and
    layout drift
  - reports load budgets per tool
  - flags prose invariants no gate covers, and dead paths with their renames
  - patches a generated entry doc at its source
  - replaces a CLAUDE.md that copies AGENTS.md with the import and the lines that differ
  - explains any finding (`--explain <id>`)
  - honours `docs/agents/ruled-out.md`, one line per "not a landmine" decision. A line
    stays honoured only while the evidence stays at or below its `@count`, and an
    agent's `(proposed)` line never counts.

  `scaffold --json` splits owner questions into guided (a recommended answer with its
  source) and assisted, for the interview in `references/owner-interview.md`. The scorer
  credits detected gates (half when nothing runs them) and warns on recommended nesting
  that is absent. The survey reports nested coverage, `flat-monorepo`, and the share at
  the bar plus the five weakest repos.

### Fixed

- **The opt-in worktree hooks no longer break Claude Desktop.** Desktop runs
  WorktreeCreate and WorktreeRemove itself: on Windows through `cmd.exe /d /s /c`, with
  its own environment instead of the settings `env` block. Wired the documented way
  (`bash ~/.claude/hooks/...`), the hook exited 127 and Desktop aborted every worktree
  session and chip on the machine.
  - `hooks/README.md` wires the pair by absolute path, with per-OS examples, and says
    why `~` and `$HOME` can't be used there.
  - `worktree-create.sh` reads `WORKTREE_ROOT` from the user `settings.json` when the
    variable is missing, so Desktop's worktrees stop landing in `<repo>/.claude/worktrees/`.
  - A Desktop session in a folder that is not a git repo gets an empty workspace at
    `$WORKTREE_ROOT/_no-repo/<folder>/<name>`. Desktop aborts on a failed hook and
    refuses the folder itself. The CLI still gets a failure there, so its background
    sessions keep their documented in-place fallback. Desktop's calls are the ones with
    `"transcript_path": ""`. `worktree-remove.sh` rmdirs the workspace while it is empty.
  - `tests/hooks.sh` pins each case, seen failing on the old hooks. The claude-code-ops
    hooks reference gains the Desktop note and names WorktreeCreate's input field
    `name`, not `worktree_id`.

- **`worktree-create.sh` survives two calls for the same name at once.** Desktop retries
  a start within the same second when the source folder fails its trust check, and two
  CLI sessions can ask for one `--worktree` name. Both runs raced to `git worktree add`
  the same branch, and the loser's exit 1 failed that start. A per-name lock in the git
  common dir now makes the second call wait and reopen the first call's worktree; a lock
  older than 2 minutes is broken, and after 30 s the hook continues unlocked. The hooks
  README says the untrusted folder itself still needs trusting. `tests/hooks.sh` runs
  three concurrent calls, which failed on the unpatched hook every time.

- **repo-scan keeps the leading dot on appspec hooks and build outputs** - `repo-scan.py`
  normalised two paths with `str.lstrip("./")`, which strips every leading `.` and `/`
  rather than a `./` prefix. A CodeDeploy hook at `.deploy/hook.sh` was looked up as
  `deploy/hook.sh`, so its `script_exists` read false and its commands were never
  followed, and a Vite `outDir: './.output/public'` became `output/public`, so the
  tracked `.output/` lost the config that declares it. Both paths now go through
  `posixpath.normpath`, which drops `./` and keeps the dot. Three assertions in
  `repo-doctor/tests/repo-scan.sh`: the two dotfile cases, seen failing on the old code,
  and a `./`-prefixed hook, seen failing against a fix that dropped the `./` handling.

- **Test gates no longer pass when a process-substitution producer dies** - a
  `while read ...; done < <(producer)` loop never sees the producer's exit status, so a
  producer that crashed part-way just ended the loop early and the suite passed on
  whatever rows had arrived: one suite reported "164 passed, 0 failed" with 52 of its 100
  cases never run. Every such loop in the repo gates and skill suites outside
  package-manager-ops was classified. Three hid a real failure and now capture the
  producer, check its exit status, then loop: frontend-upgrade-ops' Python shape check (a
  crash dropped every later row), security-ops' repo-wide citation scan (`rg ...
  2>/dev/null` also hid the error, so a failed scan read as "every citation resolves")
  and `tests/check-exec-bits.sh`'s `git ls-files` (its zero-candidate check caught only a
  git that printed nothing). The clean tallies are unchanged. A new gate,
  `tests/procsub-guard.sh` (in `just check` and CI), keeps them honest. For each guarded
  site it shims the real tool on PATH to keep half its output and exit 70, and the
  owning suite must then fail with that guard's own message. Against the unguarded
  suites it failed 3/3, with the suites still green: 28 of 40 rows, a dead citation
  scan read as "every citation resolves", and 137 of 184 scripts checked. The 18 loops
  that stay carry a one-line `# procsub ok:` reason, such as a `find` over a directory
  checked to exist or a `grep` with no failure exit to lose; the fixed sites are tagged
  `# procsub guard:`.

- **`sessions.sh main` names the coordinator from inside a lane** - run from a lane at
  `.claude/worktrees/<x>`, it answered with the session sitting in that lane, usually the
  caller itself, instead of the one in the main checkout (2026-10-06). It took "the repo
  root" from `git rev-parse --show-toplevel`, which in a linked worktree is the worktree,
  and read the `.claude/fleet/main` pin from there too. `fleet main` and `fleet sweep`
  hid it by changing to the main checkout first; a lane resolving MAIN directly, the
  use `sessions.sh` is deployed beside `signal.sh` for, did not. A new
  `main_checkout_root` resolves the main checkout from any tree. The obvious one-liners
  fail in two layouts: in a submodule, `git worktree list`'s first entry and the common
  dir's parent both point into the superproject's `.git/modules`, and a bare repo's
  parent is just the folder it sits in, where an unrelated session may be working. A
  submodule now reads the main checkout from `core.worktree`, and a bare repo has no
  MAIN (exit 3). Four fixture assertions in `fleet-ops/tests/run.sh`, each seen failing
  on the old code: a real nested `git worktree add`, the pin read from it, a submodule's
  worktree, and a bare repo's.

- **Skill scanners and verifiers no longer read a dead producer as clean** - a loop fed
  by `< <(producer)` never sees the producer's exit status, so a find, grep or jq that
  died part-way just ended the loop, and the script reported what arrived. Every such
  site under `skills/*/scripts/` (fleet-ops aside, in its own lane) now captures the
  producer, checks its status, then loops, or carries a `# procsub ok:` line saying why
  a failure cannot change its result. Fail-closed fixes: `integrity-audit.sh` read
  project MCP configs through `find` (Windows `find.exe` ahead of GNU find answered
  "Clean"), workflows through `grep -rl`, and settings through a `jq` whose parse errors
  were discarded, so an unparseable `settings.json`, or no jq at all, hid its hooks.
  `scan-extensions.sh` closed "inventory done" over a plugin list jq could not read and,
  without jq, skipped every extension as nameless. Both now report the surface as `NOT
  scanned`/`NOT read`, list it in `meta.unscanned`, and exit 5 where they would have
  exited 0; a finding's exit 10 still wins. `scan-extensions --json` also stopped
  printing recently-changed skill rows ahead of its JSON. `check-action-refs.sh` exits 5
  on a workflow grep cannot read and greps with `-a`: one NUL byte made GNU grep 3.5+
  print nothing, so a malformed `uses:` passed. `verify-commands.sh` (ffmpeg-ops) and
  `check-ytdlp-version.sh` exit 1 when their SKILL.md link scan cannot run, and git-ops
  `land-all.sh` exits 2, not "nothing landable", when it cannot list branches. 25 new
  assertions across five suites, mostly PATH shims that break one producer; each one
  guarding a fix was seen failing against the unfixed script, and four pin baselines
  (clean input still 0, a finding still 10).

- **fleet-ops no longer reads a dead producer as "safe to proceed"** - the same
  `< <(producer)` blind spot, in the land machinery. `live_many`, the liveness read the
  land gate and prune's pre-delete check re-do every time, walked the session stores and
  transcript roots through `find` and read a failed walk as "session idle", the one
  direction that lets the gate through. A walk that fails now reads every asked-for
  session live, the cautious answer for every caller, and prints `liveness walk
  incomplete (find exit N: <error>)`, so a run of all-live readings is diagnosable with
  `sessions.sh live <id>`. A file that vanished mid-walk (a wrapper rewrite) is a race,
  not a gap, and changes nothing. `fleet prune` read a failed `rev-parse --git-path` as
  "no rebase or bisect in progress"; the detached tree now reads REVIEW, "could not read
  its git state". `fleet sweep` read a lane it could not diff as non-competing, so it
  could say LAND beside a lane holding edits to the same files; it now reads INSPECT.
  The claim lookups the gate ignores failures of (`branch_worktrees`, the transcript
  probes) carry a `# procsub gap:` line; making the gate refuse on them is its own lane.
  Every other site is tagged `# procsub ok:` with its reason. Seven new assertions in
  `fleet-ops/tests/` (PATH shims that fail one `find` or `git` call): the five guarding
  a fix were seen failing first, and two pin that a race and a healthy git change nothing.

- **A lane's pigeon report reaches the coordinator** - a repo's worktrees share its
  pigeon identity (the git root commit), so a lane that sent `READY` to the coordinator
  in the main checkout was shown its own message by its `check-mail` hook, which then
  deleted the shared `/tmp` signal: the coordinator's hook never fired, although the
  rows stayed unread. Delivery is now per session. The signal is a timestamp nothing
  deletes, and each session keeps its own seen marker beside it, so one session looking
  hides nothing from another. Messages record their sender's `CLAUDE_CODE_SESSION_ID`
  (`from_session`), and the hook, `read`, `count`, `unread` and `status` skip the
  caller's own mail. `read` marks only the messages it showed and no longer deletes the
  signal. Inside a worktree the hook's footer warns that a bare `pigeon read` takes the
  coordinator's mail too. A name shared by two projects now warns, lists both hashes,
  and resolves to the sender's own project when it is one of them, instead of silently
  picking the most recently registered. 12 new cases in `pigeon/tests/run.sh`, each
  seen failing against the old scripts or a mutant of the new hook.

- **`fleet owner` and the land gate see a session that moved into a lane** - a Desktop
  session `EnterWorktree`'d into a lane, committed there and stayed live, yet `fleet
  owner` and `sessions.sh at --fresh` called the lane unowned, and a second session ported
  its work as an orphan while `fleet sweep` kept the same tree as a live session's. Three
  causes. Since about 2026-09-24 Desktop writes each `writtenBranches` entry as
  `<worktreePath>\0<branch>`, and `sessions.sh` read the pair as one branch name, so the
  name join matched no session on the new format; the pair is now split, the branch
  feeding the index and the path a new `written` claim on that worktree, which holds
  while the session is idle. A Desktop resume files the transcript back under the launch
  dir, so only the cwd its records carry still names the lane, and the index keeps that
  only for a session live when it was built; `at --fresh` now reads every live
  transcript's last recorded cwd, wherever it is filed (a Git Bash `/x/...` cwd folds to
  `x:/...`). And `owner` joined on the branch name alone: it is now the winning row of a
  new `sessions.sh claimants`, which joins by name and by the worktree the branch is
  checked out in, the claims prune and sweep already used. The land gate reads
  `claimants --fresh` once instead of three separate joins, and `at` resolves a relative
  path, which before matched nothing. A fixture block in `fleet-ops/tests/run.sh`
  reproduces the incident; each of its 11 ownership and refusal assertions fails on the
  old code. Expect more refusals than in the two weeks before: a lane is again refused
  while any session that wrote its branch is live, as the gate always intended.

- **The pre-commit hidden-Unicode gate scanned the working tree, not the commit.**
  `hooks/pre-commit-unicode-scan.sh` took names from `git diff --cached` but passed
  the files on disk to the scanner and skipped names missing there. A file staged
  with a bidi override or tag-block payload, then rewritten clean or deleted on disk,
  was committed poisoned. Its name list also missed two cases: non-ASCII filenames,
  which git C-quotes without `-z`, and renamed files, which are status `R` and fell
  outside its `A`/`M` filter. It now copies each staged blob out of the index
  (`git cat-file blob :0:<name>`, names from `-z --no-renames --diff-filter=ACMRT`)
  and scans them in one scanner run. It also blocks a staged instruction file it
  could not scan (an unreadable blob, a file in the scanner's `meta.unscanned`, a
  crashed scanner) instead of calling exit 5 a "benign-severity" advisory and
  allowing it. `PROMPT_INJECTION_ALLOW=1` still overrides once. The SessionStart
  hook now reads the `--json` envelope. A file it could not scan gets a plain "NOT
  scanned" advisory naming the file and the reason, instead of a findings header
  over an empty body.

- **package-manager-ops docs and routing review** - a second facts pass, each claim
  re-checked against its primary source, plus SKILL.md design fixes. Offline installs:
  `npm ci --offline` is offline, `--prefer-offline` still fetches cache misses.
  Committing `.yarn/cache` is Yarn's offline mirror; zero-installs also needs PnP and a
  committed `.pnp.cjs`. A build that differs with and without a cache can be pnpm's
  `sideEffectsCache` replaying a postinstall, not only an unfrozen install. Composer's
  dump-autoload spells the flags `--optimize` and `--apcu`, not the install-side names.
  A stale `content-hash` only warns on `composer install`; a missing or unsatisfied
  required package fails with exit 4, and `composer validate` exits 2 on a stale lock
  by default, so run it before a deploy install. ERESOLVE's *while resolving* line names
  the package npm was placing (often your project or a workspace), not the one with the
  peer range. Also: pnpm links by hard link or copy-on-write clone, Yarn's global folder
  differs on Windows and under `XDG_DATA_HOME`, and a fresh job per run holds only on
  GitHub-hosted runners. In SKILL.md, the two-lockfile rule is scoped to one JS lockfile
  per package root (a `composer.lock` beside it is normal), Bun's built-in trusted list
  is named, a missing native binary is checked against platform and optional packages
  before install-script policy, and ERESOLVE, EINTEGRITY, merge conflicts and "works on
  my machine" each route to their own section. New rows cover switching managers,
  offline CI, Composer autoload, duplicate versions (a new dedupe section in
  `upgrades.md`) and one-workspace installs. The description gains those triggers and
  names what the skill is not for. The facts-maintenance procedure moved to
  `version-pinning.md`, and a note gives the `${CLAUDE_SKILL_DIR}` form of the script
  paths.

- **pm-audit and check-pm-facts, from a cross-model code review** - every claim was first
  reproduced in a throwaway repo, and each fix is now pinned by a test seen failing first,
  then killed by a mutant. pm-audit: credentials in a quoted command or package URL
  (`--registry=https://user:token@host`) are masked at the one place findings are recorded,
  and a test greps all output of every fake-secret fixture. npx counts a bin a declared
  package provides (`tsc`, `mix`, `playwright`, `commitlint`) as local, read from the
  lockfile, `node_modules/` or a small alias table. `--no`/`--no-install` never fire, and
  every `-p` is checked. A declared package at a dist-tag, or at a range its installed
  version misses, is reported. CI commands are read as the shell gets them: quoted and
  folded YAML, backslash continuations (Dockerfile `RUN` too) and Jenkinsfile `sh` strings.
  An install counts only as the command word (`echo "npm install"` is text). Options before
  the subcommand, `--prefix`/`--dir`/`--cwd`/`--working-dir`, workspace members sharing the
  root lockfile and Yarn's `enableImmutableInstalls: false` are honoured. `require.php` is
  read in Composer's dialect (`>8.2` admits 8.2.1, `!=` excludes one version). A BOM'd
  manifest parses, UTF-16 scripts are read, and output survives a cp1252 pipe. A manifest
  or facts file that is JSON but not an object is a finding or exit 4, not a traceback.
  `auth.json` asks git (tracked means committed), else matches `.gitignore` as git does.
  `registry.credentials.image` needs a later `docker build` in the same job whose context
  holds the file; it skips `COPY --from` and matches `.dockerignore` as Docker does. An
  empty `_authToken=""` is not a token. DDEV's own end-of-life pin is left to `ddev-ops`.
  check-pm-facts: a php.net 404 is drift, an upstream date-format change is drift instead of
  a traceback, the catalogue is type-checked (exit 4), dates must strictly increase,
  `--timeout` must be positive, and stdout is encoding-safe.

- **A land's untested merge read as landed, whether the land was live or dead** -
  `fleet land` merges first and gates second, so for the whole gate (20-45 minutes on
  this repo) `main`'s tip is a `merge: <lane>` commit that a red gate hard-resets. On
  2026-10-06 two peer sessions read such a tip as landed: one branched from it, and one
  rebased onto it and started a second gate beside the first. Only the daemon wrote
  `.claude/fleet/landing`, and `fleet status` said nothing about `main`. A land that died
  mid-gate (kill -9, a crash, Ctrl-C, an agent's Bash tool timeout) was worse: the next
  land took the "already up to date" path and marked its untested merge `LANDED`. Now
  every land (`fleet land`, each lane of `land --all`, the daemon) holds the marker until
  its verdict, recording the base tip. It is created exclusively, so a second concurrent
  land refuses and names the holder. `fleet status` leads with
  `main <sha> is PROVISIONAL - gate for <lane> running since HH:MM (pid N); red resets to <base>`.
  The new `fleet landing` exits 10 until `main` is settled. `fleet sweep` turns every action into
  "wait", lists only WAIT as the next step, and refuses `--apply`. The lane brief and
  `signal.sh`'s handoff tell lanes to check before they branch or rebase. A marker whose
  process is gone is examined before any land. An untested merge turns the lane
  `CONFLICT` with an `UNTESTED MERGE` warning, a rebase left half-done in another lane's
  worktree flags that lane, and a main checkout left mid-merge refuses with the abort
  command. A reused PID cannot pass a dead land off as live, and every marker delete
  retries a briefly-held file. Supersedes the unlanded `lane/stale-landing`. Of the 64
  checks in the new blocks, 44 fail on the old code, and 12 fail with only the
  dead-land half in place.

- **pm-audit wording matched to the sources** - `npx.unpinned` said a bare name runs "the
  newest published version" and that `npx eslint@latest` runs the "newest in range
  'latest'". Both run what a dist-tag names (npm-pick-manifest, pnpm, `yarn add` and bunx
  all resolve a bare name through `latest`), so the message now says that, and a range
  reads "lets the registry pick any version in range". The `js.yarn.classic` note no
  longer says Yarn 1 takes security fixes only: its recent releases were hotfixes. The fix
  for an unparseable `composer.lock` suggested `composer update --lock`, which reads the
  old lock and rethrows the parse error (Composer 2.10.3 `Installer::doUpdate`); it now
  points to git or a full `composer update`. `install-semantics.md` says `update --lock`
  also runs the install step unless `--no-install`, and `legacy-exits.md` gives the Yarn 1
  hotfix picture. `diagnostics.md` gains the missing `registry.pnpm.placeholder-ignored`
  row, and the suite now fails when a documented finding id has no diagnostics row. New
  fixture `php-lockfile-invalid`; the three new assertions were each seen failing first.
  The facts store also watches the Yarn README's "occasional hotfix" line.

- **Freshness job no longer passes when a verifier crashes** - every step in
  `.github/workflows/freshness.yml` mapped only exit 10 (fail) and 7 (warn), then ended in
  a bare `exit 0`. Any other code passed green with no annotation: an uncaught exception
  (1), a usage slip (2), facts missing or unparseable (3/4), a missing tool (5, 127). A
  real route was package-manager-ops' `check-pm-facts.py`: an upstream Node date gaining a
  time part (`2027-04-20T00:00:00Z`) raises an uncaught ValueError, and the weekly job
  would report green while checking nothing. All 19 steps now hand their verifier to one
  helper, `.github/scripts/freshness-step.sh`, which keeps each step's drift and warning
  messages and fails any other code as `<skill> verifier crashed or was misused (exit N)`,
  naming its protocol class. The ffmpeg and yt-dlp installs now warn when they fail; the
  verifier's exit 7 still keeps a mirror blip advisory. `tests/check-resources.sh` pins the
  mapping for 0, 7, 10, 1-6 and a missing command, and fails a PR whose freshness step
  reads `$?` itself or runs a `--live` verifier outside the helper. Its 10 new checks
  fail against the old workflow and against a helper with the old catch-all restored.
  SKILL-RESOURCE-PROTOCOL.md section 7 states the rule.

- **package-manager-ops facts review** - two model reviewers read eight references, and
  every disputed claim was checked against primary sources (npm/cli 12.2.0, Composer
  2.10.3, pnpm.io, yarnpkg.com, bun.com). 30 corrections, the ones that change advice
  first. Plain `yarn up <pkg>` ignores the manifest range and can cross majors; the
  in-range form is `yarn up -R`. `pnpm update` moves package.json ranges too, unless
  `--no-save`. npm's `${VAR?}` makes a missing variable an empty string, not an error.
  Since pnpm 11.5.3 (backported to 10.34.2), a committed
  `//host/:_authToken=${NPM_TOKEN}` is ignored, so pnpm auth silently fails. The
  Composer 1 to 2 steps add `composer update --lock --no-install`, because `install`
  never rewrites a lock. Packagist ended Composer 1 metadata on 2025-09-01.
  `engine-strict` in `.npmrc` is npm-only; pnpm 11 wants `engineStrict` in
  `pnpm-workspace.yaml`. npm rewrites an existing `yarn.lock` on every save. Other
  entries cover npx resolving the `latest` dist-tag, `--no` accepting the npx cache,
  `bunx --no-install`, extensions under `config.platform`, `plugin-optional`, the pnpm
  12 workspace-settings rule and Yarn 4 lockfile contents. New pm-audit check
  `registry.pnpm.placeholder-ignored` (warn) reports those `.npmrc` lines in pnpm repos
  and leaves npm repos alone. Two new fixture cases (a pnpm positive with pinned lines,
  an npm control), each seen failing first; four mutants killed. The facts store watches
  pnpm's `.npmrc` docs and Packagist's Composer 1 notice.

- **`fleet sweep` from its first real run** - acting on the report exposed five gaps.
  (1) Sessions in other Desktop instances: `sessions.sh` reads every instance's store
  (the primary and each `--user-data-dir` profile), but `archive_session` and
  `send_message` reach only the caller's own instance. A coordinator in one profile
  saw 5 of 9 `ARCHIVE-DIRECT` calls fail "Session ... not found". Every session row
  now opens with `[instance]` (read off the store path at run time, never written
  down). A session that lives elsewhere gets "do it from the <instance> Desktop window",
  never a tool call, and the next-steps line counts those rows. The new
  `sessions.sh where <id>` names a session's store. (2) Held lanes were offered `LAND`.
  A private hold list (`~/.claude/held-lanes.txt`, `<glob> <reason>` per line) makes
  them `ON-HOLD`, with the reason, in place of `LAND`, `REBASE`, `UNLANDED` and
  `STALE`. It is a separate list, not a never-push annotation: a held lane still
  competes for files, and its review copy on a remote is expected, where never-push
  would call it `LEAKED`. (3) The branch phase judged `HELD` on the 15-minute cached
  index, so a session archived since still held its branch while the hygiene phase,
  reading fresh, already treated it as gone. Its open namers now join the same fresh
  read. (4) `fleet prune --remove` on Windows reported `FAILED` when git had emptied and
  unregistered the tree but a process still held the empty directory. Prune now
  reports it removed, plus an empty leftover that `fleet sweep --apply` clears. (5) The
  sweep asked `fleet landing` once, at the start, so a land that began mid-run left a
  report of live actions on a tip about to move. It now asks again just before it
  prints, and the report turns to `wait`. 12 new checks in
  `fleet-ops/tests/sweep.sh`: 8 fail on the old code, 2 fail with the second ask
  removed, and the 2 controls each fail against a mutant.

- **pm-audit matched to what the tools do, from a finding-by-finding check of a sweep** -
  real repositories showed four places where `package-manager-ops`' audit misled. (1)
  `php.lockfile.stale` follows Composer's own lock check: a requirement met by a locked
  package's `replace` or `provide` (a renamed plugin, `symfony/symfony` replacing a
  component, a client providing `psr/http-client-implementation`) is satisfied, and a
  root `require` locked only in `packages-dev` is now reported, as Composer refuses it.
  (2) CI that builds in a subfolder: a literal `working-directory:` (step, or job
  `defaults.run`), `${{ env.X }}` from the workflow or job `env:`, and `cd` inside a
  command block place each install in its package root. Findings name that root, the
  root's `js.lockfile.missing` becomes a note when CI installs only nested roots that have
  a lockfile, and the new `deploy.install.unlocked` reports CI installing in a folder with
  a manifest but no lockfile. (3) `js.lockfile.conflict` names the lockfile CI installs
  from and the unused one. (4) `php.eol` and `js.node.eol` say what the repo pins and ask
  to confirm the server's version; literal `node-version` (actions/setup-node) and
  `php-version` (shivammathur/setup-php) in workflows now feed the pin agreement and
  end-of-life checks. Also new: `deploy.global.unpinned`, an unpinned `npm install -g` in
  CI or a Dockerfile, which fetches the newest version on every run; and
  `deploy.npm.yarn-flag`, an error for a Yarn flag (`--frozen-lockfile`, `--immutable`)
  on `npm ci` or `npm install`. npm's own source: v11.1.0 drops it silently, v11.2.0
  warns "Unknown cli config", and npm 12 refuses the command (EUNKNOWNCONFIG), so the
  build fails. `npm install --frozen-lockfile` moved there from `deploy.install.unfrozen`.
  `references/diagnostics.md` gains "Auditing many repos": read-only sparse partial
  clones, Windows notes, auditing the branch that deploys, and the shapes to verify by
  hand. 17 new fixture cases; every new check failed against the old code, and each of
  35 mutants was killed.

- **pm-audit judged deploys per file, not per job** - a read-only run over 88 real agency
  repositories found three accuracy problems in `package-manager-ops`' audit. (1)
  `deploy.composer.dev` flagged the lint job of a common GitHub Actions template
  (front-end build, backend lint, tag, deploy) in 27 repositories, all false: the deploy
  job ships with `--no-dev`. GitHub Actions workflows are now split into jobs (any
  indent width) and only a job that ships is asked for `--no-dev`; an `aws s3 cp` upload
  now counts as shipping. GitLab CI and Bitbucket Pipelines stay whole-file, because
  their later jobs receive every earlier artifact by default. `deploy.install.unfrozen`
  stays in every job: a front-end job whose build is deployed ships its install. (2)
  `npm install --frozen-lockfile` gets its own message. The flag is Yarn's: npm up to 11.1
  ignores it, 11.2 and later warn and install unfrozen, and npm 12 refuses the command.
  (3) `php.require.missing` is a note, not a warning, in a project that sets
  `config.platform.php`. Per Composer 2.10.3, install checks `require.php` against the
  pretended PHP, and `platform_check.php` already enforces the packages' PHP floor. A
  library still gets the warning. Six new fixture cases and an optional `_lines` pin
  that asserts which line fires; each case was seen failing first, and 8 mutants were
  killed.

- **`fleet stop` SIGKILLed the daemon mid-gate** - its fixed "5s grace, then
  SIGKILL" did not know a land was running, and the daemon defers SIGTERM until
  the land finishes. With any `test_cmd` slower than 5s, the merge stayed on the
  base branch untested and the lane stayed `READY`. The next pass then hit the
  "already up to date" path and marked it `LANDED`, blessing a merge no gate had
  passed. The daemon now records the lane it is landing in
  `.claude/fleet/landing`, and `fleet stop` waits out that land, printing
  progress. Its 5s SIGKILL backstop runs only while the daemon is idle, and a
  marker stranded by a dead daemon cannot disarm it.

- **Six security-skill checks reported clean when they had not run** (found by an
  automated code review). Each fix has a test that failed on the old code first. Rule
  now written into both skills: a check that could not run exits 5 or 7 and names what
  it skipped, never 0.
  - `preinstall-check.sh` mangled scoped npm names: `@scope/pkg` queried the registry
    with an empty name, and `@scope/pkg@1.2.3` checked `latest` instead of 1.2.3.
  - Without `jq`, `preinstall-check.sh` dropped every registry answer and exited 0 in
    all five ecosystems, so a package published that day passed. It now exits 5. Any
    package whose age stays unknown exits 7, and `--json` no longer drops that record.
  - `config-drift-check.py --staged` took names from the index but read the working
    tree, so a poisoned config could be committed while a clean copy on disk was
    scanned. It now reads the staged blob. Unreadable configs exit 5.
  - `scan-hidden-unicode.py` skipped non-UTF-8 and unreadable files and could exit 0
    having scanned nothing. Non-UTF-8 is now a `high` finding (`non-utf8-encoding`),
    and UTF-16/32 files are decoded and scanned too. Missing paths and empty directory
    walks exit 3, unreadable files 5, and `--quiet` stays silent only when clean.
  - `phone-home-monitor.ps1` suppressed collection errors, so a TCP-table or Sysmon
    read that failed looked like a quiet machine. Windows also reports an unreadable
    log queried by `-FilterHashtable` as "no events". Failed reads now exit 7, refused
    ones 5, and `-Watch` logs each poll it could not collect. Live modes are gated on
    `[Environment]::OSVersion.Platform`.
  - `postinstall-audit.py --live` could never reach its documented exit 7, because
    `--live` only checks flagged packages. Findings keep exit 10, and a registry outage
    now shows as `meta.live: "unavailable"` with a stderr line.

- **The pre-commit hidden-Unicode gate allowed every commit when installed as
  documented.** `hooks/pre-commit-unicode-scan.sh` looked for its scanner beside
  `dirname "${BASH_SOURCE[0]}"`. Git runs the documented
  `ln -sf ../../hooks/pre-commit-unicode-scan.sh .git/hooks/pre-commit` as
  `.git/hooks/pre-commit`, so the hook searched `.git/skills/`. Without a `~/.claude`
  install to fall back on, it exited 0 silently, critical bidi overrides included.
  Git Bash's `ln -s` makes a copy, with the same result. Both unicode hooks now
  resolve their real path first: `readlink -f`, or a bounded manual walk where `-f`
  is missing (macOS before 12.3). A copied pre-commit hook falls back to the repo
  it commits to, only when that repo also ships the hook, so a planted `skills/`
  folder never runs. If the gate still finds no scanner, it warns "NOT scanned" on
  every commit and allows it. The auto-wired SessionStart hook stays silent in that
  case. The install docs add a one-line wrapper for Git Bash, where a copy would
  keep stale hook code.

- **Vite 8 chunking advice named a removed option.** Vite 8 (2026-03-12) bundles with
  Rolldown: `build.rollupOptions` is now `build.rolldownOptions`, the object form of
  `output.manualChunks` is no longer supported, and its function form is deprecated in
  favour of `output.codeSplitting.groups`. web-perf-ops, astro-ops (Astro 7 ships
  Vite 8) and perf-ops all recommended the object form. They now give the key for each
  Vite major, with sources dated 2026-10-05. javascript-ops' library example and
  bundler table, and frontend-upgrade-ops' `.extract()` row, follow suit. The
  web-perf-ops facts catalog now tracks `vite` (major 8), so the weekly `--live` check
  flags Vite 9 before its config keys go stale too.

- **"Task tool" is now "Agent tool"** in explain, review, testgen, spawn and
  tool-discovery (Claude Code renamed it in 2.1.63; `Task(...)` still aliases). spawn
  no longer promises a new agent is available at once in every case: the first agent in
  a new `agents/` directory needs a session restart.

- **`fleet prune` kept the worktrees of archived sessions as "live session"** - archiving
  a Desktop session stops it, and the stop appends records to its transcript ~2s before
  Desktop rewrites the wrapper with `isArchived: true`. `sessions.sh` read that write as
  activity, so for ten minutes after every archive (longer through the 15-minute index
  cache) prune kept the session's trees and the land gate refused its lane. After ten
  sessions were archived, all 17 of their merged, clean worktrees stayed KEEP and had to
  be removed by hand. Now an archived session is live only if its transcript was written
  after the archive (the wrapper's mtime, plus 60s), so a terminal `claude --resume`
  still counts. `fleet prune` re-reads every claimant fresh (new `sessions.sh state`)
  rather than trusting a cache built before the archive. An `isArchived` that is missing
  or not a boolean reads `?`, is treated as live/open (never archived), and the reason
  says so. Archived + dirty or unmerged stays REVIEW, naming the owner as archived.
  Two kinds of leftover become removable on exact evidence. One is a lane the session
  `EnterWorktree`'d into, proven by the cwd its transcript last recorded (the lossy
  directory key alone still proves nothing). The other is a detached tree archiving
  left behind: SAFE only when clean, with HEAD in base, no rebase/bisect in progress,
  and an archived owner placed there by path. Each of the eleven new cases was seen
  failing, either on the old code or against a deliberately broken guard.

- **CLAUDE.md beside AGENTS.md is a shadow, not a pattern** - Claude Code reads AGENTS.md
  only when no `CLAUDE.md`, `.claude/CLAUDE.md` or `CLAUDE.local.md` is present (unless
  the CLAUDE.md imports `@AGENTS.md`). `rules/agentic-quality.md` recommended a one-line
  CLAUDE.md *pointer*, which hides the file it points to; it now requires the import.
  repo-doctor's scorer warned only "fine if deltas-only" and now flags the shadow, and its
  entry-doc budget drops from 250 to Claude Code's 200 lines.

- **The reserved-name waiver counted only the first validated file.** CI's Claude Code
  validates `marketplace.json` and `plugin.json` and prints one error block per file;
  `tests/plugin-validate.sh` read only the first count, so CI went red while the local
  CLI (which stops after the marketplace) passed. It now sums every block, and new
  self-test cases feed it CI's two-block output; both failed against the old counting.

- **`fleet release` no longer flakes on Windows when a state file is briefly held.**
  The MAIN pin and the daemon PID files were removed with a bare `rm -f`, which fails
  (EBUSY) while another process has the file open; the test discarded that error, so it
  read as a resolution bug. A `remove_state_file` helper now retries for up to
  `FLEET_RM_RETRY_SECS` (default 5) and counts success only when the file is gone, else
  exits 1 naming it. New cases hold the pin open for real and failed against the old code.

- **Gates went red when Claude Code reserved the plugin name** - Claude Code 2.1.287
  launched Claude Mods and reserved plugin names that pass as Anthropic's own, naming
  `claude-mods` explicitly. `claude plugin validate` now rejects it (install and load
  still work), which failed `tests/validate.sh` and CI on an untouched `main` and blocked
  every landing. `tests/plugin-validate.sh` now runs the validator and waives ONLY that
  error, as a dated WARN, until 2026-10-31. Any other validator error still fails, and the
  waiver itself fails after its expiry so the rename can't be forgotten. It self-tests
  against fixtures before judging the repo; a waive-everything mutation fails that
  self-test. `validate.sh` and the CI step both route through it. TODO(rename): rename
  the plugin, then delete the waiver.

- **`fleet-worker` doctor said "no API key" on hosts where the launcher ran fine** -
  `fleet-doctor.sh --live` carried its own if/elif copy of the key chain, so with
  `FLEET_WORKER_KEYRING_SERVICE`/`_KEY` set but an empty keyring entry it never fell
  through to `ZHIPU_API_KEY`/`GLM_API_KEY` (fleetflow surfaced it as
  `glm-endpoint unreachable (rc=7)`). Defaults and the resolver now live once in
  `scripts/fleet-lib.sh`, sourced by both; the suite fails if a second `keyring get`
  copy appears. `--live` also gains a `live-cli` probe that runs one real `claude`
  turn through the launcher, so a model the endpoint accepts but the CLI cannot run
  is reported as drift instead of passed. It judges the JSON result, not stderr:
  Claude Code 2.1.280 prints `[claude-code:unrecognized_model]` for every
  non-catalog id, healthy runs included. Default model ids move to the canonical
  lowercase `glm-5.3` / `glm-4.5-air` (both verified live; the uppercase ids also
  still work).

- **`prompt-injection-defense` left terminal controls and most default-ignorables
  unbanded** - the hidden-Unicode catalog now covers every Default_Ignorable code
  point (4174 in UCD 18.0) and every C0/C1 control except TAB, LF and CR, and the
  self-test pins both sets, so a gap fails the build instead of passing silently.
  New `high` bands: ESC (an `ESC[8m` run is concealed in a terminal `git diff`), the
  other C0 controls (BS overprints; a single NUL turns `git diff` into "Binary files
  differ"), DEL, the C1 controls (`U+009B` is an 8-bit CSI), the deprecated format
  characters `U+206A`-`U+206F`, the musical format characters and the reserved
  default-ignorable ranges; US joins the FS-RS band. New `medium` bands, stripped
  only at `aggressive`: the Mongolian free variation selectors and the Duployan
  shorthand format controls. Catalog v0.3.0 adds an optional `ranges` field for
  bands the code chart splits, and the self-test fails if two bands overlap, since
  the scanner and the sanitizer would then name different bands.

- **`supply-chain-defense` `preinstall-check.sh` never exited 7 on an unreachable
  registry** - `fetch()` set the unavailable flag inside `$(...)`, a subshell, so the
  assignment died with it and a dead registry looked like "outside cooldown" (exit 0).
  Callers now set the flag from fetch's exit status. Found by the new copy-alone test,
  which also caught `integrity-audit.sh` printing em dashes in its zizmor lines (its
  plain fallback framing is now 7-bit ASCII, as is its `TERM_ASCII=1` output).

- **The unicode hooks could pick a Python too old to run the scanner** -
  `session-start-unicode-scan.sh` and `pre-commit-unicode-scan.sh` probed candidates
  with a bare `import sys`, which a pre-3.8 interpreter passes. With one ahead on PATH
  the SessionStart hook printed an empty advisory for a clean project, and the
  pre-commit gate let a critical bidi override through. Both now take the first of
  `python3`/`python`/`py` that is really 3.8+, and their fix hints use the launcher.

- **`prompt-injection-defense` missed line separators and invisible fillers** -
  `scan-hidden-unicode.py` reported `ok<U+2028>=== FORGED ===` as clean, though a
  model may read `U+2028` as a new line that no reviewer sees. The scanner split
  lines with `str.splitlines()`, which drops VT, FF, FS-RS, NEL, `U+2028` and
  `U+2029` before they can be classified (and shifts every later line number); it
  now splits on CRLF/CR/LF only. New catalog bands: line/paragraph separators, NEL,
  FS-RS, soft hyphen, CGJ, Khmer inherent vowels and the Hangul fillers at `high`;
  VT/FF and the Mongolian vowel separator at `medium`. `sanitize-content.py` now
  flattens the line-break bands and the blank-rendering Hangul fillers to a space
  (new catalog field `replace_with`, reported as `replaced_by_band`) instead of
  deleting them, so a forged line can't survive and words never fuse.

- **Supply-chain, worktree and enforce-uv hooks never reached the model** -
  the pigeon hook's output-channel defect, in five more hooks. The
  auto-wired advisories (`pre-install-scan`, `worktree-guard` on PreToolUse,
  `manifest-dep-scan` on PostToolUse) echoed plain text, which Claude Code sends
  to the debug log for tool events; they now emit one
  `hookSpecificOutput.additionalContext` JSON envelope via `jq`.
  `pre-install-scan`'s `SUPPLY_CHAIN_BLOCK=1` gate and `enforce-uv` blocked with
  their reason on stdout, so the agent was stopped with "No stderr output"; the
  reason now goes to stderr. `config-change-guard` sent a `systemMessage`, which
  ConfigChange discards (as it does every text channel); on an IOC it now also
  raises a desktop notification via `terminalSequence`, the one field that
  event delivers (interactive sessions only). Verified A/B with headless
  `claude -p` on 2.1.280: every old hook's text was absent from the model's
  context, every fixed hook's text was quoted back. `tests/hooks.sh` pins each
  channel (8 new assertions fail against the old hooks) and the hooks README
  gains an "Output channels" table; its "output goes to Claude's context"
  best-practice line was wrong and is gone.

- **`pigeon send`, `reply` and `broadcast` no longer fail on Windows for bodies
  over ~32 KB.** The escaped body went to `sqlite3.exe` as a command-line argument,
  and Windows caps a command line at 32,767 chars, so a large message died with
  "Argument list too long" (rc 126) and nothing was stored. Linux allows ~2 MB, so
  CI never saw it. Message INSERTs now reach sqlite3 on stdin via one `sql_exec`
  helper; a 2 MB body round-trips. Stdin is read in text mode on Windows, where a
  raw Ctrl-Z (0x1A) means end-of-file, so `sql_escape` now splices that byte back
  in as `char(26)`. The pigeon suite gains four Windows regressions (40 KB send,
  reply and broadcast round-trips, plus Ctrl-Z), each seen failing first.

- **doc-drift link checks are now case-exact, and CI's doc-drift step passes
  again.** `fleet-worker` linked `docs/auto-mode-classifier.md`, but the file is
  `docs/AUTO-MODE-CLASSIFIER.md`. The gate tested links with `[ -e ]`, which is
  case-insensitive on Windows and macOS, so it passed locally and failed only on
  Linux CI - where it had kept the validate job red since mid-September and stopped
  every later step from running. Links are now checked component by component
  against the real on-disk spelling (directory listings cached, pure-bash
  comparison), so a wrong-case link fails locally too; the three wrong-case
  references are corrected.

- **windows-ops suite no longer fails on Linux CI.** It skipped its PowerShell
  checks only when `pwsh` was missing, but GitHub's Ubuntu runners ship `pwsh`, so
  the Windows-only scripts (robocopy, CIM, process ancestry) were executed there
  and returned the wrong exit codes. Six assertions failed on every run, hidden
  until the doc-drift fix let the step run at all. The script-runtime checks now
  gate on the PowerShell host reporting `Win32NT`; the static and `common.ps1`
  framing checks still run everywhere.

- **`install.ps1 -Doctor` reported phantom drift whenever the install target
  was spelled differently from how PowerShell spells it** - the reason the
  `install-guard` CI job had never passed on a Windows runner. Relative paths
  were cut as `FullName.Substring($root.Length + 1)`, but the FileSystem
  provider returns children under its own canonical form of the root (8.3
  short names expanded, `..` collapsed). A GitHub runner's `%TEMP%` is the
  short form `C:\Users\RUNNER~1`, three characters shorter than the canonical
  `runneradmin`. So an installed `skills/alpha/SKILL.md` read back as
  `skills/ls/alpha/SKILL.md`, and the doctor reported every installed skill
  file as both missing and orphaned. The installer's merge-copy had the same
  flaw: its dest-only list was garbage, or the skill failed to sync outright
  when the given spelling was longer. It passed locally only on volumes with
  8.3 names disabled. All relative paths now come from one `Get-FilesUnder`
  helper, which resolves the root through the provider and enumerates from
  that spelling. `tests/install-guard.sh` section 12 pins it on any volume
  with a `..`-spelled target; it fails against the old installer.
  `tests/check-resources.sh` adds a grep backstop for the Linux CI.

- **pigeon mail notifications never reached the model** - `check-mail.sh`
  printed its delivery block as plain stdout. For PreToolUse hooks, Claude Code
  sends plain stdout to the debug log. Only UserPromptSubmit, SessionStart and
  a few other events add it to context. The hook now emits one
  `hookSpecificOutput.additionalContext` JSON envelope via `jq`, and it
  truncates message bodies to stay under the 10,000-char cap. Verified with
  headless `claude -p` on 2.1.280: the old hook fired, but the model answered
  NONE in 2 of 2 runs. With the new hook, the model quoted the planted code
  word in 2 of 2 runs. The hook now needs `jq` and stays silent without it.

- **pigeon attachments reported `(missing)` on Windows** - every attachment but
  the last. Windows' native `sqlite3.exe` writes `\r\n` in text mode, and
  command substitution strips only the final newline, so each line-parsed path
  kept a stray `\r` and failed its existence check although the stored path
  was clean. `mail-db.sh` now routes every query through one `sqlite3`
  function that strips CR (exit status kept via `pipefail`), fixing the
  attachment loops and the other line-by-line readers at once. The
  `check-mail.sh` delivery hook has its own attachment loop and had the same
  bug, and multi-line bodies reached the model with stray CRs. It now uses the
  same CR-stripping `sqlite3` function.

- **The agnostic gate now actually runs - and can no longer pass while blind.**
  `tests/agnostic.sh` existed but was wired into neither `just check` nor CI, so
  author-specific paths and names crept back into a public repo. It now runs in
  `just check`, `just check-fast` and the validate workflow. Hardening, each for a
  failure it had: rg errors (exit 2) fail the gate instead of reading as "no
  matches"; `rg --path-separator /` is gone (Git Bash rewrote the `/` to its install
  dir, so every scan errored silently and reported PASS); `--no-ignore-parent` stops
  a run from a lane worktree scanning nothing; a run that sees 0 files fails; and
  there is no PCRE2 dependency. The committed script now carries only generic
  patterns (user-profile paths with a real-looking name, placeholders allowed) -
  author-specific identifiers moved to a private, never-committed deny list
  (`~/.claude/agnostic-deny.txt` or gitignored `tests/agnostic-deny.local`), because
  a public gate that lists what it protects publishes it. Line-level exceptions go
  in `tests/agnostic-allow.txt` with a reason. Nine leaked identifiers were replaced
  with placeholders across r-ops, windows-ops, portless-ops, svg-brand-tint-ops,
  `tests/validate.sh` and an archived brief; `rules/dev-servers.md` is now a
  generic template (the concrete stack values belong in a private `CLAUDE.md`).

- **The opt-in quality hooks now work under Claude Code's real hook contract** - input
  as JSON on stdin, exit 2 + stderr to block. None had been tested against it, and
  all three were broken: `post-edit-format` read only `$1`, so it silently formatted
  nothing; `pre-commit-lint` exited 1 - a non-blocking error - so the commit went
  ahead and the lint output (on stdout) never reached the model; `dangerous-cmd-warn`
  wrote its reason to stdout, hard-blocked `uv venv`, `python -m venv`, `printenv HOME`,
  `cat .env.example` and `git push --force-with-lease`, and its UPDATE-without-WHERE
  guard used a lookahead `grep -E` cannot parse, so it never fired. New
  `tests/hooks.sh` pins every one of these (26 assertions; 17 of them fail against the
  old hooks) and runs in `just check` and CI. `hooks/README.md` wiring examples and the
  sample scripts moved off the old string-list format and non-existent
  `$TOOL_INPUT`/`$FILE_PATH` variables; a new section documents the stdin fields and
  exit codes. `tests/check-exec-bits.sh` now also covers `hooks/*.sh`, as AGENTS.md
  had always claimed - 11 of 13 hooks were tracked 100644 (harmless while every
  wiring calls `bash hooks/x.sh`, but the documented gate did not exist).

- **`fleet prune` classified live sessions' worktrees SAFE** - a real dry run
  marked 12 of 17 worktrees removable, five of them the cwd of an open session
  and two of those running; `--remove` would have stranded both in the silent
  CPU spin the skill documents. `sessions.sh` read only the first Desktop
  session store it found, while the owners lived in a second Desktop
  instance's (`--user-data-dir`) store; it joined ownership on branch alone,
  never on the session's cwd; and it took liveness from a wrapper timestamp
  Desktop only rewrites at turn boundaries. It now reads every instance's
  store, attributes worktrees by branch, cwd, worktreePath, transcript
  directory and live cwd, and takes liveness from the transcript too - which
  also arms `fleet land`'s live-owner gate against mid-turn and
  other-instance sessions. A `.claude/worktrees/` tree no session record
  claims is now REVIEW, never SAFE; `--remove` re-classifies against a
  forced-fresh scan before deleting; and the index cache is keyed by the
  stores it scanned, so a fixture run can no longer poison a real one.
  `sessions.sh stores` and `fleet config` now say which stores answered.

- **`fleet land` merged under a live session working in the lane's worktree** -
  the live-owner gate still joined owners on branch alone, so the two shapes
  the prune fix cured - wrapper branch drift (a session in worktree
  `vigilant-grothendieck` recording branch `claude/keen-mccarthy`) and a session
  that `EnterWorktree`'d into a lane, which only its transcript records - left
  a live writer invisible: the land merged, then rebased its tree. The gate
  now also treats any live directory claim on the lane branch's worktree as an
  owner, read through the new `sessions.sh at --fresh`: the cached index may
  nominate claimants but every one's liveness is re-read, and transcripts
  being written in the worktree are read straight off disk (seconds, against
  60s for a fresh full scan). The self-exemption holds only when self is the
  sole live claimant by either join. Liveness re-reads are batched
  (`live_many`, one walk for any number of sessions, where each used to cost
  ~3s), and `worktree_path_for` no longer cuts a worktree path at its first
  space.

- **The `fleet start` daemon ignored SIGTERM and SIGHUP and kept landing as a
  ghost** - its handler removed `daemon.pid` and then resumed, because a trapped
  signal returns to the script. A daemon whose session ended (SIGHUP) kept
  polling, invisible to `fleet stop` ("no daemon running") and to the
  double-start guard, and landed a lane 3s later; every `fleet stop` was really
  its SIGKILL escalation. A signal is now a stop request honoured between
  lands: a land in progress finishes through its gate, no new one starts, and
  an idle daemon answers during its poll sleep instead of after it. The
  fleet-ops e2e (`tests/skills/functional/fleet-ops/e2e.sh`), which no gate
  ran and which had drifted to 7 FAILs, is repaired and now runs in
  `tests/run-skill-tests.sh`.

- **Skills and docs pointed at files that don't exist.** `windows-ops` told the agent
  to run `startup-audit.ps1` and `event-search.ps1`, which never existed; it now names
  the scripts that do the job. `skill-creator` told it to run `init_skill.py` and
  `package_skill.py`, which this copy never bundled (upstream has since dropped
  `init_skill.py`); Steps 3 and 5 now scaffold by hand and list the pre-zip checks.
  `docs/ARCHITECTURE.md` said subagents have no MCP access (they inherit the session's
  tools), showed a hooks config Claude Code rejects and a plugin manifest
  `components` key that doesn't exist, and called the Agent tool by its old Task name.

- **`docs/ARCHITECTURE.md` contradicted the AGENTS.md protocol.** It said a CLAUDE.md
  overrides AGENTS.md and told Claude-only teams to use CLAUDE.md. Any CLAUDE.md stops
  AGENTS.md loading at all, so the section now gives the two portable shapes and links
  the protocol. `docs/PLAN.md` dropped its second docs index, which had drifted from
  `docs/00_INDEX.md`, and gained the AGENTS.md follow-ups. The build plan records what
  shipped and five gaps found by running the tools on this repo.

- **`repo-doctor`'s AGENTS.md tools passed this repo's own 199-line, 16,744-character entry doc**
  (one line ran 2,313 characters). Running them on this repo found five gaps, now
  fixed, each with a test seen failing first:
  - Size: a 16,000-character ceiling and 12,000 target (200 and 150 lines at 80
    characters) in `agents-md.py audit`, the scorer and `survey` (new `over-size`
    status, size column), a long-line finding, and `check-memory-docs.py` checking the
    scripts and protocol agree.
  - Split order: setup prose moves first at any size and the Structure map last, where
    the largest section used to go first. "Quick reference" no longer counts as a
    Commands heading, so tips under it can move.
  - Landmine questions: only tracked files raise them, not test fixtures, not a file
    changing with its own tests, and one question per file. Each names its `paths`, and
    the audit lists the questions the doc never answers.
  - Scaffold: a `generic` archetype for repos with no web manifest (static-site now
    needs a marker such as `mkdocs.yml`), the Structure table keeps large areas, the
    title comes from the origin remote or main checkout rather than a worktree folder,
    and `just default` is skipped.
  - `repo-scan.py` finds shell suites and their runner, Bats, `go test` and
    `cargo test` by convention.
  This repo's AGENTS.md went to 172 lines / 13,293 characters with Landmines untouched.

### Changed

- **`container-orchestration` renamed `kubernetes-ops`, Kubernetes and Helm only.** Its
  Dockerfile and Compose material moved to docker-ops. Its examples move to Gateway API:
  ingress-nginx was retired (no releases or security fixes since 2026-03, repository
  archived), and InGate went with it. Also: Helm 4 (server-side apply by default,
  `--rollback-on-failure` and `--force-replace`, plugin post-renderers), pods that meet the
  restricted Pod Security Standard, what changed in Kubernetes 1.33-1.37, and a pod
  debugging table. The ECS reference is thinned to the choice and the basics, and points to
  AWS's own `aws-containers` skill; Flux points to fluxcd/agent-skills. The old
  `build-push.sh` is retired: it wrapped plain `docker build`/`push` and defaulted to
  `:latest`, which the new auditor reports. docker-ops documents `docker buildx build --push`
  instead. Both installers remove an installed `container-orchestration`.

- **`push-gate` renamed `push-preflight`.** It runs six checks before a push (secret
  scan, clean tree, forbidden files, fast-forward, size and open-issue advisories), so
  the name now matches `scripts/preflight.sh`. `secret-scan` was rejected: it would
  undersell the skill and imply a history audit, which stays with `security-ops`. The
  description leads with the secret scan, because the description is what selects the
  skill. The regex layer's allowlist is now `.push-preflight-allow`; `.pushgate-allow`
  is still read, with a one-line deprecation notice on stderr, and when both exist their
  entries are combined so a half-migrated repo keeps every allow. The installers remove
  the old `skills/push-gate`. **Migration:** `git mv .pushgate-allow
  .push-preflight-allow` in each repo that has one, and point scripts at
  `skills/push-preflight/scripts/preflight.sh`.

- **`craftcms-ops` refreshed for real agency builds.** Ten new one-topic references -
  SEOmatic, Blitz, Formie, CKEditor, DDEV, Codeception, Twig output security,
  craft-vite, the 3 → 4 → 5 upgrade path, and Craft-side performance - plus the old
  two-topic files split into element queries, GraphQL, and plugin development. Facts
  checked against the vendor docs and Packagist on 2026-10-05, which corrected several
  common assumptions: Blitz Hints was removed in 5.10, Blitz won't cache pages with
  pending transform URLs, CKEditor plugin 5.x dropped global configs, Craft 5 GraphQL
  types lost their section prefix, and Vite 5+ moved the manifest under `.vite/`.
  A new `check-craft-facts.py` verifier keeps the Craft and plugin majors honest
  (offline in PR CI, live against Packagist in the weekly freshness job). The
  description now carries its own "Use when" trigger, with no separate `when_to_use`.

- **`security-ops` fits the compaction budget.** The three T2 audit-agent prompts, the
  T3 remediation preflight and the report template moved verbatim to
  `references/audit-agent-prompts.md`; `SKILL.md` keeps routing, tiers, detection,
  consolidation and a one-table summary of what each agent reads and reports. The body
  drops from about 5,200 to 3,400 estimated tokens, under the 5,000 Claude Code keeps
  after auto-compaction, so the orchestration no longer falls off the end.

- **`security-ops` references split to a 300-line ceiling.** The OWASP guide is now
  `owasp-top10-a01-a05.md` + `owasp-top10-a06-a10.md` (the `review`, `testgen` and
  `techdebt` preloads point at both), MFA/rate-limiting/lockout moved to
  `auth-account-protection.md`, and every reference over 100 lines opens with a
  Contents list. The skill's suite now fails on an over-length reference, a stale
  Contents list, a repo citation of a reference that no longer exists, or a
  secret-shaped example value.

- **`supply-chain-defense` and `prompt-injection-defense` are self-contained and
  portable** - each folder now runs when copied alone into another plugin. Both ship
  `scripts/run-python.sh`, which runs the `.py` scripts with the first of
  `python3`/`python`/`py` that is really Python 3.8+ (on Windows `python3` is often the
  Microsoft Store alias, which exits 49 without running anything); the copies are
  duplicated on purpose and `tests/check-resources.sh` fails if they drift. Every doc
  example launches through it. Each suite gains a "standalone" block that copies the
  folder alone and runs every script's `--help` and offline mode. Both SKILL.md files
  now lead with the procedure and decision tables and push depth into references
  (supply-chain-defense ~9.6k -> ~3.6k estimated tokens), with no content dropped: workflows A-L and the script / hook /
  portability detail move to new references, and the three references over 300 lines
  split by topic (`tooling-by-layer.md`, `repo-integrity-response.md`,
  `line-breaks-and-controls.md`, `codepoint-bands.md`). Every reference over 100 lines
  carries a table of contents, and both descriptions carry a "Use when" clause.

- **Rules made machine- and person-agnostic.** Rules ship in a public plugin, so
  author-specific incidents, repos and phrasing ("the user corrected this on…") are
  retold generically with the lesson kept: `release-review`, `public-posts`,
  `worktree-boundaries`, `modern-tools`, `shell-preference` and `agentic-quality`.
  `worktree-boundaries` also stops asserting that chips never isolate - whether a
  chip gets its own worktree depends on how it is started, so the directive is to
  seed every chip prompt to create its own lane rather than to assume either way.

- **`public-posts` exempts replies on an automated reviewer's threads** - answering
  an AI code-review bot's finding with evidence on a PR you are working on is the
  PR's working record, not a statement to a third party, and a review-triage or
  CI-autofix flow depends on it. Human-started threads and other people's PRs still
  need the preview.

- **`agentic-quality` rule gains a Tests section** - "evidence, not ceremony". Agents
  over-produce tests that restate the code they were written after: they always pass,
  catch nothing, and break on every refactor. The section rewards signal over count:
  every new test must be seen failing (against the unfixed or a deliberately broken
  version), is named for the bug it prevents, starts from a written list of failure
  modes, tests at the boundary users hit, stays small (1-3 per behaviour change, no
  coverage targets, no new framework inside a feature PR), ends E2E runs with a
  checkable artifact, and treats deleting a redundant test as an improvement - culled
  one module per PR with revert-and-run evidence, never a repo-wide sweep. Test naming
  moved here from the Structure section so it is stated once; the self-check gains
  "have I seen it fail?".

- **Twelve over-budget skills restructured to survive compaction** - fleet-ops,
  windows-ops, github-ops, loop-ops, ffmpeg-ops, claude-api-ops, summon, git-ops,
  isometric-ops, mac-ops, tailwind-ops and sqlite-ops each had a SKILL.md body past
  the 5,000 tokens compaction keeps (fleet-ops was ~10,000). Background, long
  examples and catalogues moved verbatim into topic files under `references/`
  (tables of contents where over 100 lines); procedures, decision tables and hard
  rules stayed, and every moved section leaves a pointer that restates any rule it
  carried. Nothing was cut: a line-by-line check against the previous tree proves
  every original line still exists in the skill, and each skill's own suite stays
  green. Bodies now sit at ~4,000-4,800 tokens. supply-chain-defense and the
  vendored skill-creator were left alone.

- **One skill size rule, stated once.** The docs disagreed (500 lines with no token
  budget and a contents list past 300 lines in one, under 300 lines in the template).
  "The size rule" in `docs/SKILL-SUBAGENT-REFERENCE.md` now holds it with its sources -
  body under 500 lines and ~5,000 tokens, references one level deep, a Contents list
  on any reference past 100 lines - and the other docs point there. `skill-creator`,
  the last skill over budget, now leads with its procedure and keeps anatomy and
  progressive-disclosure detail in references, so `tests/skill-size.sh` reports clean.

- **Craft-stack skills cross-linked** - `craftcms-ops`, `web-perf-ops`,
  `frontend-upgrade-ops` and `tailwind-ops` route to each other where the work crosses
  (Mix-to-Vite cutovers take a lab metrics baseline; Tailwind v4 waits until after the
  Vite move). `docs/00_INDEX.md` indexes `docs/`, and `AGENTS.md` gains a landmine for
  "keep both sides" conflict resolutions that drop a line both sides added.

## [3.8.0] - 2026-08-31

Four new skills, and three existing ones realigned against a reality that moved
underneath them.

### Added

- **`a11y-ops` skill** - web accessibility as a legal requirement with dates
  attached, not a quality preference. Two facts frame it: automated tooling
  finds only ~30-40% of WCAG failures, so a green axe run is a floor rather
  than a result; and almost every failure traces back to a `<div>` replacing a
  native element and rebuilding a fraction of what it provided. Carries the
  standards map (WCAG 2.2's nine new criteria and why 4.1.1 was removed; EAA
  extraterritorial reach, penalties and the EN 301 549 v4.1.1 move to WCAG 2.2;
  **ADA Title II deadlines extended by the DOJ on 2026-04-20 to 26 Apr 2027 /
  2028** - most published advice still quotes the old dates), a four-pass audit
  workflow with what each pass can and cannot detect, twelve recurring failures
  with class-level fixes, and a deliberately honest accessibility-statement
  template. Ships `scan-a11y.py`: a static pre-flight over
  HTML/JSX/Vue/Svelte/Astro source with fifteen conservative rules, severity and
  rule filtering, a JSON envelope and exit 10 as the CI signal - and a test
  suite that asserts zero false positives on correct markup, because a linter
  that cries wolf gets muted.

- **`evals-ops` skill** - the eval harness discipline that everything else in
  agent engineering depends on: you cannot tune a prompt, retriever or memory
  layer without a measurable suite. Covers the three levels most teams collapse
  into one (outcome vs step vs trajectory, and the *lucky pass* that
  outcome-only scoring banks as a win), golden-set construction as four
  deliberate buckets with freeze discipline (a set that grows every sprint
  cannot tell you whether the system or the set moved), the documented
  LLM-as-a-judge biases and when a lens-diverse panel beats N identical judges,
  adversarial refute-not-confirm verification, and the tier ladder that keeps a
  CI gate alive - deterministic checks block, judge metrics start advisory,
  thresholds sit below the *measured* noise floor. Ships
  `judge-calibration.py` (Cohen kappa vs human labels, per-class confusion,
  verbosity/position bias probes; exit 10 below `--min-kappa`) and
  `goldenset-audit.py` (duplicates, bucket skew, staleness, and freeze-manifest
  drift that catches a frozen case edited in place to make it pass).

  Also covers RAG (`retrieval-eval.md` - recall@k, the retrieval-vs-generation
  2x2 that stops two independent bugs being averaged into one number, and the
  unanswerable-question bucket almost everyone omits, without which a suite
  cannot detect hallucination under retrieval failure) and the labelling step
  itself (`annotation-workflow.md` - the human-human agreement ceiling a judge
  mathematically cannot beat, stratified sampling across the judge's own
  verdicts, adjudication, and annotator drift).

  A third script, `eval-baseline.py`, derives the baseline and noise floor from
  the rolling run history, prints the threshold a gate should actually use, and
  runs McNemar's exact test over paired per-case results. The point: a change
  that breaks 8 cases and fixes 7 moves the headline score by 0.01 and is
  invisible to any score comparison, while the paired view names all 15 - and
  honestly reports p=1.0, because churn is not a regression. Exit 10 on a
  confirmed regression or a cost/latency ceiling breach.

  Four copy-and-adapt assets, so the first hour goes on deciding what to measure
  rather than on scaffolding: a 12-case starter golden set spanning all four
  buckets (and passing the skill's own auditor - enforced in CI, because an asset
  the skill's tools reject is worse than no asset), the 40-line runner the skill
  tells you to start with, a one-criterion judge rubric carrying the bias-counter
  instructions and calibration checklist, and a GitHub Actions workflow encoding
  the tier ladder.

  Finally, `hillclimbing.md` and a two-way seam with `iterate`. Optimising against
  an eval is where a good suite gets destroyed, and neither skill knew the other
  existed: `iterate` keeps a change when the metric beats the previous best, which
  is correct for line coverage and a coin flip for a score with run-to-run
  variance - point it at an eval and roughly half its "improvements" are noise,
  banked with perfect discipline. `eval-baseline.py --accept` is the fix, and it
  deliberately inverts the exit semantics: CI asks "did this get worse" (noise is
  fine), a hillclimb asks "is this improvement real" (noise is not). `iterate`
  gains a Noisy Metrics section pointing at it; the reference owns the discipline
  `iterate` cannot - train/validation/held-out splits, the held-out look budget,
  and why a single `iterate/best` champion is a local-optimum trap where a Pareto
  frontier is not. Grounded in GEPA (arXiv:2507.19457, ICLR 2026 Oral), whose
  documented verbosity-overfit failure mode and never-shown-to-the-reflector
  validation split are the citable versions of both arguments. Carries an explicit
  extraction trigger for a future `prompt-optimization-ops` rather than pre-empting
  one. Suite 97 -> 109 assertions.

- **`nextjs-ops` skill** - the framework underneath `payloadcms-ops` had no skill
  of its own. Covers the server/client boundary and what actually crosses it, the
  two caching models (`use cache` / `cacheComponents` alongside the older
  `unstable_cache` and `revalidateTag` forms) as the section the skill exists
  for, Server Actions as public endpoints with the security posture that
  implies, streaming and Suspense boundaries, the `middleware.ts` -> `proxy.ts`
  move, and self-hosting beyond Vercel. Audit rules gate on the project's
  detected Next.js major rather than assuming the latest.

- **`icon-ops` skill** - sourcing, vetting and shipping SVG icons for web UI.
  Covers the four decisions that lock an icon set (grid, family, stroke width,
  corner language), the two licence traps that actually bite (a brand mark is a
  trademark whatever the file licence says; aggregators like Iconify hide which
  set's licence applies), `currentColor` theming, the delivery matrix including
  why icon fonts fail and why an external `<use>` is CORS-blocked in production,
  and the two accessibility cases - with the counter-intuitive rule that the SVG
  stays `aria-hidden` in both and the name goes on the control. Ships
  `normalize-icon.py` (strips editor cruft, rebinds literal colours to
  `currentColor`, drops fixed sizing, applies a11y attributes; `--check` as a CI
  gate, `--symbol` for sprite assembly, idempotent) and a commented sprite
  scaffold.

- **Skill-internal link gate.** `doc-drift.sh` checked markdown links in
  `README.md` and `AGENTS.md` only, so links *inside* skills rotted unseen - four
  had, including a `fleet-ops` pointer to a rule that was never shipped to this
  repo and a `ytdlp-ops` pointer to a skill that was extracted to its own. The
  gate now resolves every link inside `skills/**` relative to its containing
  file. Deliberately narrow: it flags only links that fail to resolve, not the
  82 legitimate cross-skill references that climb out of their own directory.

### Changed

- **`claude-api-ops` gains context-engineering doctrine.** The discipline that
  replaced prompt engineering in 2026: deciding what the model sees on every
  call, and treating the window as a budget with three tiers (in-context /
  on-disk / retrieved). The load-bearing and counter-intuitive part is that under
  modern prompt caching, keeping full history has been measured to beat
  summarisation on cost, latency *and* recall at once - so compaction is a
  deliberate response to a named constraint, not a reflex. Also retargeted at the
  Claude 5 lineup.

- **`loop-ops` accounts for native scheduling primitives** - "native primitives
  schedule; loop-ops governs", the same repositioning `fleet-ops` took against
  agent teams. It was written when scheduling was something you wired up
  externally; Claude Code has since shipped `CronCreate`, a scheduled-tasks MCP
  surface and `/loop` as a bundled skill with a self-pacing dynamic mode. The
  plumbing is now the harness's job. The durable value - the L1/L2/L3 risk ladder,
  the STATE/run-log/budget spine, the kill switch and the escalation gate - is
  what the skill keeps.

- **`windows-ops`: steady-state process triage** - the skill covered boot- and
  crash-time only, so a workstation pinned by already-running processes did not
  route to it. Adds `process-triage.ps1` (samples CPU twice and reports
  percent-of-one-core, private commit, age and orphan status; exit 10 on
  findings; `-Tree` emits a leaves-first termination order) plus
  `references/process-triage.md`. The load-bearing part is the safety guard:
  the script resolves the calling session's own ancestry and marks it
  `protected`, because the failure it exists to prevent is an agent killing the
  process chain it is running in. Encodes a measured incident - six spinners
  with LIVE parents held five cores for 43.8 hours while a dead-parent orphan
  scan reported 1.16 GB, which is why the technique is rate, not lineage.

- **`fleet-ops`: worktree-teardown ordering landmine** - removing a lane
  worktree while its session is attached does not kill the session; it spins at
  ~85% of a core indefinitely against the deleted path.

- **Skill description budget raised 700 -> 1000 chars per skill.** The 700 cap
  from the 2026-07 trim proved too tight for skills with a genuinely broad
  trigger surface, and cutting real trigger phrases costs more in missed routing
  than it saves in tokens. The catalog-wide soft budget is unchanged.

### Fixed

- **`evals-ops`: nine defects found by adversarially reviewing the skill against
  its own doctrine.** Refute-don't-confirm, applied to the thing that preaches
  it. Seven were in the scripts and **all of them failed OPEN** - reporting
  "fine" while measuring nothing, which is the dangerous direction for a gate:
  - `eval-baseline.py` treated a *measured* spread of exactly 0.0 as "no data"
    (`if spread:` is falsy at zero), so a deterministic or genuinely stable
    suite reported INSUFFICIENT-DATA and exited 0 on an unambiguous 0.90 -> 0.70
    collapse. Zero variance is the most informative history there is.
  - An integer case id of `0` was dropped from the paired test (`if r.get("id")`
    is falsy), hiding real regressions. Ids are now membership-tested and
    stringified so `1` and `"1"` pair.
  - A `null` or JSON-string score in the history file was ignored silently;
    now reported.
  - The exact McNemar test is O(n) big-integer work over `2**n` - measured at
    133 ms for 2,000 discordant pairs but **~100 seconds for 20,000**, i.e. a CI
    hang. Switches to a continuity-corrected normal approximation above 1,000
    pairs and reports which method it used.
  - `goldenset-audit.py` hashed `_line` and `id` as part of a case's content, so
    `DUPLICATE_CASE` could never fire on the one thing it exists to catch: the
    same case under two ids.
  - `judge-calibration.py` read `"length": true` as a length of 1.0 (bool is a
    subclass of int) and emitted a confident, meaningless -0.87 verbosity
    correlation.
  - The shipped CI template asserted unverified GitHub Action majors -
    precisely the staleness trap this repo has a verifier doctrine about - and
    hard-coded a vendored script path that contradicted the one `iterate`
    documents. Both are now flagged ADAPT points behind one `$EVALS_OPS` var.
  - `golden-datasets.md` stated bucket *targets* (production 40-50%) while the
    auditor warned on a wider *band* (30-65%) with nothing saying the two
    numbers differed on purpose. Both are now named, and a warning quotes the
    target it is measured against.

  All nine are pinned by named regression assertions, and the four sharpest were
  mutation-tested - the fix reverted, the suite confirmed red - because an
  assertion that cannot fail is not a test. That step earned its cost
  immediately: the duplicate-hash assertion passed against deliberately re-broken
  code, because its fixture carried an `expected` field and so exercised the
  wrong branch of a two-branch function. A tenth defect, in the test for the
  ninth. Fixture corrected and the reason written next to it. Suite 109 -> 127.

- **`install.ps1` silently dropped bracketed paths.** `[` and `]` are PowerShell
  wildcards, so `Copy-Item -Path` on a path like `app/shop/[slug]/page.tsx`
  matched nothing, copied nothing and raised no error - files were simply absent
  from the installed skill. Switched to `-LiteralPath`. Also gains a staleness
  guard and a doctor mode.

- **`fleet-worker`'s test suite was environment-dependent.** Three assertions
  failed on a host that exports `FLEET_WORKER_KEYRING_SERVICE`/`KEY` and passed
  in CI, because the suite's own mock `keyring` then pre-empted the ZHIPU/GLM
  branches those assertions exist to test. The suite now clears every env knob it
  derives from the scripts themselves, and asserts hermeticity first so the
  symptom is one honest failure rather than three misleading ones.

- **`payloadcms-ops`** updated to the Next.js 16 `revalidateTag` form.

## [3.7.0] - 2026-08-15

### Added

- **`cloudflare-ops`: `workers-runtime-gotchas` reference** - battle-tested
  Workers runtime footguns mined from a production multi-tenant Worker, each
  with symptom/why/fix: detached `fetch` ("Illegal invocation" — shipped three
  times before the guard-comment pattern), per-colo `caches` vs KV vs D1
  (short-TTL read-collapse worked example), `waitUntil` as latency
  optimisation with the D1 outbox + cron re-drain as the guarantee, testing
  cron `scheduled()` handlers under vitest-pool-workers (thin dispatcher,
  self-guarding jobs), the test workerd lagging production (stub-passes /
  binding-fails, `wrangler dev` smoke → post-deploy log check ladder), Email
  Service's two account states + the `E_SENDER_NOT_VERIFIED` silent-failure
  trap, Smart Placement (run near the data; concentrates the per-colo cache),
  and `wrangler dev` rewriting the request host to the `[[routes]]` pattern
  (host-keyed logic silently takes the production branch locally; `dev.host` /
  `--local-upstream`). SKILL.md reference index + Common Gotchas pointer
  updated.

- **`hono-ops` skill** - Hono v4 on Cloudflare Workers, distilled from a
  production multi-tenant Worker (one app, 6+ mounted sub-apps, ~1350 tests):
  app composition with typed `Bindings`/`Variables` and sub-app mounting,
  middleware ordering as the security topology (auth middleware that builds a
  scoped per-request world; bearer-auth surfaces mounted *outside* the session
  boundary), typed errors → one `onError` mapping, the JSON-404-vs-SPA-shell
  split, zValidator vs hand-rolled validation trade-offs, SPA co-serving via
  the static assets binding, `hc` RPC vs hand-rolled typed clients,
  vitest-pool-workers testing (migrations, JWT harness, workerd version lag),
  streaming/SSE/WebSockets, Durable Objects (Hono-in-a-DO, hibernated
  WebSockets, alarms, vs RPC methods), OpenAPI (`@hono/zod-openapi`
  schema-first vs annotations vs skipping it), CORS + a production middleware
  stack, `hono/jsx` SSR (jsxRenderer layouts, Suspense streaming, the
  don't-grow-a-SPA-here scope guard), Node/Bun/Deno adapter deltas with a
  Workers→Node porting checklist, and the Workers gotchas (detached fetch
  "Illegal invocation", immutable headers, per-colo `caches`, `waitUntil`).
  Twelve references, two
  commented starter templates (composition root + vitest-pool-workers
  config), a `route-inventory.py` scanner with three registration-order
  lints (exit 10: `bypass` = route dodges a later middleware, `duplicate` =
  dead re-registration, `shadowed` = unreachable route), a
  `check-hono-facts.py` staleness verifier (offline in PR CI, live in the
  freshness workflow), and a 60-assertion offline suite.

- **`agentic-quality` rule** - cross-repo doctrine for code, comments, docs, and
  structure that survive the session: the cold-agent test, comment doctrine
  (contract blocks, WHY-only inline, guard comments, section markers,
  format-at-site, citations), entry-doc standard (AGENTS.md + Landmines,
  CLAUDE.md deltas-only, nesting policy), file-size discipline, docs indexing,
  doc-commit pairing, and monorepo directives. Grounded in a 10-repo audit.

- **`repo-doctor` skill** - read-only auditor scoring any repo against the
  doctrine across six weighted dimensions (entry docs, docs health, comments,
  structure, enforcement, doc pairing) with a TTY panel, `--json` envelope
  (`claude-mods.repo-doctor/v1`), and `--strict` CI gate. Ships four references
  (comment-doctrine, entry-docs, monorepo-structure, scoring-rubric), AGENTS.md +
  docs-index templates, and a 10-assertion offline suite.

- **`rembg-ops` skill** - transparent-PNG cutouts for flat illustration,
  sticker, and avatar art, with a deterministic fallback ladder past rembg's
  ML failure modes so batch jobs degrade predictably on non-photographic input.

- **Context-aware statusline template** - `templates/settings.json` ships a
  statusline; `install.ps1` wires it merge-if-absent, opt-in via flag.

- **`CONTRIBUTING.md`** - issue-first for non-trivial PRs, Conventional
  Commits, the `just check` gate, and the no-translations policy (fast-moving
  docs make committed translations stale within days).

### Changed

- **`sqlite-ops`** — new `references/d1-production-patterns.md`: three
  incident-derived Cloudflare D1 patterns (symptom → why → procedure) mined from
  a production multi-tenant Worker. (1) `wrangler d1 migrations apply --remote`
  can time out yet still apply — verify remote schema state read-only before
  re-running; (2) `.batch()` rolls back on SQL error but a scoped
  UPDATE/DELETE matching 0 rows is NOT an error — check `meta.changes`,
  post-verify, compensate; treat 0 changes as 403/conflict, never success;
  (3) read replication via the Sessions API as opt-in-to-replica — default
  `first-primary`, replica only for allowlisted display-only GETs, bookmark
  cookie for read-your-writes, so a misclassified route degrades to slower,
  never staler. Cross-linked from `d1-edge.md` (batching, Sessions API, deploy
  gate) and `migration-patterns.md`; indexed in SKILL.md with two new gotcha
  rows; the reference-wiring test now gates the new file.

- **`typescript-ops`: TS 7 native-compiler reference**
  (`references/ts7-native-compiler.md`) - fresh adoption knowledge for the
  Go-native `typescript@7` (stable since 2026-07-08): the no-JS-API break
  (`require('typescript')` throws MODULE_NOT_FOUND on 7.0.x; AST-free /
  alt-parser / alias workarounds), the dual-install `tsc` bin ambiguity
  (explicit compiler paths while a `typescript5` fallback alias exists),
  the embedded-language ecosystem lockout until 7.1+ (vue-tsc, svelte-check,
  Astro, MDX pinned to TS 6), and a measured 12.1x production adoption with
  a go/no-go checklist. Point-in-time sections are marked verify-on-apply.
  SKILL.md gains a TS 7 section, the facts catalog moves typescript's
  documented major 6 -> 7, and the skill's staleness verifier is now wired
  into `tests/check-resources.sh` (offline, PR CI) and `freshness.yml`
  (live) - it previously ran only in the skill's own suite.

- **`auth-ops` skill: two new references.** `references/cloudflare-access.md`
  — identity-aware proxies worked through Cloudflare Access: app/policy
  anatomy (team domain, per-hostname AUD tags, IdP vs one-time-PIN policies),
  origin-side `Cf-Access-Jwt-Assertion` verification with jose (cached JWKS,
  kid-triggered refetch), the closed-origin trust precondition
  (`workers_dev = false` generalized to any IAP), fail-closed identity → user
  → scope layering, Service Auth/Bypass for bearer-token machine routes, and
  the local-dev tunnel-or-doubly-gated-stub problem. `references/better-auth.md`
  — the Better Auth TypeScript library at the architectural level (explicit
  verify-against-current-docs note): server instance + client pairing, database
  adapters and CLI schema generation, DB-backed sessions with cookie caching,
  email/password + social providers, passkey/2FA/organization plugins, Hono
  and framework mounting, and choosing it vs hand-rolled vs a hosted IdP.
  Facts verified against live Cloudflare docs and better-auth.com (2026-08):
  Access token claims incl. the ~1KB `custom`-claim trim, service-token
  `common_name` verification, `/cdn-cgi/access/logout`, the SPA
  302-to-IdP/CORS trap, and Better Auth's session options
  (`expiresIn`/`updateAge`/`cookieCache`), plugin catalog (incl. sso/scim),
  and migration guides. Frontmatter triggers extended (cloudflare access,
  zero trust, identity-aware proxy, AUD tag, service auth, better auth),
  the decision tree and body gain an IAP branch + quick reference, and
  cloudflare-ops cross-points to the new Access reference.

- **fleet-ops landing wave** - session-aware landing gate with a
  self-ownership exemption, `MAIN` role for the integration checkout,
  `fleet prune` for stale worktree housekeeping, config now reaching the
  script, a higher session-cache TTL, and refusal to land when the test gate
  is unarmed rather than passing vacuously.

- **fleet-worker default model** - GLM-5.2 -> GLM-5.3 (verified live
  2026-08-14).

### Removed

- **`fleetflow` skill extracted to its own repo**
  ([github.com/0xDarkMatter/fleetflow](https://github.com/0xDarkMatter/fleetflow)) with
  full history via `git subtree split` (36+ commits) — an app with a live
  service (the machine-wide dashboard at `https://fleetflow.lab`), its own
  server (`ff-serve.py` + `ff-aggregate.py` + `ff-archive.sh`, recovered from
  the authoring session's transcript after the 2026-08-01 installer incident
  destroyed the unversioned machine-local copies), and a growing surface is a
  product, not a skill resource (the iso-studio rule). Still invocable as
  `/fleetflow`: `~/.claude/skills/fleetflow` is now a junction to the repo,
  and the `fleetflow` Process Compose service runs from the repo directly.
  Skill count 103 → 102. The never-released "Added" entry for fleetflow that
  previously sat in this section travels with the extraction — its narrative
  lives in the new repo's README and git history.

### Fixed

- **Output styles** - frontmatter `name:` now matches each filename in all
  13 styles. `outputStyle` resolves case-sensitively against `name:` and fails
  silently on mismatch, so every capitalised name made the documented setting
  value a no-op; a validate.sh gate now blocks the drift returning.

## [3.6.0] - 2026-07-04

### Added
- **`svg-brand-tint-ops` skill** - zero-dependency in-browser SVG studio.
  Recolour any SVG to a brand palette via a token-driven tri-tone
  (`feColorMatrix` desaturate → `feComponentTransfer` grey-ramp remap →
  theme-aware CSS-filter bake), plus a from-scratch raster vectoriser
  (PNG → SVG): a Potrace-paper geometry stage (tolerance-tube straightness,
  penalty-DP optimal polygon, sub-pixel vertex adjustment, alphamax corners —
  reimplemented from Selinger 2003, no GPL code) over soft-field marching
  squares with alpha-aware palette handling (matte de-blending, anti-alias
  fringe cull, blend-veto). B&W / posterised / colour trace modes, a
  photographic filter stack, curated Google Fonts on SVG `<text>`, element
  hover-inspect, before/after split, palette-from-image, and SVG/PNG export.
  Ships a ~90-line dependency-free static server (`scripts/server.mjs`), a
  headless trace CLI (`scripts/trace.mjs`) sharing one canonical engine with
  the browser tool (`assets/trace-core.mjs`), a colour-math + trace + theme
  reference, and a 22-assertion offline test suite.

## [3.5.0] - 2026-07-03

### Added
- **`isometric-ops` skill** - creation, refinement, composition, and export of
  isometric illustrative assets for websites and games. 14 reference files carry
  the exact projection math (true isometric 30° vs 2:1 dimetric 26.565° vs
  pixel-neat 1:2 — with every constant derived and machine-checked), coordinate
  transforms + y-sort depth doctrine, the tile-spec discipline that prevents
  misaligned tilesets, SVG/CSS/three.js generation routes, pixel-art (Aseprite)
  workflow, dual Blender ortho rigs (60° dimetric vs 54.736° true iso — a
  distinction most tutorials gloss), engine tilemaps (Godot 4 / Unity / Phaser 3),
  the AI pipeline (Recraft/Midjourney/Flux+LoRA with ControlNet depth/MLSD
  structure control, upscale + vectorization ladders), asset sourcing with
  AI-training-clause licence discipline, and a curated prompt library. Four
  Resource-Protocol scripts: `iso-math.py` (constants, transforms, SVG grid
  generator, per-tool transform recipes), `tile-validate.py` (AI-tile QA gate:
  halo/bleed/anchor/palette), `sheet-pack.py` (spritesheet + JSON atlas), and a
  `check-iso-facts.py` §7 staleness verifier (`--offline` gates PR CI on the
  canonical constants; `--live` resolves cited npm packages weekly). The
  companion **iso-studio** app — a zero-dependency browser scene composer
  (snap-to-grid staging, footprint-aware y-sort, control palettes,
  PNG/SVG/scene-JSON export, and blockout-to-ControlNet depth/lineart export)
  — was built alongside and immediately extracted to its own repository
  (github.com/0xDarkMatter/iso-studio) because an app with a roadmap and an
  asset library is a product, not a skill resource; the skill routes to it via
  `references/iso-studio.md`. Built by a file-partitioned Opus/Sonnet agent
  workflow with per-file adversarial review against a pinned-constants build
  brief.

## [3.4.0] - 2026-06-23

### Added
- **`r-ops` skill** - the set's first data-science skill: a tidyverse-first,
  current-best-practice reference for modern R (2024+). `SKILL.md` routes an
  import → tidy → transform → visualize → model → communicate workflow across
  9 reference files (~115 KB): tidyverse-core, import-io, strings-dates-factors,
  visualization, iteration-functional, modeling-stats, data-table, time-series,
  workflow-tooling. Leads with current idioms (native `|>`, dplyr `.by=`, the
  `\(x)` lambda, `across()`, `list_rbind`, `slice_*`, tidymodels, tsibble/fable,
  Quarto + renv); names base R and `data.table` where they win. Ships a
  43-assertion offline self-test and a `check-r-facts.py` §7 staleness verifier:
  `--offline` (PR CI) asserts every CRAN package in `assets/r-packages.json` is
  still named in the prose and the currency note carries a year; `--live`
  (weekly freshness, never blocks a PR) resolves each package on CRAN, exit 10
  if one is archived/removed, exit 7 if CRAN is unreachable. Salvaged and
  freshened from the stale stacked PR #6 (which also duplicated the
  already-shipped supply-chain-defense); re-landed clean off current `main`.

## [3.3.0] - 2026-06-22

### Added
- **`loop-ops` skill** - the *outer-loop* design discipline, twin to `iterate` (the inner
  loop). Where `iterate` drives one metric in one session, `loop-ops` is the orchestration
  layer above it: how to design, scaffold, cost, and safely run scheduled
  discover→triage→implement→verify→escalate-or-land agent loops. Its spine is the
  **risk-tier ladder** (L1 report → L2 assisted → L3 unattended) mapped onto Claude Code's
  *actual* permission model — each tier a concrete permission mode, plus the
  enumerate-vs-isolate fork and the load-bearing rule that a scheduler invokes `claude -p`,
  not a session that spawns ungated children (grounded in `docs/AUTO-MODE-CLASSIFIER.md`).
  Ships a STATE/run-log/budget state spine, a 7-pattern catalog (PR watch, CI watch,
  dependency bump, changelog gen, merge hygiene, issue/daily scan), multi-loop
  coordination + kill switch, and three Resource-Protocol scripts: `loop-scaffold` (scaffold),
  `loop-check` (readiness scorer — refuses a green light on an unbounded scope, missing gate,
  or undefined escalation), and `loop-estimate` (token-$ estimate by pattern × cadence × model,
  pricing sourced from `claude-api-ops`). Composes `fleet-worker` (spawn) and `fleet-ops`
  (land); 58-assertion offline self-test. Builds on the public *loop engineering*
  discipline (Steinberger, Osmani) and the [Ralph loop](https://ghuntley.com/ralph/).
- **`docs/AUTO-MODE-CLASSIFIER.md`** - reference on Claude Code's auto-mode permission
  classifier (the two-gate model, gating categories, legitimate-authorization decision tree),
  cited by `loop-ops` as the authority for its risk-tier mapping.
- **loop-ops hardening (world-class pass)**: `loop-doctor.sh` - a live preflight
  (`--offline`/`--live`) that proves a loop will *run* (gate binary on PATH, budget fits a
  tick, permission mode achievable, L3 isolation present), complementing loop-check's
  *well-formed* check; `loop-estimate.py` is now **caching-aware** - it models the static
  run-prompt prefix as a cache entry and the TTL-vs-cadence rule (a loop slower than ~1h
  can't cache), the key loop economics lever; and a companion **`rules/loop-engineering.md`**
  carries the graduated-autonomy directive (L1→L2→L3, scheduler-not-session, escalation
  gate, kill switch + budget) into every session, not just when the skill is invoked.
  Suite now 81 assertions.
- **loop-ops depth pass** (closing every gap vs the broader loop-engineering discipline):
  pattern-aware `loop-scaffold` (seeds a near-ready,
  audit-clean config per pattern, tier-aware, with a graduation block — vs upstream's
  static seeds); a complete **worked example** `assets/examples/pr-watch/` (filled
  config + populated STATE + run prompt + run-log + a scheduler workflow with the
  kill-switch gate and `dontAsk` allowlist baked in) that CI **dogfoods**
  (`loop-check` + `loop-doctor` run on it every build) — vs upstream's 9 static starter
  dirs; a `references/failure-modes.md` catalog (11 incident-shaped failures, each mapped
  to the control that catches it); connector/MCP least-privilege scoping + the auto-merge
  guard in `references/risk-tiers.md`; and an honest "why Claude Code-specific, not a
  multi-tool matrix" note. 92-assertion suite.
- **loop-ops native-first, runner-agnostic scheduling**: the cadence layer now leads with
  Claude Code's own primitives — `/loop` (in-session), **Desktop scheduled tasks** (local,
  unattended), `/schedule` cloud routines (with the load-bearing *fresh-clone, no-local-files*
  caveat surfaced), and `/goal` as the native completion gate — with `loop-scaffold` scaffolding
  an executable runner-agnostic `loop-run.sh` for external schedulers (cron / Task Scheduler /
  systemd / process-compose) and GitHub Actions demoted to one optional path. No GitHub
  Actions dependency anywhere. 96-assertion suite.
- **pattern catalog v2 (morphology + event-driven + new archetypes)**: patterns are now a
  generative **morphology** — `trigger` (cadence / **event** via a Channel / `goal`) ×
  `posture` (L1/L2/L3) × `locus` (connector→cloud / local→desktop) — not a flat list, so
  any point in the space composes. Adds the **event-driven trigger** (Channels: a CI/error/
  deploy webhook pushes the tick in — cheaper + faster than polling) and six archetypes
  beyond the GitHub-CI slice: `metric-chase` (drive a metric via `iterate`),
  `regression-watch` (benchmark/eval diff), `digest` (connector-only cloud routine for
  email/Asana), `backfill` (run-to-completion via `/goal`), `monitor` (event-driven
  triage), `freshness` (doc/dep drift). `loop-scaffold` seeds all 13, the cost model knows
  them, each carries its dominant failure mode + cost profile. 109-assertion suite.

## [3.2.0] - 2026-06-22

### Added
- **`fleet-worker` skill** - delegate tool-using, multi-step agent tasks to a cheaper
  headless Claude Code worker on a cheaper model — Anthropic Sonnet/Haiku, or a
  non-Anthropic endpoint (GLM via z.ai by default; any
  Anthropic-compatible endpoint via `ANTHROPIC_BASE_URL`). Each worker is a real
  `claude -p` carrying Claude Code's full tool harness but a "grunt" brain, isolated
  in its own git worktree + `CLAUDE_CONFIG_DIR` (the load-bearing auth-isolation
  finding - without it a host subscription token leaks to the endpoint and 401s). An
  Opus orchestrator fans workers out in parallel, gates raw results with
  `fleet-collect.sh` (the `is_error`-not-`subtype` footgun, encoded), and hands the
  winning branches to `fleet-ops` for test-gated landing - fleet-worker is the spawn
  layer fleet-ops disowns. Ships bash + PowerShell launchers, `fleet-doctor.sh`
  (offline structural / `--live` endpoint staleness verifier + the oauth-trap
  preflight), a sanitized design spec, the fleet-ops handoff recipes, and a
  34-assertion offline self-test. Provider-agnostic framing; carries a "know your
  terms" note (custom endpoints are documented Claude Code config; keep the
  orchestrator interactive or on an API key per Anthropic's automated-access terms).

## [3.1.0] - 2026-06-17

### Added
- **`mapbox-ops` skill** - advanced Mapbox GL JS toolkit for the web (v3, not the
  native SDKs): custom markers, thematic dataviz, 3D/terrain, cinematic camera, style
  composition, expressions, performance, and hard-won gotchas across 14 reference files.
  Ships a headless-Playwright map verifier (`screenshot_map.py` - asserts a marker
  projects to its lng/lat) and a stdlib-only `check-mapbox-facts.py` §7 staleness
  verifier: offline asserts the v3 Standard config enums, terrain tileset IDs, and
  weather/camera version gates stay internally consistent; live resolves the third-party
  style URLs and flags a GL JS major bump past v3. 37-assertion offline self-test.
- **`pypi-ops` skill** - publish Python packages to PyPI via OIDC Trusted Publishing
  with PEP 740 attestations (`gh-action-pypi-publish`), not stored API tokens. Covers
  first-publish pending-publisher setup, the invalid-publisher / already-exists failure
  ladder, TestPyPI dry runs, release-environment approval gates, local `uv publish` /
  `twine`, and a stale-OIDC-federation audit (the Mini Shai-Hulud publish-token vector).
- **`docs/SKILL-CREATION-PROTOCOL.md`** - the canonical "how to build a claude-mods
  skill" sequencing doc (warranted? → frontmatter → body → resources → tests → repo
  wiring → ship). Cites rather than restates the layer-owning docs (skill-creator,
  SKILL-SUBAGENT-REFERENCE, naming-conventions, SKILL-RESOURCE-PROTOCOL) and carries a
  precedence table for when they disagree. `skill-agent-updates.md` now routes here first.

### Changed (terminal output)
- **Terminal design system promoted from experimental to the standard** for claude-mods
  shell scripts (`docs/TERMINAL-DESIGN.md`), with the **enclosing panel as the default
  grammar**. The `github-ops` audit family (`repo-scorecard.sh`,
  `check-security-posture.sh`, `check-issues.sh`) now sources `skills/_lib/term.sh` and
  wraps its human output in the full `term_panel_open … term_panel_close` frame — brand
  header, `│` body rail, `term_section` sub-headers, colored `term_mark` rows, a score
  pip-bar, and a footer health indicator — matching the fleet-ops look. The `--json`/data
  product on stdout stays plain (stream separation preserved; verified zero ANSI on
  stdout). Every glyph falls back to ASCII under `TERM_ASCII=1` (a full scorecard renders
  pure-ASCII), and color follows the stderr TTY so piping `--json | jq` keeps framing colored.
- **`term.sh` additions**: `term_init` takes an optional fd (`term_init 2`) so
  stream-separated tools detect color on the stream the human actually sees; new
  `term_panel_line` (generic rail body-row, the open-ended counterpart to the
  branch-shaped `term_leaf_line`), `term_mark <ok|bad|warn|skip|na|unknown>` checklist
  primitive, a `TERM_ARROW` pointer glyph, and `github-ops`/`audit`/`supply-chain`/`net-ops`
  brand glyphs — all with registered ASCII proxies. github-ops test suite gained 6
  assertions (source-check + ASCII-fallback purity across panel + checklist primitives);
  40/40 offline.

### Fixed (docs)
- **`SKILL-SUBAGENT-REFERENCE.md` was self-contradictory and misleading** (surfaced by
  external PR #12): it declared "no other top-level keys are permitted" and its
  validation awk flagged `when_to_use`/`argument-hint`/`effort` as violations — yet those
  are documented *Claude Code* top-level fields the repo uses deliberately. Rewrote it to
  document **two layers** (the portable Agent Skills six-field minimum vs Claude Code's
  top-level superset), with a referenced field table, the precedence rule (Claude Code is
  our target → superset fields stay top-level), and an explicit warning that burying them
  under `metadata` *disables* them. Validation snippet now allowlists the superset and
  defers to `claude plugin validate`.

### Changed (docs review)
- Refreshed `WORKFLOWS.md` with a v3.0 orientation banner (skills-first; subagents are
  isolation/worker-only); fixed `naming-conventions.md` frontmatter example (metadata
  block, not top-level arrays); dated `RESERVED-COMMANDS.md`; noted `anthropic-skills-guide.md`
  as a vendored reference pointing at the creation protocol.
- Archived completed-migration docs to `docs/archive/`: `AGENT-SKILLS-COMPLIANCE-BRIEF.md`
  (spec migration done, CI-enforced) and `COMMAND-SKILL-PATTERN.md` (command→skill
  conversion done). docs/ top level is now 8 load-bearing docs + `archive/` + `references/`.

### Added
- **github-ops `repo-scorecard.sh`** (the audit capstone) - one read-only command
  for a scored repo-health report, fleet-aware. **Orchestrates** the existing
  auditors (`check-security-posture.sh`, `check-issues.sh`) rather than
  re-implementing them, and rolls five dimensions — security (w35), metadata
  (w25), release-consistency (w15), open-issues (w15), latest-Actions-run (w10) —
  into a 0–100 score + A–F grade with the top-3 fixes per repo. `--org` sweeps
  every non-archived repo into a matrix + roll-up (avg/median, worst repos, fleet
  open-alert total); `--min-score N` is a CI gate (exit 10 below N). An unreadable
  dimension scores zero ("n/a"), never a false-healthy. Read-only (CI-asserted);
  +15 test assertions (34 total). Now the headline of github-ops `audit` mode.
- **github-ops security-posture auditor** - `scripts/check-security-posture.sh`:
  read-only audit of a repo's GitHub security settings (Dependabot alerts +
  security updates, secret scanning + push protection, code scanning, private
  vulnerability reporting, SECURITY.md, default-branch protection). Three things
  make it more than a toggle-checker: **visibility-aware severity** (public-repo
  scanning gaps are findings; private-without-GHAS is a note, not a nag), **the
  exposure layer** (where a scanner is enabled it fetches open-alert counts + max
  severity — the real signal), and an **`--org` fleet sweep** that audits every
  non-archived repo you own in one pass. Emits the exact enable commands but never
  applies them (a CI-asserted read-only guarantee). Ships `assets/SECURITY.md.template`;
  wired into `audit` mode; +13 offline test assertions (19 total). Exit 10 on
  gaps/open-alerts, 7 when unavailable.
- **github-ops open-issue awareness** - `scripts/check-issues.sh` surfaces open
  issues you may not have seen (externally-authored + stale), read-only via
  `gh issue list`. Wired into the pre-push gate (`push-gate/preflight.sh`) as a
  post-gate **advisory** step: every push to a GitHub remote now flags unseen
  external/stale issues for that repo. Timeout-bounded, never changes the gate
  verdict, silent when gh is absent/unauthed or the remote isn't GitHub. Exit 10
  = issues to look at, 7 = unavailable (advisory). github-ops gains a 6-assertion
  offline test suite.
- **`okf-ops` skill** - assess, validate, and adopt the Open Knowledge Format
  (OKF) across markdown+frontmatter knowledge bases. `assess-okf.py` (read-only)
  scans a doc tree for OKF-readiness — frontmatter coverage, `type` presence, a
  key/value histogram, and a readiness % — so you can find good adoption
  candidates among many repos; `check-okf.py` validates a bundle for conformance
  (hard rules only, honouring OKF's permissive-consumption contract; `--strict`
  for CI gating). Honest scope baked in: OKF is a v0.1 draft, adopt per-repo not
  blanket. Both tools built to the Skill Resource Protocol; OKF format reference +
  copy-ready concept template; 10-assertion offline self-test.
- **`adr-ops` skill** - Architecture Decision Records as a cross-project workflow,
  generalized from a mature in-house ADR protocol: when-to-write / when-NOT
  decision rule, the canonical format (BLUF-first `## Decision`, fixed section
  order, frontmatter field set), the proposed→accepted→superseded/deprecated
  lifecycle, and append-only supersession discipline. Five tools to the Skill
  Resource Protocol:
  - `adr-init.sh` - bootstrap ADRs in a repo adopting them cold (dir +
    lint-clean ADR-001 + generated README)
  - `adr-new.sh` - scaffold the next sequential ADR (atomic, no-clobber,
    `--apply-supersede` flips the superseded record's frontmatter)
  - `adr-index.sh` - read-only index table from frontmatter; `--output` writes
    a generated Markdown index
  - `adr-touching.py` - query the `touches:` discovery surface ("what ADRs
    govern this path before I change it?"); exit 10 when a governing ADR exists,
    a usable pre-edit/CI guard
  - `adr-lint.py` - validates required fields, status enum, numbering, section
    order, cross-file supersession bidirectionality, lifecycle consistency
    (status vs `superseded-by`), and stale-`touches` paths
  Includes a CI-integration section (gate `adr-lint --strict` on exit 10).
  72-assertion offline self-test.

## [3.0.0] - 2026-06-10

### Added (media stack)
- **`ytdlp-ops` skill** - yt-dlp as the media ACQUISITION layer feeding
  ffmpeg-ops: format selection doctrine (`-S` sort over `-f` filters, codec
  targeting that avoids post-download transcodes), `--download-sections`
  clip-at-download, audio-only STT extraction (`-x --audio-format opus` =
  stream copy), playlist + `--download-archive` incremental channel syncs
  (`--break-on-existing --lazy-playlist` cron pattern), cookies/auth
  (`--cookies-from-browser`, Chrome 127+ Windows caveat, ban avoidance),
  rate limiting/politeness, SponsorBlock mark-vs-remove, output-template
  conventions (`[%(id)s]`, byte-safe `.100B` truncation), subtitles-as-cheap-
  transcripts, remux-vs-recode doctrine, livestream/premiere capture
  (`--live-from-start`, `--wait-for-video`), batch dry-runs (`--print
  filename`), a beyond-YouTube note, and a failure-triage ladder (the
  nsig/403/429/geo classes incl. TLS-fingerprint blocks → `--impersonate`,
  and the EJS class: missing formats from no JS runtime → deno default /
  `--js-runtimes node` opt-in, surfaced by the verifier as a warning;
  "outdated yt-dlp" is the diagnosis for most). Completes the acquire →
  process chain with ffmpeg-ops. Ships a §7 staleness
  verifier (`check-ytdlp-version.sh`: `--offline` structural in PR CI;
  `--live` = installed version >60 days behind the latest GitHub release,
  a documented core flag vanished from `yt-dlp --help`, or smoke-extraction
  failure → exit 10, network unreachable → exit 7 advisory; wired into
  `tests/check-resources.sh` + `freshness.yml`). 6 references, 1 date-stamped
  preset asset, 28-assertion offline self-test (age logic exercised via test
  seams - no network in tests).
- **`ffmpeg-ops` skill** - probe-first ffmpeg/ffprobe operations: ~30-command
  cookbook with footgun table (seek/keyframe semantics, `yuv420p`+`faststart`,
  quoting, VFR), EDL-driven editing (edit-as-code: schema asset +
  `cut-from-edl.py`, dry-run by default), `.cube` LUT grading with
  human-picks-the-grade chooser (`gen-luts.py`), STT/Whisper prep + the
  transcript-JSON contract, silence/scene segmentation (`detect-segments.py`),
  VMAF/SSIM quality gates (`quality-compare.py`), two-pass loudnorm automation,
  hw-encoder proof-encoding (`capability-scan.sh` - listed ≠ working), chapter
  authoring from scene/silence detection (`make-chapters.py` - ffmetadata mux /
  YouTube description / WebVTT), probe `--doctor` triage (each hazard - VFR,
  HDR transfer, rotation, interlacing, non-yuv420p, moov-at-EOF - paired with
  its exact fix command, exit 10), target-size compression
  (`smart-compress.py` - computed two-pass bitrate, auto audio/downscale,
  size-verified), scrub-preview sprites + WebVTT thumbnail track
  (`make-sprites.py`), an error-decoder reference (cryptic message → cause →
  fix), and a §7 staleness verifier (`verify-commands.sh`, wired into PR CI +
  freshness). Color grading is a first-class wing: a ~40-recipe look catalog
  (film stocks incl. CineStill halation as a verified composite, signature
  movie grades, era/genre moods, Sin City `colorhold`) with per-look scope
  checks and failure modes, an 18-variant mono/duo/tritone tone-map family
  (chroma = stop distance from the grey axis), the Hald-CLUT
  grade-anywhere→LUT workflow, a scope-matching ladder with its governing
  rule (transfer the chroma fingerprint globally; match key per scene-type,
  never the global mean) and a real-footage worked extraction (`grimdark`),
  plus a skin-tone equity caveat verified on the Kodak test portraits.
  `gen-luts.py` carries 32 parametric looks (channel-mix + 2/3-stop gradient
  maps). 19 references, 3 assets, 107-assertion self-test with
  lavfi-synthesized fixtures (no binary fixtures in repo).

### Fixed (media stack)
- **`ffmpeg-ops/cut-from-edl.py`** (found by real-media E2E):
  the output directory was created *after* ffmpeg opened the temp output, so
  any `-o` into a not-yet-existing directory died with a cryptic
  "Error opening output files"; and CLI `-o` resolved against the EDL's
  directory instead of the CWD (`-o work/final.mp4` with the EDL in `work/`
  silently meant `work/work/final.mp4`). `-o` is now CWD-relative (the EDL's
  own `output` field stays EDL-relative per the schema), and the destination
  dir is created before the concat runs.


### Added (skill resource protocol)
- **`docs/SKILL-RESOURCE-PROTOCOL.md`** - the build standard for skill `scripts/`,
  `assets/`, and `references/`: stream separation, semantic exit codes, `--help`
  with EXAMPLES, first-comment-block contract, `--json` envelopes, agent safety,
  the resource-scaffold checklist, and the **staleness-verifier pattern** (an
  `--offline` structural check that gates PR CI plus a `--live` drift check that
  runs scheduled, never blocking a PR on a network blip)
- Four verifier/scanner scripts built to the protocol:
  `claude-api-ops/check-model-table.py` (model+pricing table drift),
  `terraform-ops/check-action-refs.sh` (GitHub Action `uses:` refs resolve —
  catches the exact `trivy-action` tag bug from v3.0),
  `claude-code-ops/validate-hooks-json.py` (lint a hooks.json against the
  30-event catalog), `playwright-ops/triage-flakes.py` (rank flaky tests from a
  JSON report). Plus assets: `agentic-loop.py`, `output-schema.json`,
  `hooks.json.template`
- CI: `tests/check-resources.sh` runs the offline verifiers in PR CI;
  `.github/workflows/freshness.yml` runs the live drift checks weekly (advisory)

### Removed
- **20 expert agents** deprecated as part of the skills-first restructure
  (23 → 3 agents):
  - 11 language/framework experts → their `-ops` skill twins (python,
    typescript, javascript, go, rust, react, vue, astro, laravel, sql, postgres)
  - cypress-expert → `cypress-ops`; cloudflare-expert + wrangler-expert →
    `cloudflare-ops`; bash-expert → `bash-ops`; craftcms-expert → `craftcms-ops`;
    payloadcms-expert → `payloadcms-ops`; asus-router-expert → `asus-router-ops`
  - claude-architect → folded into `claude-code-ops`; aws-fargate-ecs-expert →
    folded into `container-orchestration`
  Per Anthropic's guidance, knowledge belongs in skills (progressive disclosure,
  single source of truth); subagents are reserved for context isolation. The
  only agents that remain are pure isolation/worker roles: `git-agent`,
  `firecrawl-expert`, `project-organizer`. Dispatching skills route
  `general-purpose` agents with skill preloading.
- `claude-code-debug`, `claude-code-headless`, `claude-code-hooks` skills -
  merged into `claude-code-ops` (content was written against Claude Code
  ~2.0; the stale `$TOOL_INPUT` hook contract is gone, stdin JSON is current)

### Added
- **`claude-api-ops` skill** - building ON Claude: Messages API, tool use,
  prompt caching, structured outputs (`output_config.format`), batches,
  extended thinking, model selection, Agent SDK (Python + TypeScript)
- **`playwright-ops` skill** - e2e testing: selector hierarchy, fixtures/POM,
  network mocking, auth storageState, CI sharding, flake hunting, config template
- **`terraform-ops` skill** - Terraform/OpenTofu IaC: state management,
  module patterns, OIDC CI/CD workflow template, drift detection, write-only
  secrets, native `terraform test`
- **`claude-code-ops` skill** - merges + refreshes claude-code-debug,
  claude-code-headless, claude-code-hooks against current docs: 30-event hook
  catalog with JSON contracts, current skill frontmatter spec, headless/CLI
  reference, extension debugging decision trees (+ extension-architecture from
  claude-architect)
- **`cypress-ops`, `cloudflare-ops`, `bash-ops` skills** - converted from the
  cypress/cloudflare/wrangler/bash agents and refreshed against current docs
  (Cypress `data-test`/Test Replay/cy.session; wrangler `deploy` not `publish`,
  jsonc config, Workers static assets; defensive bash to the resource protocol)
- **`craftcms-ops`, `payloadcms-ops`, `asus-router-ops` skills** - converted
  from the niche CMS/router agents and refreshed against current docs (Craft 5
  Matrix-as-entries; Payload 3 Next.js-native + Local API; Asuswrt-Merlin
  hardening + WireGuard)
- **Live security guard hooks**: `config-change-guard.sh` (ConfigChange event -
  scans edited Claude settings files for worm-persistence IOCs the moment
  they're written, reusing integrity-audit patterns) and `worktree-guard.sh`
  (PreToolUse - mechanically enforces `rules/worktree-boundaries.md`)
- **Plugin hook auto-wiring** (`hooks/hooks.json`) - plugin installs get the
  security-advisory hook set (pre-install-scan, manifest-dep-scan,
  session-start unicode scan, config-change guard, worktree guard) with zero
  hand-wiring; formatting/lint hooks stay opt-in examples
- **`fleet track`** command - register natively-spawned branches as fleet lanes
- New frontmatter on high-traffic skills: `when_to_use` (10 skills),
  `argument-hint` (iterate/review/testgen/explain), `effort: high`
  (iterate/review)
- README "Skill Description Budget" guidance - /doctor overflow check,
  `skillOverrides`, 1,536-char per-skill cap
- CI: doc-drift gate (`tests/doc-drift.sh`) - docs must match disk
- CI: skill behavioural test suites (`tests/run-skill-tests.sh`)

### Fixed
- `fleet.sh` `ensure_fleet_dir` returned 1 under `set -e` on every invocation
  after the first, silently killing post-init commands
- fleet-ops e2e suite asserted a worktree path `fleet.sh` no longer uses
  (now 29/29 against real behaviour)

### Changed
- **fleet-ops v2** - repositioned as landing discipline (queue, test gate,
  pre-land scrub, one-shot revert) on top of native agent teams / background
  agents, which now own the spawning half; no longer EXPERIMENTAL except the
  daemon
- **/save + /sync repositioned** - native auto-memory covers single-machine
  context; these commands' value is portable state: task restore,
  git-trackable, team-shareable, cross-machine
- supply-chain-defense description trimmed under the 1,536-char listing cap
- README/AGENTS.md/PLAN.md reconciled with actual inventory; ghost references
  removed (`rules/thinking.md`, `docs/DASH.md`)
- `tests/skills/functional/git-workflow.*` renamed to `git-cli-tools.*`

## [2.10.1] - 2026-05-29

### Fixed
- Plugin + marketplace manifests made valid against the official schema;
  `claude plugin validate` added as a CI gate (#4)

## [2.10.0] - 2026-05-25

### Added
- `prompt-injection-defense` skill - instruction-integrity defense: hidden-Unicode
  scanner (bidi/Trojan Source, tag-block smuggling, zero-width), byte-faithful
  sanitizer, SessionStart + git pre-commit hooks, `rules/prompt-injection.md`

## [2.9.0] - 2026-05-25

### Added
- `supply-chain-defense` skill - behavioural-first dependency security:
  Socket.dev integration (free CLI + zero-auth depscore MCP), exposure-check
  across 6 ecosystems + editor extensions, integrity-audit for worm persistence,
  7-day release cooldown, install + manifest advisory hooks,
  `rules/supply-chain.md`, 42-assertion offline test suite

## [2.8.0] - 2026-05-18

### Added
- `mac-ops` skill finalized - macOS workstation diagnostics, peer to
  `windows-ops`: 23 scripts + 11 references (TCC privacy, wake reasons,
  Spotlight, APFS storage pressure)

## [2.7.0] - [2.7.8] - 2026-05-17 to 2026-05-18

### Added
- `mac-ops` incremental build-up: kext/firewall/keychain/bluetooth/font audits,
  brew-health, sysdiagnose-helper, quickrun consolidator, worked examples

## [2.6.0] - 2026-05-15

### Added
- `windows-ops` skill - Windows workstation diagnostics: health-audit panel,
  crash-triage (Event 41 BugCheck decoding), recover-clone for dying drives

## [2.5.0] - 2026-05-14

### Added
- `net-ops` skill - cross-platform network troubleshooting ladder (link → app),
  IPv6 classifier, MTU/PMTU, DoH detection, `--watch`/`--json`/`--redact`
- `portless-ops` skill - local-dev HTTPS proxy operations for Vercel Labs portless
- `process-compose-ops` skill - Process Compose supervisor operations

### Fixed
- `summon` + `fleet-ops` registered in plugin manifest (were committed but unindexed)

### Removed
- `/canvas` command + `canvas-tui` package - experimental, Warp-specific, unused;
  removes the only npm runtime-dep surface

## [2.4.12] - 2026-05-05

### Fixed
- `install.sh` made cross-platform (Linux/macOS/Windows Git Bash)

## [2.4.11] - 2026-05-02

### Added
- `summon` skill - transfer Claude Desktop Code-tab sessions between accounts

## [2.4.10] - 2026-04-29

### Changed
- `github-ops` Recent Updates rule sharpened: features-not-bugs criteria

## [2.4.9] - 2026-04-26

### Added
- `git-ops` hygiene checks - status.sh flags feature-branch checkouts, stale merges
- `docs/references/claude-desktop-internals.md` - Desktop session architecture map

## [2.4.7] - 2026-04-26

### Fixed
- `push-gate` first-push to new remote (gitleaks scan branches on remote-ref existence)

## [2.4.6] - 2026-04-26

### Added
- `github-ops` skill - GitHub remote operations: repo creation, releases,
  metadata, README Recent Updates convention; three modes (new/update/audit)

## [2.4.5] - 2026-04-26

### Added
- `leveldb-ops` skill - read Chromium/Electron LevelDB stores via ccl_chromium_reader

## [2.4.4] - 2026-04-25

### Changed
- `/iterate` enhancements - Batch+bisect, Until/Stagnation stop conditions,
  branch isolation, `iterate/best` tag, always-summarize-on-exit

## [2.4.3] - 2026-04-24

### Added
- Worktree-aware `git-ops` (status.sh + worktree-survey.sh)
- `push-gate` skill - pre-push secret/forbidden-file gate, no bypass
- `rules/worktree-boundaries.md`

### Fixed
- `auto-skill` suggestions persisted to pending.log, surfaced at `/sync`

## [2.4.2] - 2026-04

### Changed
- Registered push-gate, auto-skill visibility fix

## [2.4.1] - 2026-04

### Added
- 8 daemon output styles (Atlas, Coach, Harbour, Meridian, Noir, Roast, Sage,
  Scout) - 13 total

## [2.4.0] - 2026-04

### Added
- `auto-skill` skill - self-learning skill creation via PostToolUse/Stop hooks
- `pigeon` skill (renamed from agentmail) - inter-session pmail, SQLite-backed

## [2.3.1] - 2026-04

### Added
- `genart-ops` skill (1,843 lines)

### Changed
- All skills migrated to the Agent Skills specification (agentskills.io)

## [2.3.0] - 2026-03

### Added
- Orchestrator-dispatch pattern: `git-ops` + `git-agent` (replaces
  `git-workflow`), `perf-ops`, `security-ops` parallel audits
- Skill preloading for dispatched agents; `model: sonnet` for expert dispatch

## [2.2.x] - 2026-03

### Changed
- `/introspect` Session Insights; `/setperms` 74 default permissions

### Removed
- `claude-code-templates` (redundant with first-party skill-creator)

## [2.1.0] - 2026-03

### Added
- `/iterate` skill - autonomous improvement loop (Karpathy autoresearch pattern)

## [2.0.0] - 2026-03

### Added
- 22 new `-ops` skills (React, Vue, Go, Rust, TypeScript, Docker, CI/CD,
  PostgreSQL, Nginx, Auth, Monitoring, Debug, MCP, Tailwind, and more)
- cc-session CLI, 3 hooks, 5 output styles

### Changed
- All 14 `-patterns` skills renamed to `-ops`

## [1.x] - 2025-11 to 2026-02

### Added
- Initial toolkit: session continuity (`/save` + `/sync`, schema v3.1), expert
  agents, Python skill family, tech-debt scanner, modern CLI toolkit, validation
  suite

[Unreleased]: https://github.com/0xDarkMatter/claude-mods/compare/v3.10.0...HEAD
[3.10.0]: https://github.com/0xDarkMatter/claude-mods/compare/v3.9.0...v3.10.0
[3.9.0]: https://github.com/0xDarkMatter/claude-mods/compare/v3.8.0...v3.9.0
[3.8.0]: https://github.com/0xDarkMatter/claude-mods/compare/v3.7.0...v3.8.0
[3.7.0]: https://github.com/0xDarkMatter/claude-mods/compare/v3.6.0...v3.7.0
[3.6.0]: https://github.com/0xDarkMatter/claude-mods/compare/v3.5.0...v3.6.0
[3.5.0]: https://github.com/0xDarkMatter/claude-mods/compare/v3.4.0...v3.5.0
[3.4.0]: https://github.com/0xDarkMatter/claude-mods/compare/v3.3.0...v3.4.0
[3.3.0]: https://github.com/0xDarkMatter/claude-mods/compare/v3.2.0...v3.3.0
[3.2.0]: https://github.com/0xDarkMatter/claude-mods/compare/v3.1.0...v3.2.0
[3.1.0]: https://github.com/0xDarkMatter/claude-mods/compare/v3.0.0...v3.1.0
[3.0.0]: https://github.com/0xDarkMatter/claude-mods/compare/v2.10.1...v3.0.0
[2.10.1]: https://github.com/0xDarkMatter/claude-mods/compare/v2.10.0...v2.10.1
[2.10.0]: https://github.com/0xDarkMatter/claude-mods/compare/v2.9.0...v2.10.0
[2.9.0]: https://github.com/0xDarkMatter/claude-mods/compare/v2.8.0...v2.9.0
[2.8.0]: https://github.com/0xDarkMatter/claude-mods/compare/v2.7.8...v2.8.0
[2.6.0]: https://github.com/0xDarkMatter/claude-mods/compare/v2.5.0...v2.6.0
[2.5.0]: https://github.com/0xDarkMatter/claude-mods/compare/v2.4.12...v2.5.0

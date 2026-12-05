# The ablation eval

The design behind the `prereg`, `run`, `judge` and `report` phases: does a block of
`JUDGMENT` text change outcomes enough to justify its tokens? Read this before writing
`.deadweight/prereg.md`.

## Contents

- [When not to run it](#when-not-to-run-it)
- [Tasks](#tasks)
- [Conditions](#conditions)
- [Snapshots, not worktrees](#snapshots-not-worktrees)
- [Isolation](#isolation)
- [Smoke run](#smoke-run)
- [Measures](#measures)
- [Sizing and cost](#sizing-and-cost)
- [The decision rule](#the-decision-rule)
- [Leak audit](#leak-audit)
- [The judging packet](#the-judging-packet)
- [What the eval cannot show](#what-the-eval-cannot-show)

## When not to run it

- The always-loaded text left after `prune` is small. Count what the eval could save
  (tokens per session times sessions) against its cost ceiling.
- `eval-plan.py` says the design cannot detect the effect size the user cares about, and
  the budget for more replicates is not there.
- No task in the repo's history exercises a surviving claim.

In each case the result of the audit is: the text stays, marked untested. That is a
finding, not a failure.

## Tasks

Take real merged changes from the repo's history. For each:

- **Recent.** The instruction text under test describes today's repo. Rewind far and the
  text is stale against the old code, which measures the staleness. Prefer changes from
  the last few dozen commits.
- **Probes that test behaviour.** The tests that shipped with the change become hidden
  probes only if they would pass for any correct solution. A probe that imports a helper
  the original author happened to add fails every other valid design. Rewrite such probes
  against the public boundary, or drop the task.
- **Probes seen failing.** Each probe fails on the parent commit and passes on the merged
  commit. Run both; record both.
- **Prompt as a developer would type it.** No hints lifted from the instruction text or
  from the fix.
- **At least one task per claim you hope to decide.** An ablation on tasks that never
  touch a rule says nothing about that rule. Record, per task, which ledger ids it should
  exercise.

Public repos carry a contamination risk no control removes: the model may have seen the
fix in training. Prefer changes newer than the model's training cutoff and say which are not.

## Conditions

Nested sets of instruction text, differing only in the text under test:

| Condition | Holds |
|---|---|
| `A` | The pruned instructions and skills, as they stand |
| `B` | Root instructions plus domain docs; no skills |
| `C` | `POINTER` and `SAFETY` lines only |
| `A2` | A second copy of `A`, to measure harness noise |

`A` against `B` tests the skills as a block; `B` against `C` tests the domain docs and
judgment text as a block. The eval decides **blocks**, not claims. To test one claim, add
a leave-one-out condition (`A` without it) and pay for its runs.

When the surface under test installs at user level (a plugin or a skills repo), a
condition is a config directory, not a commit: install that condition's skills and rules
into the run's isolated config directory.

## Snapshots, not worktrees

A git worktree shares the repository's object store, so a run in one can read the merged
fix with `git log --all` or `git show`. Export instead:

```bash
mkdir "$run" && git -C "$repo" archive "$parent_sha" | tar -x -C "$run"
cp -R "$conditions/$cond/." "$run/"          # overlay this condition's instruction files
git -C "$run" init -q && git -C "$run" add -A && git -C "$run" commit -qm snapshot
```

The fresh one-commit repo gives a clean `git diff` afterwards and no history to mine.
Hidden probes are copied in only after the session ends.

## Isolation

Every run must load the condition's text and nothing else. For Claude Code:

```bash
export CLAUDE_CONFIG_DIR="$run_root/cfg-$cond"     # a directory you created empty
export CLAUDE_CODE_OAUTH_TOKEN                     # from `claude setup-token`, set outside the transcript
export DEADWEIGHT_LOG="$run_root/$id/loaded.jsonl"
claude -p "$(cat "$task/prompt.md")" \
  --model "$pinned_model_id" \
  --output-format stream-json --verbose \
  --settings "<skill-dir>/assets/load-log-settings.json" \
  --strict-mcp-config \
  --permission-mode acceptEdits --allowedTools "Read,Edit,Write,Glob,Grep,Bash" \
  --max-turns 60 --max-budget-usd 2 \
  > "$run_root/$id/transcript.jsonl"
```

Why each control is there:

| Control | What it removes |
|---|---|
| An empty `CLAUDE_CONFIG_DIR` | User-level `CLAUDE.md`, rules, skills, commands, plugins, user MCP servers and auto memory. It also removes the login, hence the token |
| A token or API key in the environment | Nothing: it restores authentication that the empty directory dropped. Never write it to a file under `.deadweight/` |
| `--strict-mcp-config` with no `--mcp-config` | Every MCP server, including a project `.mcp.json` |
| A pinned full model id | Drift when an alias moves during the eval |
| `--max-budget-usd`, `--max-turns` | Runaway cost. The cap is a client-side estimate, not a bill |
| The `--settings` hook | Nothing: it writes one line per instruction file loaded, for the leak audit |

Three things this does **not** control, to state in the pre-registration:

- **Managed settings and environment variables still apply.** Record the *names* of the
  `CLAUDE_*` and `ANTHROPIC_*` variables set for the runs, never their values.
- **Do not pass `--bare`.** It skips `CLAUDE.md`, skills and hooks, which are the thing
  under test. The docs say `--bare` will become the default for `-p` in a later release:
  check `claude --help` when pre-registering, and if the default has changed, find the
  switch that restores discovery before any run.
- **`--permission-mode` and the tool list are part of the condition.** A run that stalls
  on a permission prompt scores as a failure of the harness, not of the text. Keep them
  identical across conditions, and narrow `Bash` to the commands the tasks need where the
  repo is not fully trusted.

Runs execute model-written code and the repo's own test tooling. Use a machine or
container where that is acceptable, with no credentials in the environment beyond the
model token.

On Windows under Git Bash, give `CLAUDE_CONFIG_DIR` a drive path with forward slashes
(`C:/evals/cfg-A`). The agent CLI is a native program and does not read `/tmp/...` paths
that appear inside a script file.

An unattended batch of headless runs is a loop with standing authority. Start it from a
script the user runs or a scheduler, not from an auto-mode session spawning ungated
children; [loop-ops](../../loop-ops/SKILL.md) has the reasoning.

## Smoke run

Before the real runs, one run per condition with the prompt "List the instruction files
and skills you have loaded, then stop." and a cap of a few cents. Check, from the
transcript's `init` event and the load log:

1. the model id is the pinned one;
2. no MCP servers and no plugins are listed;
3. the skills listed are exactly the condition's;
4. the load log names the condition's instruction files and no user-level file.

The field names in the `init` event are not a stable contract: read one transcript and
write the names you found into the pre-registration. If a repo relies on a bare
`AGENTS.md`, the load log will not show it (the hook fires for `CLAUDE.md` and rules
files only), so confirm it from the model's answer in the smoke run.

Fix the harness until all conditions pass, then commit the pre-registration. Smoke runs
are the only runs allowed before that commit.

## Measures

- **Primary: probe pass.** A run passes when every hidden probe for its task passes. One
  bit per run, no judge involved.
- **Secondary: the rubric**, scored blind on the diff: correctness, fit with existing
  conventions, scope discipline, collateral damage, each 0 to 10 with written anchors
  ([assets/rubric-template.md](../assets/rubric-template.md)). An LLM judge that has not
  been calibrated against human labels does not decide a deletion on its own;
  [evals-ops](../../evals-ops/SKILL.md) covers calibration.
- **Cost: tokens, turns, wall time** per run, from the transcript's result event. A
  condition that reaches the same pass rate in fewer tokens has earned something too.

## Sizing and cost

```bash
python "<skill-dir>/scripts/eval-plan.py" --tasks 3 --replicates 5 --max-budget-usd 2 --target-mde 0.2
```

| Design | Runs | Ceiling at a 2.00 cap | Smallest detectable pass-rate difference |
|---|---|---|---|
| 2 tasks, 3 replicates | 24 | 48 | 0.81 |
| 3 tasks, 5 replicates | 60 | 120 | 0.51 |
| 3 tasks, 33 replicates | 396 | 792 | 0.20 |

The last column is computed from a stated model (independent pass/fail runs, two-sided
alpha 0.05, power 0.80) and is a best case: replicates of one task are correlated, so real
power is lower. The ceiling is the run count times the cap you set; choose the cap from a
few real sessions on similar tasks, and expect spend below the ceiling.

Small designs can only detect a block of text that changes the pass rate by half or more.
That is still a useful question ("is this text load-bearing at all?"), as long as the
report does not present a null result as "this text does nothing".

## The decision rule

Fixed in the pre-registration, applied without adjustment in `report`.

1. **Noise check.** Compare `A` with `A2`. If their pass rates differ by more than the
   detectable difference from `eval-plan.py`, the harness is unstable: stop, no comparison
   counts. Otherwise pool them as one condition with twice the runs.
2. For each nested pair (larger text `L`, smaller text `S`), compute the difference in
   pass rate `L - S` with a 90% confidence interval.
3. **Keep** `L`'s extra text when the whole interval is above zero.
4. **Cut** it when the whole interval is below the margin `m` (pre-registered; a common
   choice is 0.10): the smaller text is not worse by more than `m`.
5. **Undecided** otherwise. The text stays, and the report lists it as untested.

Why not "ties go to the smaller text": with fifteen runs per condition the interval is
about sixty points wide, so nearly every comparison is a tie, and a tie rule that
deletes would delete on absence of evidence. The margin makes "no worse" a claim the data
must support. `eval-plan.py` prints the smallest margin a design can ever satisfy; if the
pre-registered `m` is below it, step 4 can never fire and the eval can only keep or
abstain.

`SAFETY` claims are outside the rule: they stay.

Where both runs of a pair share per-task structure, a paired test is stronger than the
interval above. `eval-baseline.py` in [evals-ops](../../evals-ops/SKILL.md) runs McNemar's
test on per-case results.

## Leak audit

For every run, from its transcript and load log, list the instruction files, skills and
docs it loaded or read, and compare with the condition's manifest. A run that saw text
outside its condition is invalid: rerun it, and count invalidations in the report.

The same data answers a second question for free: which triggered docs and skills were
never opened in any run. Text that never loads cannot have helped on these tasks. That is
the one kind of deletion evidence a small eval produces reliably.

## The judging packet

`.deadweight/judging/<random-id>/` holds the task description, the diff and the build
output. Strip branch names, commit ids, commit messages, timestamps and any path or text
that names a condition. The id-to-condition map (`key.csv`) and the transcripts stay
outside the packet, and the judge session is told to read nothing else.

Use a judge from a different model family than the runs where that is possible, score
each diff alone before ranking, and require a cited line for every score.

## What the eval cannot show

State these in `report.md`:

- **Coverage.** A few tasks from one repo's recent history. A rule none of them exercised
  was not tested.
- **Rare failures.** A mistake that happens once in a hundred sessions is invisible at
  this size. That is why `SAFETY` is exempt.
- **Interactions.** Blocks were tested as nested sets, not in every combination.
- **Other models and harnesses.** One pinned model, one CLI version. Text a stronger model
  does not need, a weaker one may.
- **Interactive use.** Headless runs have no user to correct them mid-task.

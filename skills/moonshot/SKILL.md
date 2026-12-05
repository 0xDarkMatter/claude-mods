---
name: moonshot
description: "Chase a target set absurdly high on purpose (100x faster, half the code) so that structural change is the only way there: a measured metric, an oracle proved able to fail, approaches ordered by ceiling, a plateau rule, pauses for trade-offs. Presets: warp (speed) and halve (line count). Triggers on: moonshot, warp, halve, 10x faster, 100x faster, order of magnitude, make this radically faster, delete half the code, shrink the codebase."
argument-hint: "<warp|halve|custom target> [scope]"
effort: high
license: MIT
allowed-tools: "Read Write Edit Glob Grep Bash Agent"
metadata:
  author: claude-mods
  related-skills: "iterate, perf-ops, refactor-ops, techdebt"
---

# Moonshot

A moonshot is a target set too high for tuning to reach: 100x faster, half the code. It is
absurd on purpose, so that structural change becomes the only option. This skill is the
campaign above the improvement loop: several loops, one per structurally different
approach, under one contract. Each approach is climbed with
[iterate](../iterate/SKILL.md), which owns the modify, measure, keep-or-discard cycle.

```
/moonshot warp src/parser
/moonshot halve packages/legacy
/moonshot "cold start under 200 ms" services/api
```

## The contract

- The metric is measured, never estimated.
- The oracle (the thing that proves nothing broke) is never weakened, skipped or edited to
  get a better number. If the oracle is wrong, stop and tell the user.
- Only changes that beat the noise and pass the oracle reach the campaign branch.
- The report states the achieved number against the target, however far short it falls.
  A campaign that reaches 9x of a 100x target has a result: 9x, and why not more.

Unlike a plain iterate run, a moonshot **pauses for the user** at three points: before an
approach that changes public behaviour, an API or a dependency; before deleting anything
with unclear ownership or outside callers; and when the oracle looks wrong. "Never stop
early" applies inside one hill, not across those boundaries.

Working files live in `.moonshot/`: `plan.md` (metric, oracle, approaches), `ledger.tsv`
(one row per attempt, across all hills), `report.md`.

## Metric and oracle

Build both before changing any code, and commit oracle work separately.

- **Metric**: one command that prints one number. State what it measures and on what
  inputs. This is iterate's `Verify`.
- **Oracle**: one command that fails if behaviour changed. This is iterate's `Guard`.
  Existing tests are a starting point. Where coverage of the scope is thin, strengthen it
  first: characterisation tests, golden outputs, or a differential test against the
  current implementation. An oracle that cannot fail proves nothing, so break the code on
  purpose once and watch it go red **for the right reason**: commit first, confirm the
  break landed (`git diff --stat` names the file; an edit can exit 0 and change nothing)
  and that the oracle fails on the changed behaviour, not on a setup error. Undo it by
  the inverse edit, never by `git checkout --` over uncommitted work, and confirm green
  and `git diff --quiet`.

**Held-out inputs**, when the metric depends on inputs (a benchmark, a workload): split
them into a working set the loop sees and a held-out set it never does, and report the
final number on the held-out set. A hillclimb overfits whatever it measures. When the
metric is a property of the code itself (lines, bundle bytes), there is nothing to hold
out: say so and skip the split.

## Baseline

Run both on a clean checkout. Record the commit and the number. If the metric is noisy
(any timing is), measure the noise floor as [iterate](../iterate/SKILL.md)'s "Noisy Metrics" section describes:
at least five runs of unchanged code. Three runs are too few to tell a 10% gain from luck.
If the oracle is red, stop.

## Outer loop: pick a hill

List the structurally different approaches that could plausibly reach the target. For
each: the idea in one line, a rough ceiling (how far it could get, and why), the risk.
**Order by ceiling, not by ease.** Tuning the existing design is one entry and usually has
the lowest ceiling.

A ceiling is an estimate. Label it as one, and replace it with a measurement as early as
you can: a throwaway spike that shows the approach's best case is worth more than a
careful guess.

**Write the whole ordered list into `plan.md` before climbing the first hill.** Starting
on the first idea that comes to mind is how a campaign ends up tuning. Keep the list
short enough to act on (about five approaches) and note what you left off it and why.

Show the list to the user before starting if any approach hits a pause point above.

Parallel exploration, when the user asks for it: one git worktree per approach, each its
own branch, and keep the best. One writer per worktree.

## Inner loop: climb it

One iterate run per approach, on a branch of its own (`Branch: moonshot/<approach>`), with
`Verify` set to the metric, `Guard` to the oracle and `Stagnation` to the plateau rule.

One difference from a plain run: a structural change often gets worse before it gets
better. Commits on an approach branch may regress the metric while the new structure goes
in. The ratchet applies to what merges back to the campaign branch, not to every commit.
Say in the ledger when a hill is in that phase, and set a limit on it (a number of
commits, or a deadline) so that "it will pay off later" cannot run forever.

## The plateau rule

Stop climbing a hill when three attempts in a row each gain less than a set share of the
**remaining gap**, then merge the branch if it is ahead and take the next approach.

Measure the gap on the scale the target is stated in:

- A ratio target (100x faster) uses a log scale. From 4x toward 100x, the remaining gap is
  `log(100/4)`, and an attempt that moves 4x to 5x closes `log(5/4) / log(100/4)`, about
  7% of it. On a linear time scale, going from 50x to 100x saves 1% of the original
  time, so a linear rule would call a doubling "no progress" and quit.
- A difference target (remove 5,000 lines) uses a linear scale.

Default threshold: 5% of the remaining gap, or the figure the user gives. Do not keep
polishing a hill that has flattened.

## Stopping and the report

Stop when the target is met, when every listed approach has plateaued, when the budget is
spent, or at a pause point.

Write `.moonshot/report.md`:

- Baseline, final number on the working set, final number on the held-out set, target.
- Each approach tried, its result, why it stopped.
- What blocked the remaining gap, and what closing it would take.
- What was not verified.

Mark each number as measured or estimated.

## Preset: warp

Target: 100x faster on the named scope, or the factor the user gives.

- **Metric**: a benchmark on realistic inputs at realistic sizes. Report median and tail.
  Vet the harness before trusting it with
  [perf-ops' benchmark vetting](../perf-ops/references/benchmark-vetting.md): what
  limits it, whether errors and skipped work are counted, whether the work happened.
- **Oracle**: a differential test that runs the old and the new implementation on the
  same inputs and compares outputs, plus the existing suite. Keep the old implementation
  callable until the campaign ends.
- **Profile before listing approaches.** Do not guess where the time goes.
- **Approaches, roughly by ceiling**: not doing the work at all (caching, precomputation,
  laziness); a better algorithm or data structure; batching and removing round trips;
  changing data layout; concurrency; micro-optimisation last.

## Preset: halve

Target: remove 50% of the lines in the named scope with no behaviour change.

- **Metric**: lines of code in scope, counted by a tool that ignores blanks and comments,
  excluding generated files, vendored code and lockfiles. State the exclusions.
- **Counter-metric, in the oracle**: a line count rewards cramming. Run the repo's
  formatter before counting, and fail the oracle if formatting or lint changes. Deleting
  code counts; joining lines does not.
- **Oracle**: the test suite plus evidence of real usage (call graph, route tables,
  feature flags, logs or telemetry where available). A deletion is only as safe as the
  oracle, so add characterisation tests around anything poorly covered before deleting
  near it.
- **Approaches**: dead code and unused exports; unused dependencies; stale feature flags
  and their dead branches; duplicate implementations of one idea; abstractions with a
  single user; code a library or the platform now provides; tests that test nothing.
  Detection patterns are in [refactor-ops](../refactor-ops/SKILL.md) and
  [techdebt](../techdebt/SKILL.md).
- **Rank before deleting.** Detection tools return far more candidates than a campaign
  can check. Order them by lines removed against risk, work from the top, and record in
  the ledger where the list was cut.
- One deletion per commit. Never delete a test to shrink the count unless the code it
  tests is gone.
- Anything with unclear ownership or outside callers goes on a list for the user.

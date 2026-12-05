---
name: deadweight
description: "Audit the instruction text coding agents load (AGENTS.md, CLAUDE.md, rules, skills): count its context cost, class every claim, turn checkable rules into lints and tests, delete stale and duplicate text, ablation-test what is left, cap regrowth with a byte budget. Triggers on: context audit, instruction audit, audit AGENTS.md claims, shrink CLAUDE.md, instruction bloat, always-loaded tokens, context cost, prune rules, do these rules earn their place, ablation eval of instructions, instruction byte budget, skill descriptions not loading, dead references in AGENTS.md."
argument-hint: "<baseline|ledger|enforce|prune|prereg|run|judge|report> [repo]"
license: MIT
allowed-tools: "Read Write Edit Bash Glob Grep Agent"
metadata:
  author: claude-mods
  related-skills: "repo-doctor, evals-ops, fleet-worker"
---

# Deadweight

Every always-loaded instruction costs context on every task. Each one should either be
enforced by a machine, so the agent hears about it only when it breaks the rule, or show
that it changes outcomes. This skill audits a repo's instruction text in eight phases that
each end in a file under `.deadweight/`, so no phase relies on an earlier session's
memory. On one trial repo with a 64 KB entry doc, about a fifth of its bytes could go
without any eval.

## Hard rules

1. **Never weaken, skip or delete a test to get to green.** If a check cannot pass
   honestly, stop and report.
2. **SAFETY text is never deleted on the strength of an eval.** A handful of tasks cannot
   reveal a rare, expensive failure.
3. **Absence of evidence does not delete text.** The eval has three outcomes: keep, cut
   and undecided. Undecided text stays (see [the decision rule](#phase-prereg)).
4. **One session never both builds the eval conditions and judges them.** Run `judge` in a
   fresh session that reads only the judging packet.
5. **Human-facing docs are out of scope for deletion**: README, onboarding, public API docs.
6. **Report what you could not determine instead of guessing**, and mark every number as
   measured, computed from a stated model, or estimated.
7. **Size the eval before proposing it.** Most repos should run `baseline` to `prune` and
   stop: those four phases need no model runs, and the eval costs more than a small
   instruction set can save.

## Phases

| Phase | Writes | Changes the repo | Needs |
|---|---|---|---|
| `baseline` | `baseline.md` | no | - |
| `ledger` | `ledger.csv` | no | baseline |
| `enforce` | checks, one commit per claim | yes, on a branch | ledger |
| `prune` | deletions, budget check | yes, same branch | enforce |
| `prereg` | `prereg.md`, `rubric.md` | commits the design only | prune |
| `run` | `runs/`, `judging/`, `key.csv` | no (runs in snapshots) | prereg, user go-ahead on cost |
| `judge` | `scores.csv` | no | judging packet only |
| `report` | `report.md`, a PR | yes | all of the above |

With no phase given, read `.deadweight/` and continue from the first phase whose output
file is missing. Run each phase in a fresh session.

Boundary: [repo-doctor](../repo-doctor/SKILL.md) scores a repo and writes or repairs its
entry doc; this skill decides, claim by claim, what instruction text should exist at all.
Eval machinery (judge calibration, noise floors) is [evals-ops](../evals-ops/SKILL.md);
headless isolation is the pattern [fleet-worker](../fleet-worker/SKILL.md) documents.

## Phase: baseline

Read-only. Three steps.

1. **Green start.** Run the repo's full CI sequence, every step CI runs and not only the
   first command, and record each result. A green CI run on the current commit counts,
   and is better than a local run when the gate is slow. Record which steps you ran: a
   step you skipped is a step later failures cannot be attributed to. In a repo you do
   not trust, do not run its tooling at all: record "not run" and why. If the gate is
   red, stop.
2. **Inventory.** Run the script; it lists every instruction source, when it loads, bytes
   and approximate tokens. Include the user-level directory, because that text loads in
   sessions here too, and name the model's context window:

   ```bash
   python "<skill-dir>/scripts/context-inventory.py" --repo . --user-dir ~/.claude --context-window 200000
   python "<skill-dir>/scripts/context-inventory.py" --repo . --user-dir ~/.claude --json | jq '.data.totals'
   ```

   With the user directory it also reads the project's auto memory, the active output
   style, and the settings that change the skill listing's cost.

   Load classes are `always`, `listing`, `trigger`, `opened`, `shadowed` and `other-tool`;
   scopes are `project`, `shipped` (a plugin or skills repo's own surface, paid for by
   whoever installs it) and `user`. What the classes mean and where each rule comes from:
   [references/load-model.md](references/load-model.md).
3. **Read the two findings that change the plan.** `shadowed`: an AGENTS.md that Claude
   Code never loads because a CLAUDE.md sits beside it. `skill-listing over=true`: the
   skill descriptions exceed the listing budget, so some never reach the model and adding
   text there removes other text.

Write `.deadweight/baseline.md`: the check command and result, the inventory table, the
always-loaded total per scope, and what was not measured (hook output, MCP tool
descriptions, plugin state).

## Phase: ledger

Read-only. Break each in-scope file into claims: one rule, fact or instruction each. Write
`.deadweight/ledger.csv` with the columns `id,file,lines,claim,class,evidence,action`,
plus the optional columns `hits` and `target_bytes` (both below).

**Scope is the project's text.** `always` first, then `listing`, then `trigger`; leave
`opened` files for a later pass. User-level text belongs to one person and the repo is
shared, so report its size in the baseline and audit it only if that person asks, in a
ledger of its own. A project claim that repeats a user-level rule stays in the project
file (teammates do not have that rule): note the overlap in `evidence`, do not class it
`DUPLICATE`.

**Cap the pass and record the cut.** A large entry doc yields hundreds of claims. Take
the files in the order above, largest first, and stop at a size you can finish in one
session (about 150 claims). Write what was left out in `baseline.md`, with its bytes: an
unaudited file is a number in the report, never silence.

| Class | Meaning | Default action |
|---|---|---|
| `RESTATES` | Code, types, config or layout already says it | delete |
| `STALE` | Contradicted by the repo, or names something that no longer exists | delete |
| `DUPLICATE` | Same claim as another id, or as a doc outside the ledger (name the id or the file in `evidence`) | delete, keep one |
| `MISPLACED` | Accurate, but about another repository | move to that repo |
| `ENFORCEABLE` | A machine could check it, or a test already does | enforce, then delete the prose |
| `POINTER` | A fact the agent needs and cannot cheaply derive | keep, one line |
| `RATIONALE` | Explains why | move to the code or a decision record |
| `SAFETY` | Prevents an irreversible or expensive mistake | keep, and enforce too |
| `JUDGMENT` | A real judgment call no check can make | keep pending the eval |

Tie-breaks, evidence standards and worked examples:
[references/claim-classes.md](references/claim-classes.md). Two rules matter most: a
`STALE` or `RESTATES` verdict needs evidence you checked (a path, a symbol, a command
output), and for each `ENFORCEABLE` claim you count today's violations, because a rule the
code already breaks in many places is a migration, not a lint. Before classing a claim
`RATIONALE`, search the docs and code comments it would move to: if one already says it,
the claim is a `DUPLICATE` with that file as evidence, and a delete.

Fill `hits` for each `ENFORCEABLE` claim: how often the rule is broken in practice, with
the source in `evidence` (review comments, fix commits, past session transcripts, or
"guess"). `enforce` works down that column, so the order is something a reviewer can check.

Seed the `STALE` candidates mechanically, then verify each one by hand. For a repo split
from another, name the sibling so paths that moved there are checked there:

```bash
python "<skill-dir>/scripts/context-inventory.py" --repo . --dead-refs
python "<skill-dir>/scripts/context-inventory.py" --repo . --dead-refs --sibling-repo Importer=../importer
```

Then let the script do the arithmetic and catch what you skipped:

```bash
python "<skill-dir>/scripts/ledger.py" check .deadweight/ledger.csv     # exit 4 if invalid
python "<skill-dir>/scripts/ledger.py" summary .deadweight/ledger.csv   # per class, plus uncovered lines
```

`summary` lists the lines of each audited file that no claim covers, and flags as `#wide`
any claim spanning more than 25 lines (one range over a whole section passes coverage
and hides the claims inside it). Fix both before ending the phase. Its byte figures count
each line once, and a line shared with a kept claim is not counted as removable.

Deletions are the smaller part of a prune; most of the cut is kept claims restated
shorter. For each claim you will keep but shorten, put the size you expect in
`target_bytes`: `summary` adds the saving as `shorten_bytes` and totals a
`forecast_bytes`. Without it the forecast is a floor (one trial forecast 41% and cut 73%).

## Phase: enforce

On a new branch. For each `ENFORCEABLE` claim, highest `hits` first (a claim a test
already pins skips to step 3):

1. Implement the cheapest mechanism that fits, preferring in order: a type or API shape
   that makes the violation unrepresentable, compiler strictness, an existing lint rule, a
   custom lint rule, a test, a CI check, an agent hook.
2. **Write the failure message as the instruction**: what is wrong, why the rule exists,
   how to fix it. That message is now the only place the rule is explained.
3. **See it fail for the right reason.** Commit your work first. Introduce a deliberate
   violation and confirm it landed: `git diff --stat` names the file (an edit command can
   exit 0 and change nothing, and the check then stays green exactly as a broken check
   would). Confirm the check fails with that message, not with a setup error. Undo the
   violation by the inverse edit or a saved copy, never by `git checkout --` or
   `git restore` on a file with uncommitted work (that discards the work with the
   violation). Confirm `git diff --quiet` and the check green. A check never seen failing
   is not evidence.
4. Wire it into the command CI already runs and confirm the gate is green: the full gate
   command, not the test runner on one file (a runner that strips types passes code the
   type check rejects). Commit with the ledger id. One claim per commit, so any one can
   be reverted alone.
5. Mark the row's action `prose removable`.

If a claim is not enforceable at reasonable cost, reclassify it as `JUDGMENT` with a note:
do not write a brittle check to hit a number. If existing code violates the rule, block new
violations only (a baseline file that may only shrink) and record the backlog count.

## Phase: prune

Same branch.

1. Delete every `RESTATES`, `STALE` and `DUPLICATE` claim, and every `ENFORCEABLE` claim
   marked removable. One commit per file. First search the repo for the claim's
   identifier (a rule number, a heading, an anchor): code comments, tests and other docs
   cite them. A cited claim shrinks to a one-line stub that keeps the identifier (give
   the row a `target_bytes`); it is not deleted.
2. Move `RATIONALE` to a comment at the code it explains, or a short decision record.
   Cut `MISPLACED` text here and hand it over as a proposed change to the repo it
   describes: you do not edit that repo from this audit.
3. Rewrite the root instruction file to hold only `POINTER`, `SAFETY` and `JUDGMENT`
   claims, each stated once in plain sentences, with its reason where not obvious.
4. For skills and other triggered docs, make each description say when to load it. If the
   listing is over budget, shortening descriptions is worth more than anything else here.
5. Add the ratchet to CI: the byte budget at the new size, and the dead-reference check.
   CI has no skill folder, so the check must live in the repo: write both as tests in
   the repo's own runner, or copy `context-inventory.py` (one file, standard library
   only) into the repo and call the copy. Count bytes with CRLF read as LF, as the
   script does, or a Windows checkout and CI disagree. See each one fail as in enforce
   step 3, with the rewrite committed first.

   ```bash
   python tools/context-inventory.py --repo . --budget 12000   # the repo's copy; exit 10 over
   python tools/context-inventory.py --repo . --dead-refs --ignore-ref '.claude/worktrees/'
   ```

Report before and after bytes for always-loaded text and list the surviving `JUDGMENT`
claims. Do not delete `JUDGMENT` or `SAFETY` claims here. **For most repos the audit ends
at this point.**

## Phase: prereg

Designs the eval and commits the design. Runs nothing except the calculator and one smoke
run per condition. The whole design, with the isolation recipe and the reasons, is
[references/ablation-eval.md](references/ablation-eval.md); copy
[assets/prereg-template.md](assets/prereg-template.md) to `.deadweight/prereg.md` and
fill it in.

Size it first:

```bash
python "<skill-dir>/scripts/eval-plan.py" --tasks 3 --replicates 5 --max-budget-usd 2 --target-mde 0.2
```

It prints the run count, the cost ceiling (runs times the per-run cap) and the smallest
pass-rate difference the design can detect. Three tasks at five replicates detects a
difference of about 0.51 and nothing smaller. If the design cannot detect an effect the
user cares about, say so and stop: the honest result is "keep the text, untested".

The decision rule, fixed before any run, for each pair of a larger and a smaller condition:

- **keep** the larger text when the whole confidence interval of its advantage is above zero;
- **cut** it when the whole interval is below the pre-registered margin;
- **undecided** otherwise: the text stays, recorded as untested.

`A` against its copy `A2` measures harness noise. If those two differ by more than the
detectable difference, the harness is unstable and no comparison counts.

## Phase: run

Ask the user before starting: state the run count and the cost ceiling. Then execute the
pre-registration exactly; if it cannot be run as written, stop and report.

Each run is a fresh snapshot of the task's parent commit **exported without git history**
(a worktree shares the object store, so the upstream fix is one `git show` away), with the
condition's instruction files laid over it, in a fresh headless session with an isolated
config directory and a spend cap. Save the diff, the transcript, the probe results and the
load log under `.deadweight/runs/<random-id>/`, and keep the id-to-condition map in
`key.csv`, apart from everything the judge will see. The recipe, the leak audit and the
judging packet are in [references/ablation-eval.md](references/ablation-eval.md);
[assets/load-log-settings.json](assets/load-log-settings.json) is the hook that records
which instruction files each run loaded.

Do not score anything in this phase.

## Phase: judge

A fresh session, on a different model family from the runs where possible. Read only
`.deadweight/judging/` and `.deadweight/rubric.md`. Score each diff on its own
against the rubric ([assets/rubric-template.md](assets/rubric-template.md)): one score per
criterion with a one-sentence reason citing lines. Then rank per task. Write
`.deadweight/scores.csv` keyed by random id. Score an empty or unbuildable diff as such.
The rubric score is a secondary measure: an uncalibrated judge does not decide deletions.

## Phase: report

Join scores to conditions only now.

1. Scorecard per task and condition: probe pass rate with its interval, rubric median and
   range, tokens, turns and wall time, with the `A` against `A2` gap beside every difference.
2. Apply the pre-registered rule exactly. Do not rescue text it cuts or cut text it keeps.
3. From the load log, list docs and skills no run ever loaded. Fix their descriptions or
   delete them: unloaded text cannot have helped.
4. For mistakes that recur across the lowest-scoring runs, add a test or lint. Add prose
   only when no check is possible, one sentence.
5. Lower the byte budget to the new size.
6. Open a PR with the deletions, the checks and `.deadweight/report.md`. Do not merge it.

In the report, separate measured from inferred, and list what the eval cannot show: task
coverage, sample size, rules no task exercised.

## Resources

| Resource | What it owns |
|---|---|
| [scripts/context-inventory.py](scripts/context-inventory.py) | Inventory by scope and load class, with auto memory, the active output style and listing settings; `--budget` ratchet; `--dead-refs` with `--sibling-repo`; exit 10 on a finding |
| [scripts/ledger.py](scripts/ledger.py) | `check` (exit 4 on an invalid ledger) and `summary` (claims and bytes per class with each line counted once, uncovered lines, over-wide claims) |
| [scripts/eval-plan.py](scripts/eval-plan.py) | Run count, cost ceiling, smallest detectable difference; exit 10 when `--target-mde` is out of reach |
| [references/load-model.md](references/load-model.md) | What loads when, the listing budget, what the inventory cannot see |
| [references/claim-classes.md](references/claim-classes.md) | The nine classes: tie-breaks, evidence, the enforcement ladder, examples |
| [references/ablation-eval.md](references/ablation-eval.md) | Tasks, conditions, isolation, leak audit, decision rule, judge, limits |
| [assets/prereg-template.md](assets/prereg-template.md) | Pre-registration skeleton |
| [assets/rubric-template.md](assets/rubric-template.md) | Blind-judge rubric with anchors |
| [assets/load-log-settings.json](assets/load-log-settings.json) | Settings file whose hook logs every instruction file a run loads |

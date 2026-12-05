# Pre-registration: instruction ablation eval

Commit this file before any run other than the smoke runs. Nothing below changes after
that commit; a change means a new pre-registration and discarding earlier runs.

## Question

Which blocks of surviving JUDGMENT text change outcomes enough to keep?

## Tasks

| Task | Parent commit | Merged commit | Ledger ids it should exercise | Probes fail on parent / pass on merged | After model cutoff |
|---|---|---|---|---|---|
| T1 | | | | yes / yes | yes / no |

Prompts: `.deadweight/tasks/<task>/prompt.md`. Probes: `.deadweight/tasks/<task>/probes/`.

## Conditions

| Condition | Instruction text | Manifest (files that must load) |
|---|---|---|
| A | pruned instructions and skills | |
| B | root instructions and domain docs | |
| C | POINTER and SAFETY lines only | |
| A2 | copy of A | same as A |

## Harness

- CLI and version:
- Pinned model id:
- Flags (identical across conditions):
- Environment variable names set (no values):
- Managed settings present: yes / no
- `init` event fields used for the leak audit:
- Smoke run per condition passed: A / B / C / A2

## Size (from eval-plan.py)

- Tasks, replicates per task per condition:
- Runs: . Cost ceiling: . Per-run cap:
- Smallest detectable pass-rate difference:
- Smallest equivalence margin this design can satisfy:

## Measures

- Primary: a run passes when every hidden probe for its task passes.
- Secondary: rubric in `.deadweight/rubric.md`, blind, judge model:
- Cost: tokens, turns, wall time.

## Decision rule

1. A against A2: if the pass rates differ by more than the detectable difference, stop.
   Otherwise pool them.
2. For A against B and for B against C: difference in pass rate with a 90% interval.
3. Keep the larger text when the whole interval is above 0.
4. Cut it when the whole interval is below the margin m = .
5. Otherwise undecided: the text stays, reported as untested.

SAFETY claims are exempt. Invalid runs (leak audit) are rerun, at most times each.

## Weak points

What in this design is too weak to support a deletion, written before the results exist:

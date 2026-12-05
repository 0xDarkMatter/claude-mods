---
name: statecraft
description: "Find the state machines hidden in flags, status fields, callbacks and retries, write a small model of each, and check every ordering with a bundled exhaustive checker that prints the shortest counterexample. Triggers on: statecraft, implicit state machine, hidden state machine, model check, check every interleaving, race in a flow, ordering bug, double submit, duplicate webhook, retry bug, TLA+, statechart from code, impossible state."
argument-hint: "[scope]"
license: MIT
allowed-tools: "Read Write Edit Bash Glob Grep Agent"
metadata:
  author: claude-mods
  related-skills: "fineprint, hindsight, debug-ops, test-engineering"
---

# Statecraft

A demo, a recording or a passing test walks one path through a system. Bugs in stateful
code live on the paths nobody walked: the duplicate webhook, the retry that lands after the
cancel, the crash between two writes. This skill finds the state machines a codebase
implies, models the ones that matter, and walks every path.

## Hard rules

1. **A label says how strongly a rule was checked, and only that.** A passing test suite
   is not proof. Sampling is not proof. A check that stopped at a bound is `bounded`,
   whatever it found up to there.
2. **Confirm inferred rules before checking them.** Mark every rule `stated` (cite where)
   or `inferred`. Stop and ask the user about the inferred ones at the top of the ranking:
   a check of the wrong rule is worse than no check.
3. **A counterexample is not yet a bug.** Reproduce it as a failing test against the real
   code. If it cannot be reproduced, the model or the generator is wrong: fix that, say so,
   check again.
4. **Never change behaviour to satisfy a rule you inferred.** Lay out both readings: the
   code is wrong, or the rule was never true and its callers are wrong. The user decides.
5. **Never weaken a rule, a property or a generator to make a check pass.**
6. **No application code changes before the lock-in step**, and none without the user's
   go-ahead. Tests and the skill's own working files are the exception.
7. **Say what was left out**: what a model omits, how far back the history goes, which
   candidates were skipped and why.

## Labels

The checker decides the label, not you.

| Label | Means | Exit |
|---|---|---|
| `holds` (report as `exhaustive`) | Every reachable state of the model was visited and the rule held | 0 |
| `counterexample` | The rule fails; the shortest trace is printed | 10 |
| `bounded` | A limit stopped the search. Nothing is proven | 11 |
| `unchecked` | A reachability rule needs the whole graph and a limit stopped the search | 11 |

A result is about the **model**. It says something about the code only as far as the
model matches it, which is why every counterexample is replayed (hard rule 3) and every
report says what the model leaves out (hard rule 7).

## Procedure

1. **Find the machines.** State spread over boolean flags, status enums, nullable fields
   set together, lifecycle callbacks, retry and timeout logic, queues, sync and reconnect
   code, optimistic updates, multi-step flows. For each, record in
   `.statecraft/machines.md`: where it lives, its states (including ones no code names,
   such as `loading` and `error` both true), its events and who can trigger each, its
   transitions. Rank by the cost of a wrong state and by how many actors can touch it.
2. **State the rules** for the top machines: what must never happen, and what must stay
   possible. Mark each `stated` or `inferred` and confirm (hard rule 2).
3. **Write a small model**: only the states, events and actors that bear on the rules,
   plus the hostile conditions the real system has (duplicates, retries, out-of-order
   delivery, a crash between two writes, a second client). Start from
   [assets/model-template.py](assets/model-template.py). Write down what the model leaves
   out. How to keep a model small and honest, and when to reach for TLA+ instead:
   [references/model-checking.md](references/model-checking.md).
4. **Check it.**

   ```bash
   python "<skill-dir>/scripts/explore.py" .statecraft/refund-model.py
   # exit 0  holds: every reachable state visited
   # exit 10 counterexample: the shortest trace is printed
   # exit 11 bounded: a limit stopped the search, nothing is proven
   ```

   A model file is Python and is executed: run only models you wrote or read.
5. **Replay each counterexample** as a failing test against the real code (hard rule 3).
   [debug-ops](../debug-ops/SKILL.md) owns chasing a race that only shows up live.
6. **Draw from the model, not from memory**:

   ```bash
   python "<skill-dir>/scripts/explore.py" --mermaid .statecraft/refund-model.py > .statecraft/refund.mmd
   ```

## Lock in

For rules that hold, make the bad state unrepresentable where the codebase can absorb it:
one transition function, an explicit state type instead of loose flags, an idempotency key
or a version check. Keep the model and its check in CI where the machine is still
changing; [test-engineering](../test-engineering/SKILL.md) owns what that costs. For each
confirmed counterexample, keep the replay test, propose the smallest change, and wait for
the go-ahead. Rules that are not about state over time belong in
[fineprint](../fineprint/SKILL.md); rules a past bug revealed, in
[hindsight](../hindsight/SKILL.md).

## Report

- Machines found, where each lives, and which were modelled.
- Rules, each `stated` or `inferred`, with the checker's label and the state count.
- Counterexamples, with traces and the test that replays each.
- What each model leaves out of the real system.
- A reachability rule shows the goal stays possible, not that it always happens. Say so.

## Resources

| Resource | What it owns |
|---|---|
| [scripts/explore.py](scripts/explore.py) | Explicit-state model checker: shortest counterexample, deadlock and reachable-goal checks, `--mermaid`; exit 0 holds, 10 counterexample, 11 bounded |
| [references/model-checking.md](references/model-checking.md) | Writing a model for `explore.py`, hostile conditions, limits, TLA+ |
| [assets/model-template.py](assets/model-template.py) | A complete small model (two workers, one refund) to copy |

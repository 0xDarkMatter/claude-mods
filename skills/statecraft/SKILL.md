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
implies, models the ones that matter, and walks every path. In one trial on a production
billing codebase, three stated rules each had a counterexample that replayed against the
real code.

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
8. **A failing check counts only when it fails for the right reason.** Commit or save a
   copy before planting the break, so that undoing it cannot take your own work with it.
   Confirm the change that should break it landed (`git diff --stat` names the file: an
   edit can exit 0 and change nothing) and that the failure is the rule's own assertion,
   not a crash in setup. Undo it by the inverse edit or the saved copy, never by
   `git checkout --` or `git restore` over uncommitted work, then confirm green and
   `git diff --quiet`. A test marked as an expected failure (`it.fails`, `xfail`) passes
   on any throw, so pair it with a plain test that pins its preconditions.

## Labels

The checker decides the label, not you.

| Checker says | Means | Exit | Record as |
|---|---|---|---|
| `holds` | Every reachable state of the model was visited and the rule held | 0 | `exhaustive` of the model, with the state count |
| `counterexample` | The rule fails; the shortest trace is printed | 10 | `counterexample` |
| `bounded` | A limit stopped the search. Nothing is proven | 11 | `bounded`, with the limit |
| `unchecked` | A reachability rule needs the whole graph and a limit stopped the search | 11 | `unchecked` |

The last column is the vocabulary [fineprint](../fineprint/SKILL.md) and
[hindsight](../hindsight/SKILL.md) share, so a result can go into their ledgers unchanged.
`holds` is never plain `exhaustive`: the model was enumerated, the code was not. Write
"exhaustive of the model (N states)".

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
   **Stop here until the ranked table is written**: finish the inventory, write the
   ranking into `machines.md`, then model from the top. A real codebase has more machines
   than one session can model, so say how many you will take (three is a good first pass)
   and list the rest as not modelled. Modelling as you find them spends the session on
   whichever machine turned up first.
2. **State the rules** for the top machines: what must never happen, and what must stay
   possible. Mark each `stated` or `inferred` and confirm (hard rule 2).
3. **Write a small model**: only the states, events and actors that bear on the rules,
   plus the hostile conditions the real system has (duplicates, retries, out-of-order
   delivery, a crash between two writes, a second client). Start from
   [assets/model-template.py](assets/model-template.py). Write down what the model leaves
   out. How to keep a model small and honest, and when to reach for TLA+ instead:
   [references/model-checking.md](references/model-checking.md).

   **Name the timing assumptions.** If a rule holds only while a lease, lock, token or
   dedupe window outlasts the work it guards, model its expiry as an action behind a
   flag, check with the flag off and on, and report both results with the real duration
   the bad case needs. A model with no clock quietly assumes every timer is long enough.
4. **Check it.**

   ```bash
   python "<skill-dir>/scripts/explore.py" .statecraft/refund-model.py
   # exit 0  holds: every reachable state visited
   # exit 10 counterexample: the shortest trace is printed
   # exit 11 bounded: a limit stopped the search, nothing is proven
   ```

   A model file is Python and is executed: run only models you wrote or read.
5. **Replay each counterexample** as a failing test against the real code (hard rule 3),
   and check it fails for the right reason (hard rule 8): the assertion is the model's
   rule, and the steps before it ran as the trace says. Seams for forcing a schedule,
   including a store that commits in atomic batches, are in the reference.
   [debug-ops](../debug-ops/SKILL.md) owns chasing a race that only shows up live.
6. **Draw from the model, not from memory.** Draw the counterexample path; the whole
   graph is readable only for a few dozen states:

   ```bash
   python "<skill-dir>/scripts/explore.py" --mermaid=trace .statecraft/refund-model.py > .statecraft/refund-trace.mmd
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

- Machines found, where each lives, which were modelled, and where the ranking was cut.
- Rules, each `stated` or `inferred`, with the checker's label and the state count.
- Counterexamples, with traces and the test that replays each. For a timing-dependent
  one: the flag, both results, and the duration the bad case needs.
- What each model leaves out of the real system.
- A reachability rule shows the goal stays possible, not that it always happens. Say so.

## Resources

| Resource | What it owns |
|---|---|
| [scripts/explore.py](scripts/explore.py) | Explicit-state model checker: shortest counterexample, deadlock and reachable-goal checks, `--mermaid` and `--mermaid=trace`; exit 0 holds, 10 counterexample, 11 bounded |
| [references/model-checking.md](references/model-checking.md) | Writing a model for `explore.py`, hostile conditions, timing assumptions, trace-to-test seams, limits, TLA+ |
| [assets/model-template.py](assets/model-template.py) | A complete small model (two workers, one refund) to copy |

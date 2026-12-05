---
name: fineprint
description: "Find the rules a codebase relies on but never states (this list is never empty, a refund is paid once, these fields change together), check how true each one is, and lock in the true ones as types, constraints, tests or assertions. Triggers on: fineprint, implicit invariants, hidden assumptions, unwritten rules, undocumented contract, prove this always holds, what does this code assume, invariant audit."
argument-hint: "[scope]"
license: MIT
allowed-tools: "Read Write Edit Bash Glob Grep Agent"
metadata:
  author: claude-mods
  related-skills: "statecraft, hindsight, test-engineering, refactor-ops"
---

# Fineprint

Every codebase runs on terms nobody wrote down: this list is never empty, a refund is paid
at most once, these two fields change together. They hold until someone who did not know
about them makes a change. This skill reads the fine print: it writes those rules down,
tests how true each one is, and turns the true ones into something a machine enforces.

Two siblings start from other evidence and end in the same lock-in step:
[statecraft](../statecraft/SKILL.md) for rules about state over time, event order or more
than one actor, and [hindsight](../hindsight/SKILL.md) for rules that past bug fixes
reveal.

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

Exactly one per rule, recorded with its evidence. [statecraft](../statecraft/SKILL.md) and
[hindsight](../hindsight/SKILL.md) record their results in the same six words.

| Label | Means | Evidence to record |
|---|---|---|
| `proven` | A named prover, or the type system with no escape hatch in scope | the tool; for types, that no cast, `any`, `unsafe` or non-null assertion reaches the value |
| `exhaustive` | Every member of a domain that is truly finite was checked, or every reachable state of a model | the domain and its size, or "of the model" and the state count |
| `bounded` | Holds up to a stated bound, or over a chosen set of values from a larger domain | the bound and what it limits, or the set and how it was chosen |
| `sampled` | No counterexample in N generated cases | N, the seed, the generator |
| `counterexample` | Fails | the minimal case or shortest trace, and the test that replays it |
| `unchecked` | Not checked | the reason, and what a check would take |

A statecraft result arrives as the checker's word `holds`. Record it as `exhaustive` **of
the model**: the model was enumerated, the code was not. Hand-picked representative
values, however many, are `bounded`, not `exhaustive`: someone chose them.

## Procedure

1. **Collect candidates** where the code assumes without enforcing: assertions and guard
   clauses; comments with must, always, never, assumes, cannot happen; casts and non-null
   assertions the compiler was told to trust; validation at one boundary that another code
   path skips; rules enforced in the application but not the database, or the reverse;
   assumptions about ordering, uniqueness, units, time zones, encodings and ranges; fields
   that are only meaningful together; error messages and test names, which often state the
   rule outright. Count before you read:

   ```bash
   python "<skill-dir>/scripts/candidates.py" --repo . --count
   python "<skill-dir>/scripts/candidates.py" --repo . --path src/billing --family swallowed --family ts-trust
   ```

   **Triage by risk, and record the cut.** A real repo returns thousands of hits (one
   trial: 1,610 for the obligation words alone), and "read each one" does not survive
   that. Narrow with `--path` to the code where a false rule costs most (money, auth,
   deletion, anything irreversible), read those in full, and sample the rest or leave it.
   Write the cut into `.fineprint/README.md`: the paths read, the counts read against the
   totals, the families skipped. What the patterns mean, and what no pattern finds:
   [references/check-ladder.md](references/check-ladder.md).
2. **Write the ledger** at `.fineprint/ledger.csv`: `id, statement, relied_on,
   enforced_at, source, label, method, evidence`. `source` is `stated` or `inferred`.
3. **Rank** by what breaks if the rule is false and how many call sites rely on it. Cap
   the work at the top of the list and say where you stopped. Show it; confirm the
   inferred ones (hard rule 2). **Do not start a check until the ranked ledger is
   written**: checking as you find them spends the session on whatever turned up first.
4. **Pick the cheapest sufficient check**, first that fits: types that make the violation
   unwritable; exhaustive enumeration of a small domain; a prover or bounded checker
   already installed; property-based testing with the repo's own library; a runtime
   assertion at the point of reliance. Do not add a dependency or install tooling without
   asking. Where the repo has no property-testing library, a seeded random loop in the
   repo's test runner is an acceptable stand-in: label the result `sampled` and record the
   seed. A rule about state over time, event order or more than one actor goes to
   statecraft.
5. **Check and label.** Work from the top of the ranking. Each check is seen failing for
   the right reason before its result counts (hard rule 8).

## Lock in

For rules that hold, encode them where they will survive, strongest form first: a type or
a constructor that validates; a single transition function or an explicit state type; a
database constraint; an idempotency key or version check; a kept property test or model
check in CI; an assertion at the point of reliance. Prefer the strongest form the codebase
can absorb without a large migration, and list larger migrations as proposals.

For each confirmed counterexample, keep the replay test, propose the smallest change that
makes the bad state unrepresentable, and wait for the go-ahead.

Property tests in CI: run the saved counterexamples as explicit examples on every push,
derandomised, so a red build is reproducible; run fresh random seeds on a schedule and
print the seed. Give both a time budget. [test-engineering](../test-engineering/SKILL.md)
owns suite cost and gates; [refactor-ops](../refactor-ops/SKILL.md) owns the safe
mechanics of a lock-in change.

## Report

- Rules found, each `stated` or `inferred`, with its label, method and evidence.
- Counterexamples, with the minimal case and the test that replays each.
- What was locked in and how; what remains unchecked and what it would take.
- Where the candidate search and the ranking were cut off, with the counts.

## Resources

| Resource | What it owns |
|---|---|
| [scripts/candidates.py](scripts/candidates.py) | Candidate search by family (obligation words in comments, trust-me operators, swallowed failures, first-element access); `--count`, `--path`, `--max` with the cut reported |
| [references/check-ladder.md](references/check-ladder.md) | What each candidate family means, the check ladder, when each label is honest |

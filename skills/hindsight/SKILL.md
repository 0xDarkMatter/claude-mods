---
name: hindsight
description: "Turn past bug fixes into property tests: mine the fix commits, state the rule each bug broke, write a property for it, and prove against history that the test fails without the fix and passes with it. Triggers on: hindsight, turn past bugs into property tests, mine the bug history, property-based tests from fixes, would this test have caught the bug, fails without the fix, regression to property, learn from past bugs."
argument-hint: "[scope or time range]"
license: MIT
allowed-tools: "Read Write Edit Bash Glob Grep Agent"
metadata:
  author: claude-mods
  related-skills: "fineprint, statecraft, test-engineering"
---

# Hindsight

A regression test pins the one input that broke. A property pins the rule that input
violated, so it also catches the neighbouring bugs that have not happened yet. A repo's
fix history is a list of rules it learned the hard way; this skill turns that list into
tests, and proves each test would have caught its bug.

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
9. **"Would have caught it" is a measured claim.** Say it only for a property that
   `verify-history.py` showed failing without the fix and passing with it. Otherwise label
   the property `not verified against history`, with the reason.

Results use the labels [fineprint](../fineprint/SKILL.md) defines. A property that passes
is `sampled` (with the case count and the seed), never `proven`; a failing one is a
`counterexample`. "Verified against history" is a second, separate fact about the test.

## Procedure

1. **Mine.** List candidate fixes, newest first, and say how far back you went:

   ```bash
   python "<skill-dir>/scripts/fix-commits.py" --repo . --since "1 year ago" --max 50
   ```

   Read each candidate's diff. Record fix commit, root cause and code touched in
   `.hindsight/ledger.csv`. Cap the work: take the top candidates by blast radius, not
   every fix ever made, and record the cut ("14 of 31 candidates under `src/billing`
   since January"). **Finish the ranked ledger before writing the first property**, then
   work from the top.
2. **Generalise.** State the rule that was broken, not the input. "Crashed on an empty
   cart" becomes "the total is defined for every cart, including an empty one". Group
   fixes that share a rule. Skip fixes with no rule behind them (typos, config values,
   copy) and record them as skipped with the reason. Mark each rule `stated` or `inferred`
   and confirm the inferred ones (hard rule 2).
3. **Write the property** with the property-testing library the repo already has; if it
   has none, name the usual one and ask before adding it, or write a seeded random loop
   in the repo's test runner and record the seed. The generator must be able to reach the
   class of input that broke. Libraries and generator advice:
   [references/history-properties.md](references/history-properties.md).
4. **Prove it against history.**

   ```bash
   python "<skill-dir>/scripts/verify-history.py" --fix 3f2a9c1 \
     --carry tests/test_cart_props.py --expect "total" -- pytest -q tests/test_cart_props.py
   # exit 0 verified | 10 too weak (passes without the fix) | 11 fails with the fix
   # exit 12 not verifiable | 13 failed for a different reason than --expect
   ```

   The script takes the fix out by reverting it on the current code, so the test runs
   against today's dependencies; it falls back to the fix's parent commit when the revert
   conflicts, and then needs `--expect`, because an old tree fails for many reasons.
   `--expect` is hard rule 8 applied to history: it is how the script tells "failed
   because the fix is gone" from "failed because an import broke", so pass it whenever
   the failure text can be predicted. The script runs the test both ways, with the fix
   out and with it back in. `--carry` keeps a path at today's content while the fix is out: always pass
   the test file, because a fix commit that shipped its own test takes that test out with
   it. Use `--in-place` when the tests need installed dependencies a scratch checkout
   would lack. On exit 10, strengthen the property or its generator and rerun. On exit 12,
   hard rule 9 applies.
5. **Run at head.** A counterexample on current code is a live bug: report the shrunk
   case, keep the property as an expected failure that references the report, pair it
   with a plain test that pins its preconditions (hard rule 8), and do not fix the bug
   without a go-ahead.

## Lock in

Keep the verified properties. In CI, run the saved counterexamples as explicit examples
on every push, derandomised, so a red build is reproducible; run fresh random seeds on a
schedule and print the seed. Give both a time budget.
[test-engineering](../test-engineering/SKILL.md) owns suite cost and gates. A rule that
deserves more than a test (a type, a constraint) goes to
[fineprint](../fineprint/SKILL.md) for the stronger form; one about event order or several
actors goes to [statecraft](../statecraft/SKILL.md).

## Report

- Fixes mined and the range covered; where the list was cut; fixes skipped and why.
- Each property's label (`sampled`, with cases and seed, or `counterexample`).
- Properties verified against history, with the method used (revert or parent commit).
- Properties not verified, and why.
- Live counterexamples at head, with the shrunk case.

## Resources

| Resource | What it owns |
|---|---|
| [scripts/fix-commits.py](scripts/fix-commits.py) | Candidate bug-fix commits from one `git log` pass, with test-change counts |
| [scripts/verify-history.py](scripts/verify-history.py) | Fails-without, passes-with proof for one test and one fix commit; scratch worktree or `--in-place` |
| [references/history-properties.md](references/history-properties.md) | From fix to property: generalising, generators, libraries, CI seeds |

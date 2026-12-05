# From a past fix to a property test

How to turn a bug the repo already fixed into a property, write a generator that can
reach the bug, and keep the result honest.

## Contents

- [Choosing which fixes to mine](#choosing-which-fixes-to-mine)
- [From input to rule](#from-input-to-rule)
- [Property shapes](#property-shapes)
- [Generators](#generators)
- [Libraries](#libraries)
- [Proving it against history](#proving-it-against-history)
- [In CI](#in-ci)

## Choosing which fixes to mine

`fix-commits.py` lists candidates by commit subject. It will list fixes with no rule
behind them and miss fixes with vague subjects. Treat it as a reading list.

Work from the candidates most worth a property:

- the fix touched money, permissions, data integrity or parsing;
- the same file or function appears in several fixes (one rule, broken repeatedly);
- the fix shipped without a test (`test_files` is 0), so nothing guards it today;
- a revert: something was believed safe and was not.

State the range you covered ("fixes since 2026-01-01 under `src/billing`, 14 of 31
candidates") and why you stopped. "Every bug ever fixed" is not a plan anyone can check.

Skip, and record as skipped: typos, copy, config values, dependency bumps, build fixes,
and one-off data repairs.

## From input to rule

| The fix said | The rule behind it |
|---|---|
| Crashed on an empty cart | The total is defined for every cart, including an empty one |
| Duplicate email on retry | Sending is idempotent per message id |
| Wrong total with a 100% discount | The total is never negative, for any discount from 0 to 100 |
| Lost the last page of results | Paging through all pages returns every item exactly once |
| Broke on names with an apostrophe | Encoding then decoding returns the original, for any string |
| Off by one at month end | Adding then subtracting an interval returns the same date |

If you cannot state a rule more general than the failing input, the fix has no property
behind it. Keep the regression test it shipped with and move on.

Group fixes that share a rule. Three fixes to the same parser usually mean one round-trip
property, not three.

## Property shapes

| Shape | Statement | Good for |
|---|---|---|
| Round trip | `decode(encode(x)) == x` | Serialisers, parsers, migrations |
| Invariant | A fact that holds for every output | Totals, balances, sorted output, bounds |
| Idempotence | `f(f(x)) == f(x)`, or doing it twice equals doing it once | Retries, normalisers, upserts |
| Oracle | The fast implementation agrees with a simple slow one | Optimised code, caches |
| Metamorphic | Changing the input in a known way changes the output in a known way | Search, ranking, pricing |
| No crash | For every valid input, it returns or raises a declared error | Boundaries that take outside input |

Take the expected value from the requirement, never from running the code under test.

## Generators

A generator that never produces the bad input verifies nothing. For each property:

- Make the bug's input class reachable *by construction*: empty collections, the boundary
  values on both sides, duplicates, the maximum, unicode and separators in strings, the
  zero and the negative.
- Generate valid domain objects through their real constructors, so that invalid ones are
  not "found" as false counterexamples.
- Check reach before trusting a pass: count how many generated cases landed in the bad
  class (most libraries can report this), or temporarily assert that the class occurs.
- Keep each case fast. A property that takes seconds per case will be run with ten cases,
  which is a regression test with extra steps.

`verify-history.py` exiting 10 (the property passes without the fix) nearly always means
the generator does not reach the class. Fix the generator before touching the property.

## Libraries

Use the one the repo already has. If it has none, these are the usual choices; ask before
adding one, and check its current release and maintenance before recommending it.

| Language | Usual library |
|---|---|
| Python | Hypothesis |
| JavaScript, TypeScript | fast-check |
| Rust | proptest |
| Go | the built-in fuzzer (`go test -fuzz`), or rapid |
| Java, Kotlin | jqwik |
| C# | FsCheck |
| PHP | Eris |
| Ruby | rantly, or prop_check |
| Haskell | QuickCheck |

A new dependency is a supply-chain decision as well as a testing one: it goes through the
repo's usual checks before it is installed.

**Without a library.** A loop in the repo's own test runner, fed by a small seeded
generator (the language's seedable PRNG, or a few lines of xorshift), is an acceptable
stand-in. It earns the same `sampled` label, on the same terms: record the seed and the
case count, print the seed when a case fails, and check that the generator reaches the
bug's input class. It does not shrink, so reduce a failing case by hand. Split a long run
across several test cases, so that a runner crash loses one slice and not the result.

## Proving it against history

```bash
python "<skill-dir>/scripts/verify-history.py" --fix <commit> \
  --carry <new test file> --expect "<property name or error>" -- <test command>
```

| Exit | Verdict | Do |
|---|---|---|
| 0 | verified | Read the failing output it prints: it must be the bug itself |
| 10 | too weak | Strengthen the generator, then the property; rerun |
| 11 | fails with the fix | Not about history. Either a live bug or a broken test: find out which |
| 12 | not verifiable | Label the property `not verified against history`; never say it would have caught the bug |
| 13 | wrong reason | The failure did not match `--expect`: an import error, a missing fixture. Fix the setup |

Three things to know:

- The fix is removed by reverting it on the current code. That tests "does this property
  need the fix" against today's dependencies, which is the question that matters. It can
  differ from "did the property fail on the old commit" when later changes also guard the
  bug; the fallback to the parent commit covers the case where the revert conflicts.
- A scratch checkout has no installed dependencies. Where the test command needs
  `node_modules` or a virtualenv, use `--in-place`, which needs a clean tracked tree and
  restores it afterwards.
- Always pass `--expect` when the test runner's failure output can be predicted. Without
  it, any non-zero exit counts as "failed without the fix", including a typo in the test.
  This is the same rule as everywhere else in the skill (SKILL.md, hard rule 8): a
  failure counts only when it is the rule's own. The script runs the test with the fix
  out and again with it back in; you supply what the right failure says.
- A property kept as an expected failure (`xfail`, `it.fails`) because it found a live
  bug passes on any failure at all. Put a plain passing test beside it that builds the
  same inputs and asserts the preconditions, so a broken fixture cannot pose as the bug.

## In CI

Two jobs with different purposes:

| Job | Seeds | Purpose |
|---|---|---|
| Every push | Derandomised, plus every saved counterexample as an explicit example | Reproducible: a red build is red for everyone |
| Scheduled | Fresh random seed, printed in the log | Finds new counterexamples without making honest pull requests flaky |

When the scheduled job finds a counterexample, add it as an explicit example in the same
change that fixes it. Give both jobs a time budget, and prefer more cases on the
properties that guard money and data over an even spread.

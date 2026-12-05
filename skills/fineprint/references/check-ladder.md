# The check ladder

Where implicit rules hide, how to check each one for the least effort, and what each
label is allowed to claim.

## Contents

- [Finding candidates](#finding-candidates)
- [The ladder](#the-ladder)
- [What each label may claim](#what-each-label-may-claim)
- [Ranking](#ranking)
- [Counterexamples: two readings](#counterexamples-two-readings)

## Finding candidates

`scripts/candidates.py` runs one search per family over the scope the user named and
prints `family, file, line, text`. Run it with `--count` first.

| Family (`--family`) | Finds | What a hit means |
|---|---|---|
| `obligation` | must, always, never, assumes, invariant, cannot happen, impossible, guaranteed, **in a comment** | A rule stated in a comment and enforced, if at all, somewhere else |
| `ts-trust` | `x!`, `as any`, `as unknown`, `@ts-ignore`, `@ts-expect-error` | The compiler was told a value exists or has a type |
| `ts-index-assert` | `arr[i]!` | The same, at an index. Under `noUncheckedIndexedAccess` the compiler demands one at every index, so most are forced, not chosen: read them last, or only on the risky paths |
| `rust-trust` | `.unwrap()`, `.expect(`, `unsafe {`, `unreachable!` | A failure the author believed impossible |
| `python-trust` | `assert`, `# type: ignore`, `cast(` | An assumption that disappears under `-O`, or a type the checker was told |
| `go-trust`, `kotlin-trust` | an ignored second return value; `!!` | An error or absence that was waved through |
| `swallowed` | an empty `catch`, with or without a binding (`catch {}` counts), a `catch` holding only a comment, `except ...: pass`, an empty `if err != nil {}` | A case declared impossible by ignoring it |
| `first-element` | `[0]`, `.first`, `.at(0)` | "This list is never empty" |

Not in the script, so search by hand: Java and C# casts and `.Value`, `.get()` on an
optional; error messages and test names, which often state the rule outright.

Search hits are candidates. Read a hit before it enters the ledger: most guards enforce
their own rule right there and are not implicit at all. The implicit ones are where the
rule is relied on in one place and enforced in another, or nowhere.

### When there are too many to read

There will be. Measured on one mid-sized TypeScript service: 1,431 obligation hits under
`src/` alone, and test directories roughly tripled every family. Triage in this order and
write each step down in `.fineprint/README.md`:

1. **Narrow by risk path.** `--path` to the modules where a false rule costs most: money,
   auth, deletion, anything that cannot be undone. Read those hits in full.
2. **Order the families.** `swallowed` and `ts-trust` first (few, and each is a decision
   someone made); `obligation` next; `first-element` and `ts-index-assert` last.
3. **Cap the rest.** `--max N` prints the first N per family and reports "N of M" on
   stderr. Outside the risk paths, a capped sample is enough to say whether a family is
   worth a second pass.
4. **Record the cut**: paths read in full, counts read against totals, families skipped.
   A reader of the report must be able to tell what was never looked at.

Rules that no pattern finds, to look for by reading:

- validation at one entry point (the API) that another entry point (a job, an import, an
  admin tool) skips;
- a rule the application enforces and the database does not, or the reverse;
- fields that only mean something together (a `cancelled_at` without a `cancelled_by`);
- units, time zones, encodings and currencies that are assumed, not carried in the type;
- ordering ("this runs after migration X", "called once per request").

## The ladder

Take the first rung that fits. A higher rung costs less to keep.

| Rung | Method | Fits when | Label it can earn |
|---|---|---|---|
| 1 | **Types**: restructure so the violation cannot be written (a non-empty list type, a parsed value object, a sum type instead of flags) | The rule is about shape or presence | `proven` |
| 2 | **Exhaustive enumeration** | The domain is finite and small: an enum, a pair of flags, a config matrix | `exhaustive` |
| 3 | **A prover or bounded checker** already installed for the language | The rule is arithmetic or memory-safety shaped | `proven` or `bounded` |
| 4 | **Property-based testing** with the repo's library | The input space is large and a generator can reach the bad region | `sampled` |
| 5 | **Runtime assertion** at the point of reliance | Nothing stronger is practical | `unchecked` (it reports a breach; it does not check the rule) |

A rule about state over time, the order of events or more than one actor is not on this
ladder: it needs a model, which is [statecraft](../../statecraft/SKILL.md)'s job. Its
checker reports `holds`; enter that in this ledger as `exhaustive` of the model.

Do not install a prover, a model checker or a testing library without asking. Name the
standard one for the language and let the user decide.

**No property-testing library in the repo.** Rung 4 still works without one: a loop in
the repo's own test runner, driven by a small seeded generator (a few lines of xorshift
or the language's seedable PRNG), is enough to earn `sampled`. Record the seed and the
case count, print the seed on failure, and say what the generator covers. It will not
shrink a counterexample for you, so shrink by hand. If the rule deserves a real library,
say so and ask.

**Split a large enumeration across test cases.** One test that walks hundreds of
sequences loses everything when the runner dies part-way: in a trial, a single test of
155 sequences crashed the worker pool in 2 of about 6 runs, and the same sequences as
five tests passed 3 of 3. Partition the domain (by first element, by length, by seed
range) so a crash costs one slice, and so the failing slice is named in the output. The
label is earned only when every slice ran: count them.

## What each label may claim

- **`proven` by types** holds only inside the escape-hatch boundary. Before using the
  word, search the path from construction to use for casts, `any`, `unsafe`, reflection
  and deserialisation that builds the type without its constructor. If one is there, the
  label is `unchecked` past that point, and the escape hatch is the finding.
- **`exhaustive`** names its domain, and the domain is truly finite with every member
  checked: "all 16 combinations of the four flags". Exhaustive over a model is a claim
  about the model: write "of the model". A set of representative values picked from a
  larger domain (972 chosen amounts out of every possible amount) is **not** exhaustive,
  however carefully picked: label it `bounded` and write the set and how it was chosen
  into the claim.
- **`bounded`** names the bound and what it limits: "lists up to length 6", "depth 12",
  "the 972 boundary amounts listed in the test".
- **`sampled`** records the case count, the seed and the generator, whether the generator
  came from a library or a hand-written seeded loop. A generator that never produces the
  dangerous region verifies nothing, so say what it covers: sizes, whether empty and
  maximal values occur, whether duplicates and unicode occur.
- **`counterexample`** is minimal: let the library shrink it, or shrink by hand.
- **`unchecked`** is an honest result. A long list of them with reasons is more useful
  than a short list of overstated ones.

## Ranking

Score each candidate on two questions and work from the top:

1. What breaks if it is false? Money, data loss or a security boundary outrank a wrong
   label on a screen.
2. How many call sites rely on it, and how far are they from where it is enforced? A rule
   enforced three modules away from its reliance is more likely to rot.

Confirm the inferred rules at the top before spending effort on them. Expect the user to
strike some: "that list can be empty, the caller handles it" removes a candidate and
teaches you where the real rule is.

## Counterexamples: two readings

A counterexample means the code and the rule disagree. It does not say which is wrong.

| Reading | What follows |
|---|---|
| The code is wrong | A bug. Keep the failing test, propose the fix, wait for a go-ahead |
| The rule was never true | The callers that rely on it are wrong. List them; each is a latent bug of its own |

Write both readings down with the evidence for each. Choosing is the user's call,
because the cost of each choice sits outside the code: who depends on the current
behaviour, and what was promised.

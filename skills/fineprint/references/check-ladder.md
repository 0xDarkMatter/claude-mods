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

One search per family, over the scope the user named. These are ripgrep patterns; adjust
the file types.

| Family | Pattern | What a hit means |
|---|---|---|
| Words of obligation | `rg -n -i '\b(must|always|never|assumes?|invariant|should not happen|cannot happen|impossible|guaranteed)\b'` | A rule stated in a comment and enforced, if at all, somewhere else |
| Trust-me operators (TypeScript) | `rg -n '!\.|!\)|!;|\bas (unknown|any)\b|@ts-(ignore|expect-error)'` | The compiler was told a value exists or has a type |
| Trust-me operators (Rust) | `rg -n '\.unwrap\(\)|\.expect\(|unsafe \{|unreachable!'` | A failure the author believed impossible |
| Trust-me operators (Python) | `rg -n 'assert |# type: ignore|cast\(|typing\.cast'` | An assumption that disappears under `-O`, or a type the checker was told |
| Trust-me operators (Go, Java, C#) | `rg -n '_ = err|\.Get\(\)|!!|\.Value\b|\(\w+\) ?\w+\.'` | An error or absence that was waved through |
| Swallowed failure | `rg -n 'catch \(\w*\) ?\{\s*\}|except.*:\s*pass|rescue\s*$'` | A case declared impossible by ignoring it |
| First-element access | `rg -n '\[0\]|\.first\b|\.at\(0\)'` | "This list is never empty" |
| Error messages and test names | read them | They often state the rule outright |

Search hits are candidates. Read each one before it enters the ledger: most guards
enforce their own rule right there and are not implicit at all. The implicit ones are
where the rule is relied on in one place and enforced in another, or nowhere.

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
ladder: it needs a model. Use the `model` mode.

Do not install a prover, a model checker or a testing library without asking. Name the
standard one for the language and let the user decide.

## What each label may claim

- **`proven` by types** holds only inside the escape-hatch boundary. Before using the
  word, search the path from construction to use for casts, `any`, `unsafe`, reflection
  and deserialisation that builds the type without its constructor. If one is there, the
  label is `unchecked` past that point, and the escape hatch is the finding.
- **`exhaustive`** names its domain: "all 16 combinations of the four flags". Exhaustive
  over a model is a claim about the model.
- **`bounded`** names the bound and what it limits: "lists up to length 6", "depth 12".
- **`sampled`** records the case count, the seed and the generator. A generator that never
  produces the dangerous region verifies nothing, so say what it covers: sizes, whether
  empty and maximal values occur, whether duplicates and unicode occur.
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

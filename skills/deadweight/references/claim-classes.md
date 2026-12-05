# Claim classes

How to split instruction text into claims and class each one. The ledger's value is that a
deletion can be traced to a class and a class to evidence.

## Contents

- [Splitting text into claims](#splitting-text-into-claims)
- [Tie-breaks](#tie-breaks)
- [Evidence standards](#evidence-standards)
- [The enforcement ladder](#the-enforcement-ladder)
- [Failure messages](#failure-messages)
- [Worked examples](#worked-examples)
- [Listing and triggered text](#listing-and-triggered-text)

## Splitting text into claims

A claim is one rule, fact or instruction that could be true or false, followed or broken,
on its own. A table row is usually one claim. A paragraph with a rule and its reason is two:
the rule and a `RATIONALE`. Headings, separators and blank lines are not claims.

Give each claim the smallest line range that contains it. Ranges may overlap when one
sentence carries two claims. `ledger.py summary` reports content lines no range covers, so
a skipped paragraph shows up as a number, not as silence.

Ids are stable strings (`A-014`, not row numbers): commits in `enforce` cite them.

## Tie-breaks

A claim often fits two classes. Take the first that applies:

1. **`SAFETY`** if breaking it once is irreversible or expensive: data loss, a leaked
   secret, a production deploy, a bill. It keeps this class even when it is also
   enforceable; the action is then "keep, and enforce".
2. **`STALE`** if the repo contradicts it. Stale beats everything below, because a stale
   pointer is worse than no pointer.
3. **`DUPLICATE`** if another id says the same thing. Keep the copy in the file that loads
   earliest and most often.
4. **`RESTATES`** if the agent would learn it from what it must read anyway to do the
   task: a manifest's script names, a type signature, the directory layout.
5. **`ENFORCEABLE`** if a mechanism on the ladder below can check it at reasonable cost.
6. **`POINTER`** if it is a fact that saves a search: which command runs the tests, where
   generated code lives, which service owns what.
7. **`RATIONALE`** if it explains instead of instructs.
8. **`JUDGMENT`** for what is left: a real call no check can make.

`RESTATES` is the class most often over-applied. "The code says so" only counts when the
agent would read that code during the task the claim is about. A convention visible in two
hundred files restates itself; a constraint visible in one file the agent has no reason to
open does not, and is a `POINTER`.

## Evidence standards

| Class | Evidence the row must carry |
|---|---|
| `STALE` | What you checked and what you found: "path absent: `scripts/build.sh`", "`npm run lint` is not in package.json" |
| `RESTATES` | The file and symbol that says it |
| `DUPLICATE` | The id it duplicates |
| `ENFORCEABLE` | The mechanism, and the count of current violations |
| `SAFETY` | The failure it prevents, in a few words |
| `POINTER`, `RATIONALE`, `JUDGMENT` | Optional; a note on why it is not a higher class helps the reviewer |

`ledger.py check` rejects the first four without evidence. It cannot tell whether the
evidence is true: a reviewer samples the `STALE` and `RESTATES` rows before `prune` runs.

Dead-reference hits from `context-inventory.py --dead-refs` are candidates, not verdicts.
A path can be absent because it is created at runtime, gitignored, or abbreviated in prose.

## The enforcement ladder

Prefer the highest rung the codebase can absorb.

| Rung | Mechanism | The agent learns the rule |
|---|---|---|
| 1 | A type or API shape that makes the violation unrepresentable | never: it cannot write the mistake |
| 2 | Compiler or type-checker strictness | at compile time |
| 3 | An existing lint rule, switched on | at lint time |
| 4 | A custom lint rule or a grep gate | at lint time |
| 5 | A test | at test time |
| 6 | A CI check | after a push |
| 7 | An agent hook (pre-tool, pre-commit) | at the moment of the action |

A hook is the last rung, not the first: it runs on every matching action, costs time on
each, and only covers agents that honour it.

When existing code already breaks the rule, a check that fails on all of it will be
switched off within a day. Record the current violations in a baseline file that may only
shrink, fail on anything not in the file, and put the backlog count in the ledger.

A claim is **not** worth enforcing when the check would be brittle (matching prose, exact
wording, or a heuristic with false positives people will learn to ignore), or when the rule
is broken so rarely that the check costs more than the mistake. Reclassify it as `JUDGMENT`
and let the eval decide.

## Failure messages

Once the prose is deleted, the failure message is the only place the rule lives. It must
stand alone for a reader with no other context:

```
no-raw-sql: src/reports/export.ts:41 builds a query by string concatenation.
Why: only src/db/ may touch the database, so that every query is parameterised and logged.
Fix: add a function to src/db/reports.ts and call it here.
```

What is wrong, where, why the rule exists, how to fix it. A message that says only
"forbidden pattern found" has thrown away the instruction.

## Worked examples

| Text in the instruction file | Class | Why |
|---|---|---|
| "Run tests with `just check`." | `POINTER` | Saves a search; one line |
| "The project uses TypeScript." | `RESTATES` | `tsconfig.json` and every file say so |
| "Lint with `npm run lint:all`." (no such script) | `STALE` | Checked `package.json` |
| "Use `fd`, not `find`." | `ENFORCEABLE` | A grep gate over scripts; count today's `find` calls first |
| "Never run migrations against production from a branch." | `SAFETY` | Irreversible; keep, and add a guard too |
| "We chose SQLite because the dataset fits in memory." | `RATIONALE` | Belongs in a decision record |
| "Prefer extending an existing module over adding a new one." | `JUDGMENT` | No check can make this call |
| "Commit messages follow Conventional Commits." (also in a rules file) | `DUPLICATE` | Keep the copy that loads first; a commit-msg hook can enforce it too |

## Listing and triggered text

A skill or command description is a claim about *when to load* the body. Class it like any
other text, with one extra question: does it trigger when it should? Evidence for a bad
description comes from the eval's load log (a doc no run ever opened) or from the user's
experience, not from reading it.

Text inside a triggered body costs nothing until it loads, so it sits lower in the queue
than always-loaded text. Audit it when a body is over the size where part of it is dropped
after compaction (about 5,000 tokens in Claude Code), or when the trigger is so broad that
the body loads on most tasks.

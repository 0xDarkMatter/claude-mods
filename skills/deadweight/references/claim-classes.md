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
sentence or table row carries two claims. `ledger.py summary` reports content lines no
range covers, so a skipped paragraph shows up as a number, not as silence. It also flags
a claim over 25 lines as `#wide`: a single range across a long section satisfies coverage
while hiding every claim inside it, so split it.

Because ranges overlap, `summary` counts bytes per line, not per claim, and calls a line
removable only when every claim on it is. A deletable sentence that shares its line with
a `POINTER` cannot be deleted by cutting the line: rewrite the line in `prune`.

Ids are stable strings (`A-014`, not row numbers): commits in `enforce` cite them.

The optional `hits` column holds how often an `ENFORCEABLE` rule is broken in practice.
Count where you can: review comments that cite the rule, commits that fix a breach of it,
or past session transcripts ([introspect](../../introspect/SKILL.md) mines those). Where
you cannot count, write an estimate and say "guess" in `evidence`.

## Tie-breaks

A claim often fits two classes. Take the first that applies:

1. **`SAFETY`** if breaking it once is irreversible or expensive: data loss, a leaked
   secret, a production deploy, a bill. It keeps this class even when it is also
   enforceable; the action is then "keep, and enforce".
2. **`STALE`** if the repo contradicts it. Stale beats everything below, because a stale
   pointer is worse than no pointer.
3. **`MISPLACED`** if it is accurate but describes another repository: its gates, its
   files, its deploy. Common after a repo is split in two. It is not `STALE` (nothing
   contradicts it) and deleting it loses a true fact, so the action is to move it.
4. **`DUPLICATE`** if another id says the same thing, or a doc the ledger does not cover
   does (an API reference the entry doc repeats). Keep the copy in the file that loads
   earliest and most often; when the other copy is a reference doc, keep that one and
   leave a one-line pointer.
5. **`RESTATES`** if the agent would learn it from what it must read anyway to do the
   task: a manifest's script names, a type signature, the directory layout.
6. **`ENFORCEABLE`** if a mechanism on the ladder below can check it at reasonable cost.
   A rule a test or lint already pins is `ENFORCEABLE` with the action `prose removable`,
   not `RESTATES`: name the check in `evidence`, and still see it fail once (enforce,
   step 3) before the prose goes.
7. **`POINTER`** if it is a fact that saves a search: which command runs the tests, where
   generated code lives, which service owns what.
8. **`RATIONALE`** if it explains instead of instructs. Check first whether a doc the
   agent would open, or a comment at the code, already gives the reason: then it is a
   `DUPLICATE` with that file as evidence and nothing needs moving. In one trial 6 of 15
   `RATIONALE` rows were deletes on this test.
9. **`JUDGMENT`** for what is left: a real call no check can make.

**Duplicates across scopes are reported, never deleted from the shared file.** A project
rule that also sits in one person's user-level rules or auto memory costs that person
twice, and costs their teammates once. Keep the project copy, note the overlap in
`evidence`, and list it in the report so the person can trim their own copy.

`RESTATES` is the class most often over-applied. "The code says so" only counts when the
agent would read that code during the task the claim is about. A convention visible in two
hundred files restates itself; a constraint visible in one file the agent has no reason to
open does not, and is a `POINTER`.

## Evidence standards

| Class | Evidence the row must carry |
|---|---|
| `STALE` | What you checked and what you found: "path absent: `scripts/build.sh`", "`npm run lint` is not in package.json" |
| `RESTATES` | The file and symbol that says it |
| `DUPLICATE` | The id it duplicates, or the path of the doc that holds the other copy (`docs/api.md:40`) |
| `MISPLACED` | The repository it belongs to, and what shows that (the file or gate lives there) |
| `ENFORCEABLE` | The mechanism (or the existing check), and the count of current violations |
| `SAFETY` | The failure it prevents, in a few words |
| `POINTER`, `RATIONALE`, `JUDGMENT` | Optional; a note on why it is not a higher class helps the reviewer |

`ledger.py check` rejects the first five without evidence. It cannot tell whether the
evidence is true: a reviewer samples the `STALE` and `RESTATES` rows before `prune` runs.

Dead-reference hits from `context-inventory.py --dead-refs` are candidates, not verdicts.
A path can be absent because it is created at runtime, gitignored, abbreviated in prose,
or because it lives in a sibling repository. The scan reads paths inside backticked
commands and fenced code as well as bare ones; pass `--sibling-repo NAME=PATH` and a
missing path on a line that names NAME is looked up there. Found there, it is a
`MISPLACED` candidate, not a `STALE` one.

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
| "The importer's schema gate runs before every release." (the importer moved to its own repo) | `MISPLACED` | True, and no longer about this repo; move it there |
| "Always bind the fetch function to the global object." (a test already fails without it) | `ENFORCEABLE`, prose removable | The test is the rule; see it fail once, then cut the prose |

## Listing and triggered text

A skill or command description is a claim about *when to load* the body. Class it like any
other text, with one extra question: does it trigger when it should? Evidence for a bad
description comes from the eval's load log (a doc no run ever opened) or from the user's
experience, not from reading it.

Text inside a triggered body costs nothing until it loads, so it sits lower in the queue
than always-loaded text. Audit it when a body is over the size where part of it is dropped
after compaction (about 5,000 tokens in Claude Code), or when the trigger is so broad that
the body loads on most tasks.

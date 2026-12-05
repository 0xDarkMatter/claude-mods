# Model checking a hidden state machine

How to write a model `explore.py` can check, what its results mean, and when a different
tool is the right one.

## Contents

- [The model file](#the-model-file)
- [Keeping it small](#keeping-it-small)
- [Hostile conditions](#hostile-conditions)
- [Timing assumptions](#timing-assumptions)
- [Reading the result](#reading-the-result)
- [From trace to test](#from-trace-to-test)
- [Rules about progress](#rules-about-progress)
- [Limits, and when to use TLA+](#limits-and-when-to-use-tla)

## The model file

A model is a Python file. It is a description of the system, not the system: it stays in
Python whatever language the application is written in.

| Name | Required | What it is |
|---|---|---|
| `init()` | yes | Yields the initial states |
| `actions(state)` | yes | Yields `(label, next_state)` for every step any actor could take from `state` |
| `INVARIANTS` | yes | `{name: predicate}`; a predicate returning false is a violation |
| `done(state)` | no | True where having no further actions is fine. With it, any other dead end is a deadlock |
| `REACHABLE_GOALS` | no | `{name: predicate}`; from every reachable state, some state satisfying it must be reachable |
| `view(state)` | no | A short name for a state, used in traces and diagrams |

A state is any hashable value. A tuple of plain values is enough; use `frozenset` for
unordered collections (a set of in-flight messages) so that two orderings of the same
contents count as one state.

[assets/model-template.py](../assets/model-template.py) is a complete example: two
workers, one refund, a read-then-write race that pays twice.

Label each action with the actor and the step (`w1: read pending`). The trace is a list of
those labels, and it is what a person reads.

## Keeping it small

The reachable state count is roughly the product of every variable's range, so each thing
you add multiplies it.

- Model only what the rules mention. A rule about payouts needs the status and the payout
  count, not the customer's address.
- Use the smallest numbers that can show the bug: two workers, one or two items, one
  retry. Most ordering bugs need two actors and two steps.
- Collapse data to what a decision depends on: "amount is zero / positive", not an integer.
- One model per subsystem. Two machines that do not share a variable are two models.
- Write the omissions in the file's docstring. Every simplification is a place the model
  can disagree with the code, and the list is part of the result.

If the search hits `--max-states`, shrink the model before raising the limit. A result of
`bounded` is honest and reportable; it is not a proof.

## Hostile conditions

A model without failures checks only the path the demo walked. Add an action for each
hostile condition the real system has:

| Condition | As an action |
|---|---|
| Duplicate delivery | A message stays in the in-flight set after being handled |
| Out-of-order delivery | Any in-flight message may be delivered next, not the oldest |
| Loss and retry | A "drop" action, and a "resend" action guarded by a small retry budget |
| Crash between two writes | Split the step in two, and add a "crash" action available between them that resets the actor's local state but not the shared state |
| Restart | An action that returns a crashed actor to its initial local state |
| A second client or tab | A second actor running the same steps |
| Timeout racing completion | Both "complete" and "time out" enabled from the waiting state |

Only add conditions the system can meet. A model of an in-process state machine with one
thread does not need message loss.

## Timing assumptions

Many safety rules hold only while something finishes in time: a lease outlives the work it
guards, a dedupe window outlasts the last retry, a reservation is still held at the second
call. A model has no clock. Unless you add one, it assumes every timer is long enough, and
reports `holds` for a rule that breaks whenever an operation is slow. In one trial, two of
three real counterexamples appeared only once a timer could expire mid-operation.

Model the expiry as an action, behind a flag:

```python
import os
LEASE_CAN_EXPIRE_EARLY = os.environ.get("SC_LEASE_EARLY") == "1"

def actions(state):
    ...
    if LEASE_CAN_EXPIRE_EARLY and state.lease_holder is not None:
        yield ("clock: lease expires", state._replace(lease_holder=None))
```

- Enable the expiry wherever the timer is running, including in the middle of the
  holder's multi-step operation. That is the case the code forgot.
- Check both ways and report both: "holds while the lease outlives the work (N states);
  counterexample in 6 steps when it can expire mid-operation".
- State the duration the bad case needs in the real system: which timer, its configured
  value, and which step would have to outlast it. "The lease is 30 s; the trace needs the
  upstream call to take longer; its timeout is 60 s, so it can." That sentence is what
  lets the user decide whether the counterexample is a live bug or an accepted risk.
- Replay it with a fake clock advanced between the two steps, not with a sleep.

## Reading the result

```bash
python "<skill-dir>/scripts/explore.py" model.py
```

| Exit | Each rule's label | What you may say |
|---|---|---|
| 0 | `holds` | "Holds for every reachable state of the model (N states)", recorded as `exhaustive` of the model. Then list what the model leaves out, timing assumptions first |
| 10 | `counterexample` | "The model reaches a bad state in K steps." Not yet "the code has a bug": replay it |
| 11 | `bounded` | "No violation within the bound." Never "holds" |
| 4 | none | The model is broken: an exception, an unhashable state, no rules |

The search is breadth-first, so a counterexample trace is the shortest one.

## From trace to test

A trace is a schedule. Turn it into a test that forces that schedule on the real code:

- make each step in the trace an explicit call, in order, with the concurrency removed
  (call worker A's read, then worker B's read, then A's write, then B's write);
- where the real code hides the step boundary (one function does read and write), the
  test needs a seam: a fake clock, an injected store that pauses between calls, a hook on
  the transaction. If no seam exists, say so. Adding one is a code change to propose;
- assert the invariant from the model, word for word.

**A store that commits in atomic batches** hides the step boundary inside one call: the
application builds a batch and the store applies it whole. The seam is the commit call.
Wrap the store client in the test so that, when a named batch is about to be committed,
the wrapper first runs the peer's step, then lets the commit through. That interleaves a
second actor at the only point where one can get in, and it is test code: the application
does not change.

**The failure must be the rule's.** Check that the replay fails on the model's assertion
and not earlier (SKILL.md, hard rule 8). When you keep a replay as a known failure
(`it.fails`, `xfail`, `#[should_panic]`), remember the marker passes on any failure, a
crash in setup included, so "known failure reproduced" can be a broken fixture. Pair it
with a plain passing test that drives the same setup and asserts the preconditions: both
actors exist, the first write landed, the clock stands where the trace says.

If the test passes, the real code does something the model does not: a lock, a unique
constraint, a transaction. Add that to the model and check again. The corrected model is
a better result than the counterexample was: it now records why the code is safe.

## Rules about progress

`REACHABLE_GOALS` checks that a goal stays *possible*: from every reachable state there
is some path to a state satisfying it. That catches the stuck state (an upload that can
never finish or fail) and the deadlock.

It does not show that the goal *will* happen. A system that can retry forever keeps the
goal possible while never reaching it. Saying "always eventually" needs fairness
assumptions ("a message that is retried forever is eventually delivered") that this tool
does not model. Report a passing goal rule as "stays reachable", in those words.

## Limits, and when to use TLA+

`explore.py` is a few hundred lines of breadth-first search. It is the right tool when
the model has up to a few hundred thousand states and the rules are invariants,
deadlocks and reachability. It has no symmetry reduction, no partial-order reduction, no
fairness and no temporal logic beyond the above.

Use TLA+ with TLC (or another dedicated checker) instead when:

- the rule is a real liveness property that needs fairness;
- the state space is large enough to need symmetry or a disk-backed search;
- the team already keeps specs, so the model has readers.

TLC needs a Java runtime and a learning curve. Do not install either without asking; say
that the rule needs it and leave the rule `unchecked` with that reason.

Language-specific exhaustive tools exist too (schedule explorers for concurrent Rust and
Go, deterministic simulation frameworks). They check the real code, not a model, which
removes the "is the model right" question at the cost of setup. If the repo already uses
one, prefer it.

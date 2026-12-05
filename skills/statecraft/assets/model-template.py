"""Model template for explore.py: two workers, one refund, at most one payout.

Copy this file, keep the five names explore.py reads (init, actions, INVARIANTS and
the optional done, REACHABLE_GOALS, view) and replace the rest. A state must be a
hashable value: a tuple of plain values is the simplest thing that works.

The system modelled: each worker reads the refund's status, and if it read "pending"
it pays out and marks the refund "paid". With ATOMIC = False the read and the write
are separate steps, so both workers can read "pending" before either writes. That is
the bug the checker finds. With ATOMIC = True the read-and-mark is one step.

What this model leaves out (always write this list): crashes between the payout and
the status write, more than two workers, retries after a timeout, the payment
provider's own idempotency.
"""

ATOMIC = False
WORKERS = 2

# state = (status, payouts, (pc_worker_0, pc_worker_1))
# pc: "idle" -> "read-pending" -> "finished", or "idle" -> "finished"


def init():
    yield ("pending", 0, ("idle",) * WORKERS)


def actions(state):
    status, payouts, pcs = state
    for w, pc in enumerate(pcs):
        def step(new_pc, new_status=status, new_payouts=payouts):
            return (new_status, new_payouts, pcs[:w] + (new_pc,) + pcs[w + 1:])

        if pc == "idle":
            if ATOMIC:
                if status == "pending":
                    yield (f"w{w}: claim and pay", step("finished", "paid", payouts + 1))
                else:
                    yield (f"w{w}: see paid, skip", step("finished"))
            elif status == "pending":
                yield (f"w{w}: read pending", step("read-pending"))
            else:
                yield (f"w{w}: read paid, skip", step("finished"))
        elif pc == "read-pending":
            yield (f"w{w}: pay and mark paid", step("finished", "paid", payouts + 1))


INVARIANTS = {
    "refund-paid-at-most-once": lambda s: s[1] <= 1,
}

# From every reachable state, a state where the refund is paid must stay reachable.
REACHABLE_GOALS = {
    "refund-can-complete": lambda s: s[0] == "paid",
}


def done(state):
    """States that may have no further actions: every worker has finished."""
    return all(pc == "finished" for pc in state[2])


def view(state):
    status, payouts, pcs = state
    return f"{status} payouts={payouts} [{' '.join(pcs)}]"

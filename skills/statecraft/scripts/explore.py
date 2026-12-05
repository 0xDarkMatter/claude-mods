#!/usr/bin/env python3
"""Explore every reachable state of a small model and check its rules.

An explicit-state model checker in one file: breadth-first search over the states a
model can reach, so the first violation found has the shortest trace. The label for
each rule comes from what the search did, not from what anyone hoped: `holds` only
when every reachable state was visited, `bounded` when a limit stopped the search.

Usage:   explore.py [OPTIONS] <MODEL.py>
Input:   MODEL.py defines:
           init()            -> iterable of initial states (hashable values)
           actions(state)    -> iterable of (label, next_state)
           INVARIANTS        -> {name: predicate(state)}; false is a violation
         and optionally:
           done(state)       -> True for states that may legitimately have no
                                actions. When defined, any other state without
                                actions is reported as a deadlock.
           REACHABLE_GOALS   -> {name: predicate(state)}; from EVERY reachable
                                state some state satisfying it must be reachable
           view(state)       -> short name for a state, for traces and diagrams
         --max-states N      stop after N states (default 200000)
         --max-depth N       stop below depth N (default: none)
         --mermaid           print a stateDiagram-v2 of the explored graph instead
         --mermaid=trace     draw only the counterexample paths. The full graph of
                             a few hundred states is a thousand lines nobody reads
                             (a trial: 311 states, 1,085 lines); the trace is the
                             part a person needs
         --json              envelope on stdout
Output:  stdout -- one line per rule: rule, label, detail; then the trace of each
         counterexample, one step per line. --mermaid prints only the diagram.
Stderr:  progress and the verdict line.
Exit:    0 every rule holds over the whole reachable space
         2 usage, 3 model file not found, 4 model invalid or raised
         10 counterexample found (a trace is printed)
         11 no counterexample, but a bound stopped the search: nothing is proven

LABELS: holds (all reachable states visited) | bounded (limit hit, with the limit) |
counterexample (shortest trace) | unchecked (a REACHABLE_GOALS rule needs the
whole graph, and a bound stopped the search).

A REACHABLE_GOALS rule checks that the goal stays POSSIBLE from everywhere. That
is weaker than "always eventually happens", which needs fairness assumptions this
tool does not model; say so when you report it.

The model file is Python and is executed. Run only models you wrote or read.

Examples:
  explore.py model.py
  explore.py --max-states 50000 --json model.py | jq '.data.rules'
  explore.py --mermaid model.py > flow.mmd
  explore.py --mermaid=trace model.py > counterexample.mmd
"""
import argparse
import importlib.util
import json
import os
import sys
from collections import deque

SCHEMA = "claude-mods.statecraft.explore/v1"
BIG_DIAGRAM = 60    # states past which a full diagram stops being readable; the hint threshold


class ModelError(Exception):
    pass


def load_model(path):
    spec = importlib.util.spec_from_file_location("statecraft_model", path)
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
    except Exception as exc:  # a model is user code: any failure is a model error
        raise ModelError(f"model failed to import: {type(exc).__name__}: {exc}")
    for name in ("init", "actions"):
        if not callable(getattr(mod, name, None)):
            raise ModelError(f"model must define {name}()")
    inv = getattr(mod, "INVARIANTS", None)
    if not isinstance(inv, dict):
        raise ModelError("model must define INVARIANTS as a dict of name -> predicate")
    goals = getattr(mod, "REACHABLE_GOALS", {})
    if not isinstance(goals, dict):
        raise ModelError("REACHABLE_GOALS must be a dict of name -> predicate")
    if not inv and not goals and not callable(getattr(mod, "done", None)):
        raise ModelError("model states no rule: add INVARIANTS, REACHABLE_GOALS or done()")
    return mod, inv, goals


def explore(mod, inv, max_states, max_depth):
    """Breadth-first search. Returns the graph and what stopped it."""
    done = getattr(mod, "done", None)
    parent, depth, edges, order = {}, {}, {}, []
    violations = {}                      # rule -> first (shallowest) violating state
    queue = deque()
    try:
        for s in mod.init():
            if s not in parent:
                hash(s)
                parent[s] = None
                depth[s] = 0
                queue.append(s)
    except TypeError as exc:
        raise ModelError(f"states must be hashable (use tuples or frozensets): {exc}")
    if not queue:
        raise ModelError("init() produced no state")
    bound = None
    while queue:
        s = queue.popleft()
        order.append(s)
        for name, pred in inv.items():
            if name not in violations and not call(pred, s, f"invariant {name}"):
                violations[name] = s
        if max_depth is not None and depth[s] >= max_depth:
            bound = bound or f"depth {max_depth}"
            edges[s] = None              # not expanded
            continue
        try:
            nexts = list(mod.actions(s))
        except Exception as exc:
            raise ModelError(f"actions() raised on {s!r}: {type(exc).__name__}: {exc}")
        edges[s] = nexts
        if not nexts and callable(done) and "no-deadlock" not in violations and not call(done, s, "done()"):
            violations["no-deadlock"] = s
        for item in nexts:
            try:
                label, t = item
                new = t not in parent
            except (TypeError, ValueError) as exc:
                raise ModelError(f"actions() must yield (label, hashable_state) pairs: {exc}")
            if new:
                if len(parent) >= max_states:
                    bound = bound or f"{max_states} states"
                    continue
                parent[t] = (s, str(label))
                depth[t] = depth[s] + 1
                queue.append(t)
    return {"parent": parent, "edges": edges, "order": order, "violations": violations, "bound": bound}


def call(pred, state, what):
    try:
        return bool(pred(state))
    except Exception as exc:
        raise ModelError(f"{what} raised on {state!r}: {type(exc).__name__}: {exc}")


def goal_failures(graph, goals):
    """For each goal, a reachable state from which no goal state can be reached."""
    out = {}
    reverse = {}
    for s, nexts in graph["edges"].items():
        for _, t in nexts or ():
            reverse.setdefault(t, []).append(s)
    for name, pred in goals.items():
        ok = set(s for s in graph["order"] if call(pred, s, f"goal {name}"))
        stack = list(ok)
        while stack:
            for p in reverse.get(stack.pop(), ()):
                if p not in ok:
                    ok.add(p)
                    stack.append(p)
        for s in graph["order"]:         # BFS order: the first miss is the shallowest
            if s not in ok:
                out[name] = s
                break
    return out


def trace(graph, state, view):
    steps = []
    while state is not None:
        link = graph["parent"][state]
        steps.append({"action": link[1] if link else "(initial)", "state": view(state)})
        state = link[0] if link else None
    return list(reversed(steps))


def mermaid(graph, view, bad, trace_only=False):
    names, lines = {}, ["stateDiagram-v2"]

    def node(s):
        v = view(s)
        if v not in names:
            names[v] = f"s{len(names)}"
            lines.append(f'    state "{v.replace(chr(34), chr(39))}" as {names[v]}')
        return names[v]

    seen = set()

    def arrow(src, dst, label):
        edge = (src, dst, label)
        if edge not in seen:
            seen.add(edge)
            lines.append(f"    {src} --> {dst}" + (f": {label}" if label else ""))

    if trace_only:
        # Walk each violating state back to its initial state along the BFS parent links:
        # that is the shortest trace, the same one the text output prints.
        for rule, s in sorted(bad.items()):
            path = []
            while s is not None:
                link = graph["parent"][s]
                path.append((s, link[1] if link else None))
                s = link[0] if link else None
            path.reverse()
            arrow("[*]", node(path[0][0]), "")
            for (a, _), (b, label) in zip(path, path[1:]):
                arrow(node(a), node(b), label)
    for s in () if trace_only else graph["order"]:
        if graph["parent"][s] is None:
            arrow("[*]", node(s), "")
        for label, t in graph["edges"].get(s) or ():
            if t not in graph["parent"]:
                continue
            arrow(node(s), node(t), str(label))
    for rule, s in sorted(bad.items()):
        lines.append(f"    note right of {node(s)}: violates {rule}")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model")
    ap.add_argument("--max-states", type=int, default=200000)
    ap.add_argument("--max-depth", type=int)
    ap.add_argument("--mermaid", action="store_true")
    ap.add_argument("--mermaid-trace", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--json", action="store_true")
    # `--mermaid` takes no value, so that `--mermaid model.py` keeps working; the `=trace`
    # spelling is mapped onto its own flag before argparse sees it.
    argv = list(sys.argv[1:] if argv is None else argv)
    modes = {"--mermaid=trace": "--mermaid-trace", "--mermaid=full": "--mermaid"}
    unknown = [a for a in argv if a.startswith("--mermaid=") and a not in modes]
    args = ap.parse_args([modes.get(a, a) for a in argv if a not in unknown])

    def fail(code, kind, msg):
        if args.json:
            print(json.dumps({"error": {"code": kind, "message": msg, "details": {}}}))
        print(f"explore: {msg}", file=sys.stderr)
        return code

    if unknown:
        return fail(2, "USAGE", f"unknown diagram mode {unknown[0]}: use --mermaid (whole graph) or --mermaid=trace")
    if args.max_states < 1 or (args.max_depth is not None and args.max_depth < 0):
        return fail(2, "USAGE", "--max-states must be 1 or more and --max-depth 0 or more")
    if not os.path.isfile(args.model):
        return fail(3, "NOT_FOUND", f"model not found: {args.model}")
    try:
        mod, inv, goals = load_model(args.model)
        graph = explore(mod, inv, args.max_states, args.max_depth)
        bound = graph["bound"]
        goal_bad = {} if bound else goal_failures(graph, goals)
    except ModelError as exc:
        return fail(4, "VALIDATION", str(exc))

    raw_view = getattr(mod, "view", None)
    view = (lambda s: str(raw_view(s))) if callable(raw_view) else (lambda s: repr(s))
    bad = dict(graph["violations"])
    bad.update(goal_bad)
    if args.mermaid_trace:
        print(mermaid(graph, view, bad, trace_only=True))
        print(f"explore: {len(bad)} counterexample path(s) out of {len(graph['order'])} states" if bad else
              "explore: no counterexample to draw; use --mermaid for the whole graph", file=sys.stderr)
        return 10 if bad else (11 if bound else 0)
    if args.mermaid:
        print(mermaid(graph, view, bad))
        print(f"explore: diagram of {len(graph['order'])} states"
              + (f" (search stopped at {bound}: the diagram is partial)" if bound else ""), file=sys.stderr)
        if len(graph["order"]) > BIG_DIAGRAM:
            print(f"explore: more than {BIG_DIAGRAM} states is hard to read as one diagram; "
                  "--mermaid=trace draws only the counterexample paths", file=sys.stderr)
        return 10 if bad else (11 if bound else 0)

    rules = []
    names = list(inv) + (["no-deadlock"] if callable(getattr(mod, "done", None)) else [])
    for name in names:
        if name in bad:
            rules.append({"rule": name, "label": "counterexample", "detail": f"{len(trace(graph, bad[name], view)) - 1} steps",
                          "trace": trace(graph, bad[name], view)})
        elif bound:
            rules.append({"rule": name, "label": "bounded", "detail": f"no violation within {bound}", "trace": []})
        else:
            rules.append({"rule": name, "label": "holds", "detail": f"all {len(graph['order'])} reachable states", "trace": []})
    for name in goals:
        if bound:
            rules.append({"rule": name, "label": "unchecked", "detail": f"needs the whole graph; search stopped at {bound}", "trace": []})
        elif name in bad:
            rules.append({"rule": name, "label": "counterexample", "detail": "goal unreachable from the last state of the trace",
                          "trace": trace(graph, bad[name], view)})
        else:
            rules.append({"rule": name, "label": "holds", "detail": f"goal stays reachable from all {len(graph['order'])} states (possibility, not fairness)", "trace": []})

    code = 10 if bad else (11 if bound else 0)
    if args.json:
        print(json.dumps({"data": {"rules": rules, "states": len(graph["order"]), "bound_hit": bound,
                                   "exhaustive": bound is None},
                          "meta": {"count": len(rules), "schema": SCHEMA}}))
    else:
        for r in rules:
            print(f"{r['rule']}\t{r['label']}\t{r['detail']}")
        for r in rules:
            if r["trace"]:
                print(f"#trace\t{r['rule']}")
                for i, step in enumerate(r["trace"]):
                    print(f"#{i}\t{step['action']}\t{step['state']}")
    verdict = {0: "every rule holds over the whole reachable space of the MODEL",
               10: "counterexample found: replay it against the real code before believing it",
               11: f"no counterexample, but the search stopped at {bound}: report as bounded, not as holding"}[code]
    print(f"explore: {len(graph['order'])} states. {verdict}", file=sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main())

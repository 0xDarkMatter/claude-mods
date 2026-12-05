#!/usr/bin/env python3
"""Size an instruction-ablation eval before paying for it: runs, cost ceiling, power.

An ablation eval compares coding-agent runs under different instruction text. This
calculator answers the two questions to settle BEFORE pre-registering one: what is
the most it can cost, and what is the smallest difference it can detect. A design
that cannot detect the effect you care about cannot justify deleting text.

Usage:   eval-plan.py --tasks N --replicates N --max-budget-usd X [OPTIONS]
Input:   --tasks N             tasks taken from repo history
         --conditions N        instruction conditions, counting the noise copy
                               (default 4: A, B, C and A2)
         --replicates N        runs per task per condition
         --max-budget-usd X    the per-run spend cap you will pass to the agent CLI
         --judge-usd X         judge cost per diff (default 0)
         --base-rate P         expected probe pass rate, 0-1 (default 0.5, the
                               worst case for power)
         --target-mde D        the pass-rate difference you need to detect, 0-1;
                               with it, exit 10 when the design cannot
         --json                envelope on stdout
Output:  stdout -- key<TAB>value lines: runs, cost ceiling, minimum detectable
         difference, equivalence margin, replicates needed for --target-mde
Stderr:  the verdict line.
Exit:    0 ok, 2 usage, 10 the design cannot detect --target-mde

MODEL (state it wherever you quote the numbers): each run is one pass/fail trial,
runs are independent, two-sided alpha 0.05, power 0.80, normal approximation.
  mde    = 2.80 * sqrt(2 p (1-p) / n)   smallest difference a comparison of two
                                        conditions can detect
  margin = 2.93 * sqrt(2 p (1-p) / n)   smallest equivalence margin under which
                                        "no worse than" can be concluded at all
n is runs per condition (tasks * replicates). Replicates of one task are
correlated, so real power is LOWER than this: treat the figures as a best case.
The cost ceiling is runs * cap; real spend is usually below it, and a CLI's cap is
a client-side estimate, not a bill.

Examples:
  eval-plan.py --tasks 3 --replicates 5 --max-budget-usd 2
  eval-plan.py --tasks 3 --replicates 5 --max-budget-usd 2 --target-mde 0.2
  eval-plan.py --tasks 6 --replicates 10 --max-budget-usd 1.5 --json | jq '.data.mde'
"""
import argparse
import json
import math
import sys

SCHEMA = "claude-mods.deadweight.eval-plan/v1"
Z_DETECT = 1.960 + 0.842      # two-sided alpha .05, power .80
Z_EQUIV = 1.645 + 1.282       # TOST: one-sided alpha .05 each side, power .80


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tasks", type=int, required=True)
    ap.add_argument("--conditions", type=int, default=4)
    ap.add_argument("--replicates", type=int, required=True)
    ap.add_argument("--max-budget-usd", type=float, required=True)
    ap.add_argument("--judge-usd", type=float, default=0.0)
    ap.add_argument("--base-rate", type=float, default=0.5)
    ap.add_argument("--target-mde", type=float)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    bad = None
    if min(args.tasks, args.replicates) < 1 or args.conditions < 2:
        bad = "--tasks and --replicates must be 1 or more, --conditions 2 or more"
    elif not 0 < args.base_rate < 1:
        bad = "--base-rate must be between 0 and 1, exclusive"
    elif args.max_budget_usd <= 0 or args.judge_usd < 0:
        bad = "--max-budget-usd must be positive and --judge-usd zero or more"
    elif args.target_mde is not None and not 0 < args.target_mde < 1:
        bad = "--target-mde must be between 0 and 1, exclusive"
    if bad:
        if args.json:
            print(json.dumps({"error": {"code": "USAGE", "message": bad, "details": {}}}))
        print(f"eval-plan: {bad}", file=sys.stderr)
        return 2

    n = args.tasks * args.replicates
    runs = n * args.conditions
    var = 2 * args.base_rate * (1 - args.base_rate)
    mde = Z_DETECT * math.sqrt(var / n)
    margin = Z_EQUIV * math.sqrt(var / n)
    data = {
        "runs": runs,
        "runs_per_condition": n,
        "cost_ceiling_usd": round(runs * (args.max_budget_usd + args.judge_usd), 2),
        "mde": round(min(mde, 1.0), 3),
        "equivalence_margin": round(min(margin, 1.0), 3),
        "detectable": None,
        "replicates_needed": None,
    }
    code = 0
    if args.target_mde is not None:
        need_n = math.ceil(var * (Z_DETECT / args.target_mde) ** 2)
        data["replicates_needed"] = math.ceil(need_n / args.tasks)
        data["detectable"] = mde <= args.target_mde
        if not data["detectable"]:
            code = 10
    if args.json:
        print(json.dumps({"data": data, "meta": {"count": 1, "schema": SCHEMA}}))
    else:
        for k, v in data.items():
            if v is not None:
                print(f"{k}\t{str(v).lower() if isinstance(v, bool) else v}")
    if code == 10:
        print(f"eval-plan: {n} runs per condition detect a pass-rate difference of {mde:.2f} at best; "
              f"detecting {args.target_mde:.2f} needs about {data['replicates_needed']} replicates per task. "
              "Add replicates, accept a coarser question, or skip the eval and keep the text.", file=sys.stderr)
    else:
        print(f"eval-plan: {runs} runs, at most ${data['cost_ceiling_usd']}, "
              f"smallest detectable difference {mde:.2f}", file=sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main())

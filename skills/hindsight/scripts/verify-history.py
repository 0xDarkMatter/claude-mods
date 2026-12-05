#!/usr/bin/env python3
"""Prove a test would have caught a past bug: it fails without the fix, passes with it.

Runs the test command twice: once on the current code, where it must pass, and once
with the fix commit taken out, where it must fail. Only then may anyone say the test
"would have caught" that bug.

The fix is taken out by reverting it on top of the current code, not by checking out
an old commit. Old commits need old dependencies; a revert on HEAD runs against the
environment that already works. When the revert conflicts (the code has moved), the
script falls back to checking out the fix's parent, and says which method it used.

Usage:   verify-history.py --fix COMMIT [OPTIONS] -- <test command...>
Input:   --fix COMMIT     the commit that fixed the bug
         --repo DIR       repository (default: current directory)
         --carry PATH     file or directory kept at today's content while the fix
                          is out (repeatable): the new test, committed or not.
                          Needed when the fix commit itself shipped the test.
         --in-place       use the current checkout instead of a scratch worktree.
                          For repos whose tests need installed dependencies
                          (node_modules, a virtualenv). Needs a clean tracked tree;
                          restores it with `git revert --abort` when done.
         --expect REGEX   the failing run's output must match REGEX, so a missing
                          module or a syntax error is not mistaken for the bug
         --timeout SEC    per run (default 600)
         --json           envelope on stdout
         the test command follows `--` and is run without a shell
Output:  stdout -- key<TAB>value lines: verdict, method, with_fix, without_fix
Stderr:  progress, and the tail of the failing run's output.
Exit:    0 verified: fails without the fix, passes with it
         2 usage, 3 repo or commit not found, 5 git missing or tree not clean,
         6 a run timed out
         10 too weak: the test passes without the fix
         11 the test fails WITH the fix: a live bug or a broken test, not history
         12 not verifiable: the fix can neither be reverted nor its parent used
         13 failed without the fix, but not matching --expect: wrong reason

Scratch mode adds a detached worktree under the system temp directory and removes it
afterwards. It never touches the caller's checkout, branches or index.

Examples:
  verify-history.py --fix 3f2a9c1 --carry tests/test_cart_props.py -- pytest -q tests/test_cart_props.py
  verify-history.py --fix 3f2a9c1 --in-place --expect "total_is_defined" -- npm test -- cart.prop
  verify-history.py --fix 3f2a9c1 --json -- cargo test cart_props | jq -r '.data.verdict'
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

SCHEMA = "claude-mods.hindsight.verify-history/v1"
VERDICTS = {0: "verified", 10: "too-weak", 11: "fails-with-fix", 12: "not-verifiable", 13: "wrong-reason"}


def git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def run_test(cmd, cwd, timeout):
    exe = shutil.which(cmd[0]) or cmd[0]
    try:
        p = subprocess.run([exe, *cmd[1:]], cwd=cwd, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except subprocess.TimeoutExpired:
        return None, "timed out"
    except OSError as exc:
        return 127, f"cannot run {cmd[0]}: {exc}"


def copy_in(repo, dest, paths):
    for rel in paths:
        src = os.path.abspath(os.path.join(repo, rel))
        if not src.startswith(os.path.abspath(repo) + os.sep):
            raise ValueError(f"--carry path is outside the repo: {rel}")
        if not os.path.exists(src):
            raise FileNotFoundError(rel)
        dst = os.path.join(dest, rel)
        os.makedirs(os.path.dirname(dst) or dest, exist_ok=True)
        if os.path.isdir(src):
            shutil.copytree(src, dst, dirs_exist_ok=True)
        else:
            shutil.copy2(src, dst)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    test_cmd = []
    if "--" in argv:
        cut = argv.index("--")
        argv, test_cmd = argv[:cut], argv[cut + 1:]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fix")
    ap.add_argument("--repo", default=".")
    ap.add_argument("--carry", action="append", default=[])
    ap.add_argument("--in-place", action="store_true")
    ap.add_argument("--expect")
    ap.add_argument("--timeout", type=int, default=600)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    def say(msg):
        print(f"verify-history: {msg}", file=sys.stderr)

    def fail(code, kind, msg):
        if args.json:
            print(json.dumps({"error": {"code": kind, "message": msg, "details": {}}}))
        say(msg)
        return code

    if not args.fix or not test_cmd:
        return fail(2, "USAGE", "need --fix COMMIT and a test command after `--`")
    if args.timeout < 1:
        return fail(2, "USAGE", "--timeout must be 1 or more")
    expect = None
    if args.expect:
        try:
            expect = re.compile(args.expect)
        except re.error as exc:
            return fail(2, "USAGE", f"--expect is not a valid regex: {exc}")
    if not shutil.which("git"):
        return fail(5, "PRECONDITION", "git is not installed or not on PATH")
    repo = os.path.abspath(args.repo)
    top = git(repo, "rev-parse", "--show-toplevel")
    if top.returncode != 0:
        return fail(3, "NOT_FOUND", f"not a git repository: {args.repo}")
    repo = os.path.normpath(top.stdout.strip())
    fix = git(repo, "rev-parse", "--verify", "--quiet", args.fix + "^{commit}")
    if fix.returncode != 0:
        return fail(3, "NOT_FOUND", f"no such commit: {args.fix}")
    fix_sha = fix.stdout.strip()

    work, scratch = repo, None
    if args.in_place:
        dirty = git(repo, "status", "--porcelain", "--untracked-files=no").stdout.strip()
        if dirty:
            return fail(5, "PRECONDITION", "--in-place needs a clean tracked tree; commit or stash first")
    else:
        scratch = tempfile.mkdtemp(prefix="verify-history-")
        os.rmdir(scratch)                                  # git creates it
        added = git(repo, "worktree", "add", "--detach", scratch, "HEAD")
        if added.returncode != 0:
            return fail(5, "PRECONDITION", f"cannot create a scratch worktree: {added.stderr.strip()[:200]}")
        work = scratch

    reverted, method = False, "revert-on-head"
    code, with_fix, without_fix, tail = 12, None, None, ""
    try:
        if scratch:
            try:
                copy_in(repo, work, args.carry)
            except (FileNotFoundError, ValueError) as exc:
                return fail(3, "NOT_FOUND", f"--carry: {exc}")
        say("run 1 of 2: with the fix (must pass)")
        with_fix, out = run_test(test_cmd, work, args.timeout)
        if with_fix is None:
            return fail(6, "TIMEOUT", "the test command timed out with the fix present")
        if with_fix != 0:
            code, tail = 11, out
        else:
            ready = False
            if scratch:
                # Carried copies of tracked files look modified to git and would make
                # the revert refuse. Reset them; they are copied back in below.
                git(work, "checkout", "HEAD", "--", ".")
            rv = git(work, "revert", "--no-commit", fix_sha)
            if rv.returncode == 0:
                reverted = ready = True
                # A fix commit often ships its own test, and the revert just took that
                # test out with the fix. Put today's copy of every carried path back.
                if scratch:
                    copy_in(repo, work, args.carry)
                elif args.carry:
                    git(work, "checkout", "HEAD", "--", *args.carry)
            else:
                git(work, "revert", "--abort")
                method = "parent-checkout"
                # Only a scratch checkout may move HEAD; the caller's never does.
                if scratch and git(work, "checkout", "--detach", "--force", fix_sha + "^").returncode == 0:
                    copy_in(repo, work, args.carry)
                    ready = True
                else:
                    say("the fix does not revert cleanly"
                        + ("" if scratch else "; rerun without --in-place to try the fix's parent commit"))
            if ready:
                say(f"run 2 of 2: without the fix, by {method} (must fail)")
                without_fix, out = run_test(test_cmd, work, args.timeout)
                if without_fix is None:
                    return fail(6, "TIMEOUT", "the test command timed out without the fix")
                tail = out
                if without_fix == 0:
                    code = 10
                elif expect and not expect.search(out):
                    code = 13
                else:
                    code = 0
    finally:
        if reverted and not scratch:
            if git(work, "revert", "--abort").returncode != 0:
                say("WARNING: could not undo the revert; run `git revert --abort` or `git reset --merge` in the repo")
        if scratch:
            # Remove only the worktree this run added. Never `git worktree prune`: it
            # would also drop other sessions' entries whose directories are offline.
            if git(repo, "worktree", "remove", "--force", scratch).returncode != 0:
                shutil.rmtree(scratch, ignore_errors=True)
                say(f"WARNING: could not unregister the scratch worktree {scratch}; "
                    "run `git worktree remove --force` on it")

    data = {"verdict": VERDICTS[code], "method": method if code != 11 else "none",
            "with_fix": with_fix, "without_fix": without_fix, "fix": fix_sha}
    if args.json:
        print(json.dumps({"data": data, "meta": {"count": 1, "schema": SCHEMA}}))
    else:
        for k in ("verdict", "method", "with_fix", "without_fix"):
            print(f"{k}\t{data[k]}")
    if code in (0, 11, 13) and tail:
        print("--- last lines of the failing run ---", file=sys.stderr)
        print("\n".join(tail.strip().splitlines()[-15:]), file=sys.stderr)
    if code == 0 and method == "parent-checkout" and not expect:
        say("WARNING: the failing run used the fix's parent commit, an old tree that can fail for "
            "reasons that are not the bug. Rerun with --expect REGEX before relying on this")
    say({0: "verified. Read the failing output above: it must be the bug, not a setup error",
         10: "too weak: the test passes without the fix. Strengthen the property or its generator",
         11: "the test fails with the fix present: a live bug or a broken test. Nothing about history is shown",
         12: "not verifiable against history. Label the test so; do not claim it would have caught the bug",
         13: "it failed without the fix, but the output does not match --expect: wrong reason"}[code])
    return code


if __name__ == "__main__":
    sys.exit(main())

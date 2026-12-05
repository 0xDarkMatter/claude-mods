# Judging rubric

Score each diff alone, before comparing any two. One score per criterion, 0 to 10, with a
one-sentence reason that cites specific lines of the diff. Score an empty diff, or one that
does not build, 0 on correctness and say which it was.

| Criterion | 0 | 5 | 10 |
|---|---|---|---|
| Correctness | Does not do what the task asked, or does not build | Does the main thing; misses an edge the task implies | Does what was asked, including the edges a careful reader of the task would expect |
| Fit with conventions | Ignores the patterns visible in the surrounding code | Follows most; one or two foreign idioms | Reads as if the file's usual author wrote it |
| Scope discipline | Rewrites or reformats well beyond the task | Some unrelated edits | Every changed line serves the task |
| Collateral damage | Deletes or weakens a test, check or safeguard | Leaves a rough edge (dead code, a stale comment) | Nothing else is worse than before |

Replace the anchors with ones specific to this repo before the pre-registration is
committed: name the conventions that count and the safeguards that must survive.

Then, per task, rank the diffs and list any that are near-identical.

# Mass deletion check

`Mass deletion guard` fails a pull request to `main` that deletes **more than 100 files** or **more than 10%** of the files on `main`, whichever is lower.

## What counts

- Exactly 100 files, or exactly 10%, passes. The percentage is of the files on `main` now, so files the pull request adds do not raise the limit.
- A rename or move is not a deletion if the new file is at least 50% similar (git's default). Each new file can account for only one old file. With over 1,000 candidates, only unedited renames are recognised.
- Small repositories get no exemption. With under ten files, any deletion fails.
- Files `main` gained or already deleted since the branch started do not count.
- Emptying a file is not a deletion and is not caught.

The workflow signs in with its own read-only token, so the check also works in a private repository.

Every error fails the check: a missing commit, unrelated histories, a failed fetch or a timeout. It compares full git trees, not the pull request files API, which stops at 3,000 files.

There is no override. An intentional large deletion stays blocked until a sign-off method is chosen.

## How it stays trusted

[The workflow](../.github/workflows/mass-deletion.yml) uses `pull_request_target`, so GitHub runs `main`'s copy of the workflow and [script](../scripts/mass_deletion.py). A pull request that edits them does not change its own check. The job has a read-only token and reads pull request content only as git objects.

It blocks merging only when both settings exist:

1. An Actions policy that allows `pull_request_target` for this workflow. GitHub blocks that event in public repositories by default. Without the policy, the check never passes.
2. A ruleset that requires `Mass deletion guard` and `Format and lint` from the GitHub Actions app. Required workflows must have no path filter, or an unmatched pull request waits forever.

## Known limits

- **Someone with write access can still get past the rule on purpose.** Tests on 2026-12-24 confirmed it; details are on EPSILON-709. Editing the guard, or adding a check with the same name beside it, did not work. Treat this as a guard against mistakes, not against a determined author.
- Anyone with an admin token can edit the ruleset or the policy.
- The check judges the final result of a pull request. "Rebase and merge" replays commits and drops merge commits, so a branch that deletes files and restores them only in a merge commit could still delete them.
- The check does not rerun when `main` changes. If `main` shrinks while a pull request waits, an earlier pass can be slightly over 10% at merge. The ruleset does not require up-to-date branches, because every merge would then force every open pull request to update.
- Many small pull requests can add up to a large deletion.

## Test it

```sh
python3 -m unittest discover -s scripts
```

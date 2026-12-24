"""Fail a pull request that deletes too much of the base branch.

Usage: mass_deletion.py REPO_URL BASE_BRANCH HEAD_SHA

Rules and limits: docs/mass-deletion-check.md. Pull request content is only
ever read as git objects. Nothing from it is checked out or executed, and any
error exits non-zero. Private repositories need a read token in GH_TOKEN.
"""

import base64
import os
import re
import subprocess
import sys
import tempfile

MAX_FILES = 100
MAX_PERCENT = 10
# Above this many candidates git pairs only identical files, so an edited
# rename counts as a deletion: slower to pass, never easier.
RENAME_LIMIT = 1000
SHOWN = 20
GIT_TIMEOUT = 90


def too_many(deleted: int, total: int) -> bool:
    """Exactly 100 files, or exactly 10% of the base branch, still passes."""
    return deleted > MAX_FILES or deleted * 100 > total * MAX_PERCENT


def sign_in(url: str) -> dict[str, str]:
    """Pass the token to git in its environment: never in arguments, output or a config file."""
    token = os.environ.get("GH_TOKEN")
    server = re.match(r"https?://[^/]+/", url)
    if not token or not server:
        return {}
    credentials = base64.b64encode(f"x-access-token:{token}".encode()).decode()
    return {
        "GIT_CONFIG_COUNT": "1",
        "GIT_CONFIG_KEY_0": f"http.{server[0]}.extraHeader",
        "GIT_CONFIG_VALUE_0": f"Authorization: Basic {credentials}",
    }


def git(repo: str, *args: str, auth: dict[str, str] | None = None) -> bytes:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env |= {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_TERMINAL_PROMPT": "0"}
    env |= auth or {}
    command = ["git", "-C", repo, *args]
    return subprocess.run(
        command, check=True, stdout=subprocess.PIPE, env=env, timeout=GIT_TIMEOUT
    ).stdout


def paths(output: bytes) -> set[bytes]:
    return set(output.split(b"\0")) - {b""}


def fetch(repo: str, url: str, base_branch: str, head: str) -> None:
    git(repo, "init", "--quiet", "--bare")
    git(repo, "remote", "add", "origin", url)
    # Full history finds the merge base; file contents are fetched on demand.
    refs = (f"+refs/heads/{base_branch}:refs/guard/base", f"+{head}:refs/guard/head")
    git(
        repo,
        "fetch",
        "--quiet",
        "--no-tags",
        "--filter=blob:none",
        "origin",
        *refs,
        auth=sign_in(url),
    )


def count(repo: str, base: str, head: str, auth: dict[str, str]) -> tuple[set[bytes], int]:
    """Return the base branch files that merging head deletes, and the base total."""
    current = paths(git(repo, "ls-tree", "-r", "-z", "--name-only", "--full-tree", base))
    deleted: set[bytes] = set()
    # Usually one merge base. With several, count what is missing against any.
    # With none, git exits 1 and the check fails.
    for ancestor in git(repo, "merge-base", "--all", base, head).decode().split():
        options = ("-r", "-z", "--name-only", "--diff-filter=D", "-M50%", f"-l{RENAME_LIMIT}")
        # Comparing edited renames can fetch file contents, so it signs in too.
        deleted |= paths(git(repo, "diff-tree", *options, ancestor, head, auth=auth))
    return deleted & current, len(current)


def main(argv: list[str]) -> int:
    url, base_branch, head = argv
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", head):
        raise ValueError("HEAD_SHA is not a full commit id")
    with tempfile.TemporaryDirectory() as repo:
        fetch(repo, url, base_branch, head)
        deleted, total = count(repo, "refs/guard/base", "refs/guard/head", sign_in(url))
    blocked = too_many(len(deleted), total)
    print(f"Deletes {len(deleted)} of {total} files on the base branch.")
    print(f"Limit: {MAX_FILES} files or {MAX_PERCENT}%, whichever is lower.")
    # ascii() keeps a hostile file name from emitting workflow commands.
    for path in sorted(deleted)[:SHOWN]:
        print("  " + ascii(path.decode("utf-8", "replace")))
    if len(deleted) > SHOWN:
        print(f"  and {len(deleted) - SHOWN} more")
    print("BLOCKED: too many deletions." if blocked else "OK")
    return int(blocked)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

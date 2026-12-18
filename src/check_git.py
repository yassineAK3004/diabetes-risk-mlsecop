"""Check PR branch route and non-merge commit subjects."""
import re
import subprocess  # nosec B404
import sys

VERSION = r"(release|hotfix)/[0-9]+[.][0-9]+[.][0-9]+"
TASK = r"(feature|bugfix)/[0-9]+-[a-z0-9]+(-[a-z0-9]+)*"
COMMIT = r"(feat|fix|test|docs|style|ci|build|chore|refactor|perf|revert)(\([a-z0-9_-]+\))?!?: \S.*"


def valid_route(branch, target):
    return bool((target in ("main", "develop") and re.fullmatch(VERSION, branch))
                or (target == "develop" and re.fullmatch(TASK, branch)))


if __name__ == "__main__":
    branch, target, base, head = sys.argv[1:]
    if not valid_route(branch, target):
        sys.exit("Invalid GitFlow route")
    if not all(re.fullmatch("[a-f0-9]{40}", sha) for sha in (base, head)):
        sys.exit("Invalid commit range")
    subjects = subprocess.check_output(  # nosec B603,B607
        ["git", "log", "--no-merges", "--format=%s", base + ".." + head],
        text=True,
    )
    if any(not re.fullmatch(COMMIT, s) for s in subjects.splitlines()):
        sys.exit("Expected Conventional Commits, e.g. feat(data): validate schema")

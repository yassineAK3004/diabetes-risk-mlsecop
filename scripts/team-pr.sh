#!/usr/bin/env bash
set -euo pipefail
branch=$(git branch --show-current)
[[ $branch =~ ^feature/([2-5])-[a-z0-9-]+$ ]] || exit 2
issue=${BASH_REMATCH[1]}
[[ -z $(git status --porcelain) ]] || { echo "Commit your changes first"; exit 1; }
gh auth status
repo=yassineAK3004/diabetes-risk-mlsecop
[[ $(gh repo view --json nameWithOwner -q .nameWithOwner) == "$repo" ]]
owner=$(gh issue view "$issue" --json assignees -q '.assignees[0].login')
me=$(gh api user -q .login)
[[ ${owner,,} == "${me,,}" ]] || { echo "Check the issue assignee"; exit 1; }
git push -u origin "$branch"
if ! gh pr view "$branch" --json state -q .state | grep -qx OPEN; then
  gh pr create --base develop --head "$branch" --title "$(git log -1 --format=%s)" --body "Closes #$issue

$(git log origin/develop..HEAD --no-merges --format='- %s')"
fi
[[ $(gh pr view "$branch" --json baseRefName -q .baseRefName) == develop ]]
gh pr merge "$branch" --auto --merge --match-head-commit "$(git rev-parse HEAD)"
for i in {1..90}; do
  state=$(gh pr view "$branch" --json state,mergeStateStatus -q '.state + ":" + .mergeStateStatus')
  case "$state" in
    MERGED:*) exit 0 ;;
    OPEN:BEHIND) gh pr update-branch "$branch" ;;
    OPEN:DIRTY|CLOSED:*) echo "$state"; exit 1 ;;
    OPEN:*) gh pr checks "$branch" --json state -q '.[].state' | grep -Eq '^(FAILURE|CANCELLED|TIMED_OUT)$' && exit 1 ;;
  esac
  sleep 20
done
echo "Still pending; inspect GitHub checks"
exit 1

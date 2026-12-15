#!/usr/bin/env bash
# Publish every locally-built practice repo in /workspaces/targets/<repo>.
# Run with a GitHub token that has repo-creation + contents:write permission:
#   export GH_TOKEN=...   (or: gh auth login)
#   bash scripts/push_practice_repos.sh
# Repos that already exist on GitHub are pushed to; missing ones are created
# (public) from the local source and pushed. Safe to re-run (idempotent).
set -u
BASE="${1:-/workspaces/targets}"
for d in "$BASE"/*/; do
  [ -d "$d/.git" ] || continue
  repo="$(basename "$d")"
  if gh repo view "ARtoRiAs10/$repo" >/dev/null 2>&1; then
    echo "== $repo exists: push"
    git -C "$d" push -u origin "$(git -C "$d" branch --show-current)" || echo "  FAILED $repo"
  else
    echo "== $repo missing: create + push"
    gh repo create "ARtoRiAs10/$repo" --public \
      --description "Complete practice curriculum: $repo" \
      --source "$d" --push || echo "  FAILED $repo"
  fi
done

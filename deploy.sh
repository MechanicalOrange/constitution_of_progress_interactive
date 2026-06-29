#!/usr/bin/env bash
# Build the blog, commit the generated output, and push to GitHub.
# App Platform redeploys automatically on push.
#
# Usage:
#   ./deploy.sh "Add episode 11: Innovation"

set -euo pipefail

MSG="${1:-}"
if [ -z "$MSG" ]; then
  echo "Usage: ./deploy.sh \"<commit message>\"" >&2
  exit 1
fi

cd "$(dirname "$0")"

echo ">> Building site..."
python3 build.py

echo ">> Staging changes..."
git add -A

# Commit only if there is something to commit
if git diff --cached --quiet; then
  echo ">> No changes to commit. Nothing pushed."
  exit 0
fi

echo ">> Committing: $MSG"
git commit -m "$MSG"

echo ">> Pushing to origin..."
git push

echo ">> Done. App Platform will redeploy shortly."

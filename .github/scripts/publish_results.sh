#!/usr/bin/env bash
# Publish a CI job's results (logs, plots) to the "ci-results" branch, so they can be
# read and linked from the README without downloading workflow artifacts.
# Usage: publish_results.sh <source_dir> <name>
set -eu
SRC="$1"; NAME="$2"
WORK=$(mktemp -d)
URL="https://x-access-token:${GITHUB_TOKEN}@github.com/${GITHUB_REPOSITORY}.git"
git config --global --add safe.directory '*'
if git clone --depth 1 --branch ci-results "$URL" "$WORK" 2>/dev/null; then :; else
  git init -q -b ci-results "$WORK"
  git -C "$WORK" remote add origin "$URL"
fi
rm -rf "${WORK:?}/$NAME" && mkdir -p "$WORK/$NAME"
cp -r "$SRC"/. "$WORK/$NAME/"
cd "$WORK"
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
git add -A
git commit -q -m "$NAME results for ${GITHUB_SHA::7} (run ${GITHUB_RUN_ID})" || exit 0
for i in 1 2 3; do git push -q origin ci-results && exit 0; sleep 5; git pull -q --rebase origin ci-results || true; done
exit 1

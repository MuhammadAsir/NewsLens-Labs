#!/usr/bin/env bash
# Rebuild the CSS and fail if it differs from the committed static/css/app.built.css.
set -euo pipefail
cd "$(dirname "$0")/../frontend"
if [ ! -d node_modules ]; then npm ci; fi
npm run build:css
cd ..
# --porcelain also catches a file that is new or not committed yet (git diff alone would miss that).
if [ -n "$(git status --porcelain -- static/css/app.built.css)" ]; then
  git --no-pager diff --stat -- static/css/app.built.css
  echo "check_css: FAILED - static/css/app.built.css is not committed or differs from the build" >&2
  exit 1
fi
echo "check_css: static/css/app.built.css is up to date"

#!/usr/bin/env bash
# Smoke test: are the main pages answering? Usage: scripts/smoke.sh https://newslens.onrender.com
# Works on a local server too: scripts/smoke.sh http://127.0.0.1:8000
# Redirects are not followed, so a 302 is seen as a 302.
set -o nounset

BASE="${1:?Give the site URL, e.g. scripts/smoke.sh http://127.0.0.1:8000}"
BASE="${BASE%/}"
failures=0

# "path expected-status" pairs.
CHECKS=(
  "/healthz 200"
  "/ 200"
  "/predict/history/ 302"            # login required, so a guest is sent to the login page
  "/static/css/app.built.css 200"
  # Add these when their steps are done:
  # "/story/ 200"                    # step 13
  # "/model-card/ 200"               # step 14
  # "/predict/batch/ 302"            # step 11 (login required)
)

for check in "${CHECKS[@]}"; do
  read -r path expected <<< "$check"
  # --max-time 90: a sleeping free Render service needs about a minute to wake up.
  status=$(curl --silent --output /dev/null --write-out "%{http_code}" --max-time 90 "$BASE$path")
  if [ "$status" = "$expected" ]; then
    echo "OK   $status $path"
  else
    echo "FAIL $path: got $status, expected $expected"
    failures=$((failures + 1))
  fi
done

echo "failures: $failures"
[ "$failures" -eq 0 ]
